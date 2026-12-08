"""Брондау, қорды есептеу және бір рет қолданылатын алу коды."""
from __future__ import annotations

import re
from datetime import datetime

from .common import FoodShareError, local_datetime, new_pickup_token, now_iso


TICKET_SELECT = """SELECT r.*,l.title,l.address,l.pickup_start,l.pickup_end,l.expires_at,
    l.owner_id,l.status AS listing_status,l.is_hidden,l.is_sample,
    u.restaurant_name,c.display_name,c.email,r.unit_price AS price,
    (SELECT id FROM reviews v WHERE v.reservation_id=r.id) AS review_id
    FROM reservations r JOIN listings l ON l.id=r.listing_id
    JOIN users u ON u.id=l.owner_id JOIN users c ON c.id=r.customer_id"""


class ReservationsMixin:
    def reserve(self, customer_id, listing_id, quantity=1):
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            raise FoodShareError("Choose a positive quantity.")
        with self.transaction():
            self._customer(customer_id)
            listing = self.listing(listing_id)
            if not self._listing_available(listing):
                raise FoodShareError("This listing is no longer available.")
            available = listing["quantity"] - listing["reserved"] - listing["completed"]
            if quantity > available:
                raise FoodShareError(f"Only {available} servings remain.")
            cursor = self.connection.execute("""INSERT INTO reservations
                (listing_id,customer_id,quantity,status,created_at,pickup_token,unit_price,unit_original_price)
                VALUES (?,?,?,'reserved',?,?,?,?)""",
                (listing_id, customer_id, quantity, now_iso(), new_pickup_token(), listing["price"], listing["original_price"]))
        return cursor.lastrowid

    def customer_reservations(self, customer_id):
        self._customer(customer_id)
        return [dict(row) for row in self.connection.execute(
            TICKET_SELECT + " WHERE r.customer_id=? ORDER BY r.id DESC", (customer_id,))]

    def seller_reservations(self, owner_id):
        self._restaurant(owner_id)
        return [dict(row) for row in self.connection.execute(
            TICKET_SELECT + " WHERE l.owner_id=? ORDER BY r.id DESC", (owner_id,))]

    def reservation_ticket(self, actor_id, reservation_id):
        self._active_user(actor_id)
        row = self.connection.execute(TICKET_SELECT + " WHERE r.id=?", (reservation_id,)).fetchone()
        if not row or actor_id not in (row["customer_id"], row["owner_id"]):
            raise FoodShareError("Reservation not found or permission denied.")
        return dict(row)

    def _check_pickup(self, owner_id, row):
        self._restaurant(owner_id)
        if not row or row["owner_id"] != owner_id:
            raise FoodShareError("Reservation not found or permission denied.")
        if row["status"] != "reserved":
            raise FoodShareError("Reservation is no longer active.")
        customer = self.user(row["customer_id"])
        if not customer or customer["is_blocked"] or customer["is_deleted"]:
            raise FoodShareError("Account is unavailable. Sign in again.")
        listing = self.listing(row["listing_id"])
        if not self._listing_available(listing):
            raise FoodShareError("This listing is no longer available.")
        try:
            now = datetime.now()
            if now < local_datetime(row["pickup_start"]):
                raise FoodShareError("The pickup window has not started yet.")
            if now >= local_datetime(row["pickup_end"]) or (row["expires_at"] and now >= local_datetime(row["expires_at"])):
                raise FoodShareError("The pickup window or food expiry has passed.")
        except ValueError as error:
            if isinstance(error, FoodShareError):
                raise
            raise FoodShareError("Use valid pickup dates and times.") from error

    def lookup_pickup(self, owner_id, token):
        self._restaurant(owner_id)
        token = str(token).strip()
        if not re.fullmatch(r"FS5-[A-Za-z0-9_-]{16,128}", token):
            raise FoodShareError("Invalid pickup code.")
        row = self.connection.execute(TICKET_SELECT + " WHERE r.pickup_token=?", (token,)).fetchone()
        self._check_pickup(owner_id, row)
        return dict(row)

    def complete_pickup(self, owner_id, token):
        with self.transaction():
            row = self.lookup_pickup(owner_id, token)
            cursor = self.connection.execute("UPDATE reservations SET status='completed',completed_at=? "
                "WHERE id=? AND status='reserved'", (now_iso(), row["id"]))
            if cursor.rowcount != 1:
                raise FoodShareError("Reservation is no longer active.")
        return row["id"]

    def set_reservation_status(self, actor_id, reservation_id, new_status):
        if new_status not in ("cancelled", "completed"):
            raise FoodShareError("Invalid reservation status.")
        with self.transaction():
            self._active_user(actor_id)
            row = self.connection.execute(TICKET_SELECT + " WHERE r.id=?", (reservation_id,)).fetchone()
            if not row or row["status"] != "reserved":
                raise FoodShareError("Reservation is no longer active.")
            if new_status == "cancelled":
                if actor_id not in (row["customer_id"], row["owner_id"]):
                    raise FoodShareError("Permission denied.")
                completed_at = ""
            else:
                if actor_id != row["owner_id"]:
                    raise FoodShareError("Only the restaurant can mark pickup as completed.")
                self._check_pickup(actor_id, row)
                completed_at = now_iso()
            self.connection.execute("UPDATE reservations SET status=?,completed_at=? WHERE id=?",
                                    (new_status, completed_at, reservation_id))
