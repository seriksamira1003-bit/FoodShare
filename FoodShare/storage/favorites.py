"""Таңдаулы тағамдар тізімі."""
from .common import FoodShareError


class FavoritesMixin:
    def toggle_favorite(self, user_id, listing_id):
        with self.transaction():
            self._customer(user_id)
            current = self.connection.execute(
                "SELECT 1 FROM favorites WHERE user_id=? AND listing_id=?", (user_id, listing_id)).fetchone()
            if current:
                self.connection.execute("DELETE FROM favorites WHERE user_id=? AND listing_id=?", (user_id, listing_id))
                return False
            if not self._listing_available(self.listing(listing_id)):
                raise FoodShareError("Listing is no longer active.")
            self.connection.execute("INSERT INTO favorites(user_id,listing_id) VALUES (?,?)", (user_id, listing_id))
            return True

    def favorite_ids(self, user_id):
        self._customer(user_id)
        return {r["listing_id"] for r in self.connection.execute("SELECT listing_id FROM favorites WHERE user_id=?", (user_id,))}

    def favorite_listings(self, user_id):
        self._customer(user_id)
        ids = [r["listing_id"] for r in self.connection.execute(
            "SELECT listing_id FROM favorites WHERE user_id=? ORDER BY rowid DESC", (user_id,))]
        return [listing for identifier in ids if self._listing_available(listing := self.listing(identifier))]
