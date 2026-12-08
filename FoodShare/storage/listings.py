"""Тағам жариялау, іздеу, жарамдылық мерзімі және құрам туралы деректер."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .common import FoodShareError, local_datetime, now_iso


class ListingsMixin:
    @staticmethod
    def _validate_listing(data):
        title = str(data.get("title", "")).strip()
        description = str(data.get("description", "")).strip()
        address = str(data.get("address", "")).strip()
        category = str(data.get("category", "other"))
        image_path = str(data.get("image_path", "")).strip().replace("\\", "/")
        numbers = {}
        for key in ("price", "original_price", "quantity"):
            value = data.get(key, 0)
            try:
                parsed = int(value)
                if isinstance(value, bool) or str(parsed) != str(value).strip():
                    raise ValueError()
                numbers[key] = parsed
            except (TypeError, ValueError) as error:
                raise FoodShareError("Price and quantity must be whole numbers.") from error
        price, original, quantity = numbers["price"], numbers["original_price"], numbers["quantity"]
        if not 2 <= len(title) <= 100 or len(description) > 1000 or not 5 <= len(address) <= 250:
            raise FoodShareError("Check the food name, description, and pickup address.")
        if price < 0 or original < 0 or price > 10_000_000 or original > 10_000_000 or (original and price > original):
            raise FoodShareError("Prices must be nonnegative; discount price cannot exceed original.")
        if not 1 <= quantity <= 10000:
            raise FoodShareError("Quantity must be between 1 and 10000.")
        try:
            start = local_datetime(data.get("pickup_start", ""))
            end = local_datetime(data.get("pickup_end", ""))
        except (TypeError, ValueError) as error:
            raise FoodShareError("Use valid pickup dates and times.") from error
        if end <= start or end <= datetime.now():
            raise FoodShareError("Pickup end must be later than start and in the future.")
        try:
            expiry = local_datetime(data.get("expires_at") or end.isoformat(timespec="seconds"))
        except (TypeError, ValueError) as error:
            raise FoodShareError("Use a valid expiry date and time.") from error
        if expiry < end or expiry <= datetime.now():
            raise FoodShareError("Expiry must not be earlier than the pickup end.")
        ingredients = str(data.get("ingredients", "")).strip()
        allergens = str(data.get("allergens", "")).strip()
        storage = str(data.get("storage_conditions", "")).strip()
        if len(ingredients) > 1200 or len(allergens) > 700 or len(storage) > 700:
            raise FoodShareError("Ingredient, allergen or storage information is too long.")
        if category not in {"bakery", "meal", "produce", "dessert", "other"}:
            raise FoodShareError("Invalid category.")
        path = Path(image_path)
        if image_path and (path.is_absolute() or ".." in path.parts or len(path.parts) != 2
                           or path.parts[0] not in {"assets", "uploads"}
                           or path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}):
            raise FoodShareError("Invalid image file path.")
        return dict(title=title, description=description, address=address, category=category,
                    price=price, original_price=original, quantity=quantity, image_path=image_path,
                    pickup_start=start.isoformat(timespec="seconds"), pickup_end=end.isoformat(timespec="seconds"),
                    expires_at=expiry.isoformat(timespec="seconds"), ingredients=ingredients,
                    allergens=allergens, storage_conditions=storage)

    def create_listing(self, owner_id, data, *, is_sample=False):
        values = self._validate_listing(data)
        with self.transaction():
            self._restaurant(owner_id)
            timestamp = now_iso()
            cursor = self.connection.execute("""INSERT INTO listings
                (owner_id,title,description,category,original_price,price,quantity,address,pickup_start,
                 pickup_end,image_path,is_sample,ingredients,allergens,storage_conditions,expires_at,created_at,updated_at)
                VALUES (:owner_id,:title,:description,:category,:original_price,:price,:quantity,:address,:pickup_start,
                 :pickup_end,:image_path,:is_sample,:ingredients,:allergens,:storage_conditions,:expires_at,:created_at,:updated_at)""",
                {**values, "owner_id": owner_id, "is_sample": int(is_sample), "created_at": timestamp, "updated_at": timestamp})
        return cursor.lastrowid

    def listing(self, listing_id):
        row = self.connection.execute("""SELECT l.*,u.restaurant_name,u.display_name,
            u.is_blocked AS owner_blocked,u.is_deleted AS owner_deleted,
            COALESCE((SELECT SUM(r.quantity) FROM reservations r WHERE r.listing_id=l.id AND r.status='reserved'),0) reserved,
            COALESCE((SELECT SUM(r.quantity) FROM reservations r WHERE r.listing_id=l.id AND r.status='completed'),0) completed,
            COALESCE((SELECT AVG(v.rating) FROM reviews v WHERE v.restaurant_id=l.owner_id AND v.is_hidden=0),0) rating_average,
            (SELECT COUNT(*) FROM reviews v WHERE v.restaurant_id=l.owner_id AND v.is_hidden=0) rating_count
            FROM listings l JOIN users u ON u.id=l.owner_id WHERE l.id=?""", (listing_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        result["is_expired"] = self._listing_expired(result)
        return result

    @staticmethod
    def _listing_expired(listing):
        try:
            now = datetime.now()
            return (local_datetime(listing["pickup_end"]) <= now or
                    bool(listing.get("expires_at")) and local_datetime(listing["expires_at"]) <= now)
        except (TypeError, ValueError):
            return True

    def _listing_available(self, listing):
        return (listing is not None and listing["status"] == "active" and not listing["is_hidden"]
                and not listing["owner_blocked"] and not listing["owner_deleted"]
                and not self._listing_expired(listing))

    def search(self, query="", category="all", price="all", only_available=True):
        timestamp = now_iso()
        sql = """SELECT l.id FROM listings l JOIN users u ON u.id=l.owner_id
            WHERE l.status='active' AND l.is_hidden=0 AND u.is_blocked=0 AND u.is_deleted=0
            AND l.pickup_end>? AND (l.expires_at='' OR l.expires_at>?)"""
        params = [timestamp, timestamp]
        if only_available:
            sql += """ AND l.quantity>(SELECT COALESCE(SUM(r.quantity),0) FROM reservations r
                       WHERE r.listing_id=l.id AND r.status IN ('reserved','completed'))"""
        if query.strip():
            sql += " AND (l.title LIKE ? ESCAPE '\\' OR u.restaurant_name LIKE ? ESCAPE '\\' OR l.address LIKE ? ESCAPE '\\')"
            needle = "%" + query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            params.extend([needle] * 3)
        if category != "all":
            sql += " AND l.category=?"
            params.append(category)
        if price == "free":
            sql += " AND l.price=0"
        elif price == "paid":
            sql += " AND l.price>0"
        sql += " ORDER BY l.created_at DESC,l.id DESC"
        return [self.listing(row["id"]) for row in self.connection.execute(sql, params).fetchall()]

    def my_listings(self, owner_id):
        self._restaurant(owner_id)
        rows = self.connection.execute(
            "SELECT id FROM listings WHERE owner_id=? AND status!='removed' ORDER BY id DESC", (owner_id,)).fetchall()
        return [self.listing(row["id"]) for row in rows]

    def update_listing(self, owner_id, listing_id, data):
        values = self._validate_listing(data)
        with self.transaction():
            self._restaurant(owner_id)
            listing = self.listing(listing_id)
            if not listing or listing["owner_id"] != owner_id or listing["status"] != "active":
                raise FoodShareError("This listing cannot be edited.")
            if values["quantity"] < listing["reserved"] + listing["completed"]:
                raise FoodShareError("Quantity cannot be below already reserved and collected stock.")
            self.connection.execute("""UPDATE listings SET title=:title,description=:description,category=:category,
                original_price=:original_price,price=:price,quantity=:quantity,address=:address,
                pickup_start=:pickup_start,pickup_end=:pickup_end,image_path=:image_path,
                ingredients=:ingredients,allergens=:allergens,storage_conditions=:storage_conditions,
                expires_at=:expires_at,updated_at=:updated_at WHERE id=:id""",
                {**values, "updated_at": now_iso(), "id": listing_id})

    def remove_listing(self, owner_id, listing_id):
        with self.transaction():
            self._restaurant(owner_id)
            listing = self.listing(listing_id)
            if not listing or listing["owner_id"] != owner_id or listing["status"] == "removed":
                raise FoodShareError("Listing not found or permission denied.")
            if listing["reserved"]:
                raise FoodShareError("Cancel or complete active reservations before removing this listing.")
            self.connection.execute("UPDATE listings SET status='removed',updated_at=? WHERE id=?", (now_iso(), listing_id))

    def close_listing(self, owner_id, listing_id):
        with self.transaction():
            self._restaurant(owner_id)
            listing = self.listing(listing_id)
            if not listing or listing["owner_id"] != owner_id or listing["status"] != "active":
                raise FoodShareError("Listing cannot be closed.")
            if listing["reserved"]:
                raise FoodShareError("Process active reservations first.")
            self.connection.execute("UPDATE listings SET status='closed',updated_at=? WHERE id=?", (now_iso(), listing_id))
