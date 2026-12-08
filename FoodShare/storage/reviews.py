"""Алынған тағамға пікір қалдыру, рейтинг және пікір модерациясы."""
import sqlite3

from .common import FoodShareError, now_iso


REVIEW_SELECT = """SELECT v.*,c.display_name,u.restaurant_name FROM reviews v
    JOIN users c ON c.id=v.customer_id JOIN users u ON u.id=v.restaurant_id"""


class ReviewsMixin:
    def create_review(self, customer_id, reservation_id, rating, body):
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            raise FoodShareError("Choose a rating from 1 to 5.")
        body = str(body).strip()
        if len(body) > 1000:
            raise FoodShareError("Review must not exceed 1000 characters.")
        with self.transaction():
            self._customer(customer_id)
            row = self.connection.execute("""SELECT r.customer_id,r.status,l.owner_id FROM reservations r
                JOIN listings l ON l.id=r.listing_id WHERE r.id=?""", (reservation_id,)).fetchone()
            if (not row or row["customer_id"] != customer_id or row["status"] != "completed"
                    or row["owner_id"] == customer_id):
                raise FoodShareError("You can review only your completed reservation.")
            target = self.user(row["owner_id"])
            if not target or target["is_deleted"]:
                raise FoodShareError("This account cannot be changed.")
            try:
                cursor = self.connection.execute("""INSERT INTO reviews
                    (reservation_id,customer_id,restaurant_id,rating,body,created_at) VALUES (?,?,?,?,?,?)""",
                    (reservation_id, customer_id, row["owner_id"], rating, body, now_iso()))
            except sqlite3.IntegrityError as error:
                raise FoodShareError("A review for this reservation already exists.") from error
        return cursor.lastrowid

    def reviews_for_restaurant(self, restaurant_id):
        return [dict(row) for row in self.connection.execute(
            REVIEW_SELECT + " WHERE v.restaurant_id=? AND v.is_hidden=0 AND u.is_deleted=0 ORDER BY v.id DESC", (restaurant_id,))]

    def review_summary(self, restaurant_id):
        row = self.connection.execute("""SELECT COALESCE(AVG(v.rating),0) average,COUNT(*) count
            FROM reviews v JOIN users u ON u.id=v.restaurant_id
            WHERE v.restaurant_id=? AND v.is_hidden=0 AND u.is_deleted=0""", (restaurant_id,)).fetchone()
        return {"average": float(row["average"]), "count": row["count"]}

    def moderation_reviews(self, actor_id):
        self._staff(actor_id)
        return [dict(row) for row in self.connection.execute(REVIEW_SELECT + " ORDER BY v.id DESC")]

    def moderate_review(self, actor_id, review_id, hidden):
        with self.transaction():
            self._staff(actor_id)
            cursor = self.connection.execute("UPDATE reviews SET is_hidden=? WHERE id=?", (int(hidden), review_id))
            if cursor.rowcount != 1:
                raise FoodShareError("Review not found.")
