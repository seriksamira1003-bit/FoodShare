"""Суперәкімші мен модератор өкілеттіктері."""
from .common import FoodShareError, now_iso


class AdminMixin:
    def has_superadmin(self) -> bool:
        return self.get_meta("superadmin_initialized") == "1"

    def bootstrap_superadmin(self, name, email, password):
        # One transaction prevents an orphan user if another instance initializes first.
        with self.transaction():
            if self.has_superadmin():
                raise FoodShareError("Superadmin setup is already complete.")
            user_id = self._insert_account(name, email, password, "customer")
            self.connection.execute("INSERT INTO staff_roles(user_id,staff_role,assigned_at) "
                                    "VALUES (?,'superadmin',?)", (user_id, now_iso()))
            self.set_meta("superadmin_initialized", "1")
        return self.user(user_id)

    def _staff(self, actor_id, superadmin_only=False):
        actor = self.user(actor_id)
        allowed = {"superadmin"} if superadmin_only else {"superadmin", "moderator"}
        if not actor or actor["is_blocked"] or actor["is_deleted"] or actor["role"] not in allowed:
            raise FoodShareError("Administrator permission required.")
        return actor

    def list_users(self, actor_id):
        self._staff(actor_id, True)
        ids = [r["id"] for r in self.connection.execute(
            "SELECT id FROM users WHERE is_deleted=0 ORDER BY id DESC")]
        fields = ("id", "display_name", "email", "role", "base_role", "restaurant_name", "is_blocked", "phone")
        return [{key: self.user(uid)[key] for key in fields} for uid in ids]

    def set_moderator(self, actor_id, target_id, enabled):
        with self.transaction():
            self._staff(actor_id, True)
            target = self.user(target_id)
            if not target or target["role"] == "superadmin" or target["is_blocked"] or target["is_deleted"]:
                raise FoodShareError("This account cannot be changed.")
            if enabled:
                self.connection.execute("""INSERT INTO staff_roles(user_id,staff_role,assigned_at)
                    VALUES (?,'moderator',?) ON CONFLICT(user_id) DO UPDATE SET
                    staff_role='moderator',assigned_at=excluded.assigned_at""", (target_id, now_iso()))
            else:
                self.connection.execute("DELETE FROM staff_roles WHERE user_id=? AND staff_role='moderator'", (target_id,))

    def set_blocked(self, actor_id, target_id, blocked):
        with self.transaction():
            self._staff(actor_id, True)
            target = self.user(target_id)
            if not target or target["role"] == "superadmin" or target["is_deleted"] or actor_id == target_id:
                raise FoodShareError("This account cannot be changed.")
            self.connection.execute("UPDATE users SET is_blocked=? WHERE id=?", (int(blocked), target_id))

    def moderation_queue(self, actor_id):
        self._staff(actor_id)
        ids = [r["id"] for r in self.connection.execute(
            "SELECT id FROM listings WHERE status!='removed' ORDER BY id DESC")]
        return [self.listing(uid) for uid in ids]

    def moderate_listing(self, actor_id, listing_id, hide, note=""):
        with self.transaction():
            self._staff(actor_id)
            listing = self.listing(listing_id)
            if not listing or listing["status"] == "removed":
                raise FoodShareError("Listing not found or permission denied.")
            self.connection.execute("UPDATE listings SET is_hidden=?,moderation_note=?,updated_at=? WHERE id=?",
                (int(hide), str(note).strip()[:250] if hide else "", now_iso(), listing_id))

    def admin_remove_listing(self, actor_id, listing_id):
        with self.transaction():
            self._staff(actor_id, True)
            listing = self.listing(listing_id)
            if not listing or listing["status"] == "removed":
                raise FoodShareError("Listing not found or permission denied.")
            if listing["reserved"]:
                raise FoodShareError("Cancel or complete active reservations before removing this listing.")
            self.connection.execute("UPDATE listings SET status='removed',updated_at=? WHERE id=?", (now_iso(), listing_id))
