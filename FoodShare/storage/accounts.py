"""Тіркелу, профиль, құпиясөз және аккаунтты жою."""
from __future__ import annotations

import hmac
import os
import re
import sqlite3
from uuid import uuid4

from security import valid_password
from .common import EMAIL, PHONE, FoodShareError, hash_password, now_iso


class AccountsMixin:
    @staticmethod
    def _profile_values(display_name, email, restaurant_name, base_role, phone=""):
        name = str(display_name).strip()
        email = str(email).strip().lower()
        restaurant = str(restaurant_name).strip()
        contact = re.sub(r"[\s()\-]", "", str(phone).strip())
        if not 2 <= len(name) <= 80:
            raise FoodShareError("Name must contain 2–80 characters.")
        if not EMAIL.fullmatch(email) or len(email) > 254:
            raise FoodShareError("Enter a valid email address.")
        if base_role == "restaurant" and not 2 <= len(restaurant) <= 100:
            raise FoodShareError("Enter the restaurant name.")
        if contact and not PHONE.fullmatch(contact):
            raise FoodShareError("Enter a phone number in international format, for example +77001234567.")
        return name, email, restaurant if base_role == "restaurant" else "", contact

    def _insert_account(self, name, email, password, role, restaurant_name=""):
        if role not in ("customer", "restaurant"):
            raise FoodShareError("Choose an account role.")
        name, email, restaurant, _ = self._profile_values(name, email, restaurant_name, role)
        if not valid_password(password):
            raise FoodShareError("Password does not meet security requirements.")
        salt = os.urandom(16)
        try:
            cursor = self.connection.execute(
                "INSERT INTO users(display_name,email,password_hash,password_salt,role,restaurant_name,created_at) "
                "VALUES (?,?,?,?,?,?,?)",
                (name, email, hash_password(password, salt), salt.hex(), role, restaurant, now_iso()))
        except sqlite3.IntegrityError as error:
            raise FoodShareError("This email is already registered.") from error
        return cursor.lastrowid

    def register(self, name: str, email: str, password: str, role: str, restaurant_name: str = "") -> dict:
        with self.transaction():
            identifier = self._insert_account(name, email, password, role, restaurant_name)
        return self.user(identifier)

    def user(self, user_id: int) -> dict | None:
        row = self.connection.execute("""SELECT u.*, COALESCE(s.staff_role,u.role) AS effective_role
            FROM users u LEFT JOIN staff_roles s ON s.user_id=u.id WHERE u.id=?""", (user_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        result["base_role"] = result["role"]
        result["role"] = result.pop("effective_role")
        return result

    def _active_user(self, user_id):
        user = self.user(user_id)
        if not user or user["is_blocked"] or user["is_deleted"]:
            raise FoodShareError("Account is unavailable. Sign in again.")
        return user

    def _password_matches(self, user_id, password):
        row = self.connection.execute(
            "SELECT password_hash,password_salt FROM users WHERE id=?", (user_id,)).fetchone()
        if not row:
            return False
        try:
            expected = hash_password(password, bytes.fromhex(row["password_salt"]))
            return hmac.compare_digest(expected, row["password_hash"])
        except (ValueError, TypeError):
            return False

    def authenticate(self, email: str, password: str) -> dict | None:
        row = self.connection.execute(
            "SELECT id,is_blocked,is_deleted FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
        if not row or row["is_blocked"] or row["is_deleted"]:
            return None
        return self.user(row["id"]) if self._password_matches(row["id"], password) else None

    def update_profile(self, user_id, display_name, email, phone="", restaurant_name="", current_password=""):
        with self.transaction():
            user = self._active_user(user_id)
            name, email, restaurant, phone = self._profile_values(
                display_name, email, restaurant_name, user["base_role"], phone)
            if email != user["email"].lower() and not self._password_matches(user_id, current_password):
                raise FoodShareError("Enter the current password to change your email.")
            try:
                self.connection.execute("""UPDATE users SET display_name=?,email=?,phone=?,restaurant_name=?
                    WHERE id=?""", (name, email, phone, restaurant, user_id))
            except sqlite3.IntegrityError as error:
                raise FoodShareError("This email is already registered.") from error
        return self.user(user_id)

    def change_password(self, user_id, current_password, new_password):
        with self.transaction():
            self._active_user(user_id)
            if not self._password_matches(user_id, current_password):
                raise FoodShareError("Current password is incorrect.")
            if not valid_password(new_password):
                raise FoodShareError("Password does not meet security requirements.")
            if hmac.compare_digest(current_password.encode("utf-8"), new_password.encode("utf-8")):
                raise FoodShareError("New password must differ from the current password.")
            salt = os.urandom(16)
            self.connection.execute("UPDATE users SET password_hash=?,password_salt=? WHERE id=?",
                                    (hash_password(new_password, salt), salt.hex(), user_id))

    def delete_account(self, user_id, current_password):
        """Anonymize identity, cancel pending orders and keep anonymous order history.

        This does not erase external backups. The UI states that limitation.
        """
        with self.transaction():
            user = self._active_user(user_id)
            if not self._password_matches(user_id, current_password):
                raise FoodShareError("Current password is incorrect.")
            if user["role"] == "superadmin":
                active_admins = self.connection.execute("""SELECT COUNT(*) FROM staff_roles s
                    JOIN users u ON u.id=s.user_id WHERE s.staff_role='superadmin'
                    AND u.is_blocked=0 AND u.is_deleted=0""").fetchone()[0]
                if active_admins <= 1:
                    raise FoodShareError("The last superadmin account cannot be deleted.")
            self.connection.execute("""UPDATE reservations SET status='cancelled'
                WHERE status='reserved' AND (customer_id=? OR listing_id IN
                (SELECT id FROM listings WHERE owner_id=?))""", (user_id, user_id))
            self.connection.execute("DELETE FROM favorites WHERE user_id=? OR listing_id IN "
                                    "(SELECT id FROM listings WHERE owner_id=?)", (user_id, user_id))
            self.connection.execute("DELETE FROM reviews WHERE customer_id=? OR restaurant_id=?", (user_id, user_id))
            self.connection.execute("""UPDATE listings SET status='removed',is_hidden=1,
                title='Deleted account content',description='',address='',ingredients='',allergens='',
                storage_conditions='',image_path='',moderation_note='',
                updated_at=? WHERE owner_id=?""", (now_iso(), user_id))
            self.connection.execute("""UPDATE support_messages SET body='Deleted account content'
                WHERE sender_id=? OR ticket_id IN (SELECT id FROM support_tickets WHERE user_id=?)""",
                (user_id, user_id))
            self.connection.execute("""UPDATE support_tickets SET subject='Deleted account',
                status='closed',updated_at=? WHERE user_id=?""", (now_iso(), user_id))
            salt = os.urandom(16)
            self.connection.execute("""UPDATE users SET display_name='Deleted account',
                email=?,phone='',restaurant_name='Deleted account',password_hash=?,password_salt=?,
                is_blocked=1,is_deleted=1 WHERE id=?""",
                (f"deleted-{user_id}-{uuid4().hex}@foodshare.invalid",
                 hash_password(uuid4().hex, salt), salt.hex(), user_id))
            self.connection.execute("DELETE FROM staff_roles WHERE user_id=?", (user_id,))

    def _customer(self, user_id):
        user = self.user(user_id)
        if not user or user["is_blocked"] or user["is_deleted"] or user["role"] != "customer":
            raise FoodShareError("Customer account required.")
        return user

    def _restaurant(self, user_id):
        user = self.user(user_id)
        if not user or user["is_blocked"] or user["is_deleted"] or user["role"] != "restaurant":
            raise FoodShareError("Restaurant account required.")
        return user
