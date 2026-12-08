"""Integration tests for phase 5. All files are isolated in temporary folders."""
from __future__ import annotations

import os
import sqlite3
import tempfile
import threading
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from database import Database, FoodShareError
from storage.common import hash_password, now_iso


PASSWORD = "GoodPassword12!"


def listing_values(**changes):
    now = datetime.now().replace(microsecond=0)
    data = dict(title="Нан себеті", description="Оқу мысалы", category="bakery",
                original_price=1500, price=500, quantity=6, address="Үлгі мекенжайы 10",
                pickup_start=(now-timedelta(minutes=15)).isoformat(),
                pickup_end=(now+timedelta(hours=1)).isoformat(),
                expires_at=(now+timedelta(hours=2)).isoformat(),
                ingredients="Ұн, су", allergens="Бидай", storage_conditions="Мекеме көрсеткен шарттар")
    data.update(changes)
    return data


class Phase5DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name)/"test.db"
        self.db = Database(self.path)
        self.seller = self.db.register("Dana", "cafe@example.com", PASSWORD, "restaurant", "Dala Cafe")
        self.other_seller = self.db.register("Baker", "baker@example.com", PASSWORD, "restaurant", "Bakery")
        self.buyer = self.db.register("Samira", "buyer@example.com", PASSWORD, "customer")
        self.other_buyer = self.db.register("Aliya", "other@example.com", PASSWORD, "customer")
        self.admin = self.db.bootstrap_superadmin("Admin", "admin@example.com", PASSWORD)

    def tearDown(self):
        self.db.close()
        self.folder.cleanup()

    def create_order(self, *, quantity=2, sample=False, **changes):
        listing = self.db.create_listing(self.seller["id"], listing_values(**changes), is_sample=sample)
        order = self.db.reserve(self.buyer["id"], listing, quantity)
        ticket = self.db.reservation_ticket(self.buyer["id"], order)
        return listing, order, ticket["pickup_token"]

    def test_profile_validation_and_email_change_reauthentication(self):
        saved = self.db.update_profile(self.buyer["id"], "Samira New", "buyer@example.com", "+7 (700) 123-45-67")
        self.assertEqual(saved["phone"], "+77001234567")
        self.assertEqual(saved["role"], "customer")
        with self.assertRaises(FoodShareError):
            self.db.update_profile(self.buyer["id"], "Samira", "new@example.com")
        saved = self.db.update_profile(self.buyer["id"], "Samira", "new@example.com", current_password=PASSWORD)
        self.assertEqual(saved["email"], "new@example.com")
        self.assertIsNone(self.db.authenticate("buyer@example.com", PASSWORD))
        self.assertIsNotNone(self.db.authenticate("new@example.com", PASSWORD))
        with self.assertRaises(FoodShareError):
            self.db.update_profile(self.buyer["id"], "Samira", "other@example.com", current_password=PASSWORD)
        with self.assertRaises(FoodShareError):
            self.db.update_profile(self.buyer["id"], "Samira", "new@example.com", "not a phone")
        saved = self.db.update_profile(self.seller["id"], "Dana", "cafe@example.com", restaurant_name="New Cafe")
        self.assertEqual(saved["restaurant_name"], "New Cafe")

    def test_change_password_requires_old_password_and_policy(self):
        with self.assertRaises(FoodShareError):
            self.db.change_password(self.buyer["id"], "wrong", "BetterPassword12!")
        with self.assertRaises(FoodShareError):
            self.db.change_password(self.buyer["id"], PASSWORD, "short")
        with self.assertRaises(FoodShareError):
            self.db.change_password(self.buyer["id"], PASSWORD, PASSWORD)
        old_salt = self.buyer["password_salt"]
        self.db.change_password(self.buyer["id"], PASSWORD, "BetterPassword12!")
        self.assertIsNone(self.db.authenticate("buyer@example.com", PASSWORD))
        self.assertIsNotNone(self.db.authenticate("buyer@example.com", "BetterPassword12!"))
        self.assertNotEqual(self.db.user(self.buyer["id"])["password_salt"], old_salt)

    def test_delete_customer_scrubs_identity_reviews_messages_and_releases_stock(self):
        listing, completed, token = self.create_order()
        self.db.complete_pickup(self.seller["id"], token)
        self.db.create_review(self.buyer["id"], completed, 5, "Personal review")
        active = self.db.reserve(self.buyer["id"], listing, 1)
        self.db.toggle_favorite(self.buyer["id"], listing)
        support = self.db.create_ticket(self.buyer["id"], "Private subject", "Private message")
        self.db.reply_ticket(self.admin["id"], support, "Answer quoting private information")
        with self.assertRaises(FoodShareError):
            self.db.delete_account(self.buyer["id"], "wrong")
        self.db.delete_account(self.buyer["id"], PASSWORD)
        deleted = self.db.user(self.buyer["id"])
        self.assertEqual(deleted["is_deleted"], 1)
        self.assertEqual(deleted["phone"], "")
        self.assertNotEqual(deleted["email"], "buyer@example.com")
        self.assertIsNone(self.db.authenticate("buyer@example.com", PASSWORD))
        self.assertEqual(self.db.listing(listing)["reserved"], 0)
        self.assertEqual(self.db.listing(listing)["completed"], 2)
        self.assertEqual(self.db.review_summary(self.seller["id"])["count"], 0)
        messages = self.db.ticket_messages(self.admin["id"], support)
        self.assertTrue(all(row["body"] == "Deleted account content" for row in messages))
        self.assertEqual(self.db.connection.execute("SELECT COUNT(*) FROM favorites WHERE user_id=?", (self.buyer["id"],)).fetchone()[0], 0)
        with self.assertRaises(FoodShareError):
            self.db.create_ticket(self.buyer["id"], "New message", "This must fail")

    def test_delete_restaurant_cancels_orders_and_preserves_anonymous_history(self):
        listing, completed, token = self.create_order(title="Personal phone +77001234567")
        self.db.complete_pickup(self.seller["id"], token)
        self.db.create_review(self.buyer["id"], completed, 5, "Comment mentions restaurant owner's name")
        self.db.connection.execute("UPDATE listings SET moderation_note='Private address and phone' WHERE id=?", (listing,))
        active = self.db.reserve(self.buyer["id"], listing, 1)
        self.db.delete_account(self.seller["id"], PASSWORD)
        statuses = {r["id"]: r["status"] for r in self.db.customer_reservations(self.buyer["id"])}
        self.assertEqual(statuses[completed], "completed")
        self.assertEqual(statuses[active], "cancelled")
        self.assertEqual(self.db.listing(listing)["status"], "removed")
        self.assertEqual(self.db.listing(listing)["address"], "")
        self.assertEqual(self.db.listing(listing)["title"], "Deleted account content")
        self.assertEqual(self.db.listing(listing)["moderation_note"], "")
        self.assertEqual(self.db.review_summary(self.seller["id"])["count"], 0)
        self.assertEqual(self.db.moderation_reviews(self.admin["id"]), [])
        self.assertEqual(self.db.analytics(self.admin["id"])["totals"]["saved_servings"], 2)
        self.assertEqual(self.db.search(), [])

    def test_blocked_user_cannot_write_from_a_cached_session(self):
        listing, reservation, token = self.create_order()
        ticket = self.db.create_ticket(self.buyer["id"], "Support request", "Help with the order")
        self.db.set_blocked(self.admin["id"], self.buyer["id"], True)
        for operation in (
            lambda: self.db.reserve(self.buyer["id"], listing),
            lambda: self.db.toggle_favorite(self.buyer["id"], listing),
            lambda: self.db.update_profile(self.buyer["id"], "Changed", "buyer@example.com"),
            lambda: self.db.change_password(self.buyer["id"], PASSWORD, "AnotherPassword12!"),
            lambda: self.db.delete_account(self.buyer["id"], PASSWORD),
            lambda: self.db.create_ticket(self.buyer["id"], "New support", "Must not work"),
            lambda: self.db.reply_ticket(self.buyer["id"], ticket, "Must not work"),
            lambda: self.db.set_ticket_status(self.buyer["id"], ticket, "closed"),
            lambda: self.db.set_reservation_status(self.buyer["id"], reservation, "cancelled"),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(FoodShareError):
                    operation()
        self.assertEqual(self.db.user(self.buyer["id"])["display_name"], "Samira")
        self.assertEqual(self.db.ticket_messages(self.admin["id"], ticket)[0]["body"], "Help with the order")

    def test_expired_after_code_verification_cannot_complete_any_path(self):
        listing, reservation, token = self.create_order()
        self.assertEqual(self.db.lookup_pickup(self.seller["id"], token)["id"], reservation)
        expired = (datetime.now()-timedelta(seconds=1)).isoformat(timespec="seconds")
        self.db.connection.execute("UPDATE listings SET expires_at=? WHERE id=?", (expired, listing))
        for operation in (
            lambda: self.db.complete_pickup(self.seller["id"], token),
            lambda: self.db.set_reservation_status(self.seller["id"], reservation, "completed"),
        ):
            with self.assertRaises(FoodShareError):
                operation()
        self.assertEqual(self.db.reservation_ticket(self.buyer["id"], reservation)["status"], "reserved")
        self.assertEqual(self.db.analytics(self.admin["id"])["totals"]["saved_servings"], 0)
        self.db.set_reservation_status(self.seller["id"], reservation, "cancelled")

    def test_tampered_well_formed_code_fails_without_changing_order(self):
        _, reservation, token = self.create_order()
        tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
        with self.assertRaises(FoodShareError):
            self.db.lookup_pickup(self.seller["id"], tampered)
        with self.assertRaises(FoodShareError):
            self.db.complete_pickup(self.seller["id"], tampered)
        self.assertEqual(self.db.reservation_ticket(self.buyer["id"], reservation)["status"], "reserved")

    def test_revoked_moderator_cannot_read_other_support_or_moderate(self):
        listing, reservation, token = self.create_order()
        self.db.complete_pickup(self.seller["id"], token)
        review = self.db.create_review(self.buyer["id"], reservation, 5, "Review")
        ticket = self.db.create_ticket(self.buyer["id"], "Private support", "Private body")
        self.db.set_moderator(self.admin["id"], self.other_buyer["id"], True)
        self.assertEqual(len(self.db.ticket_messages(self.other_buyer["id"], ticket)), 1)
        self.db.set_moderator(self.admin["id"], self.other_buyer["id"], False)
        for operation in (
            lambda: self.db.ticket_messages(self.other_buyer["id"], ticket),
            lambda: self.db.reply_ticket(self.other_buyer["id"], ticket, "Unauthorized answer"),
            lambda: self.db.moderate_review(self.other_buyer["id"], review, True),
            lambda: self.db.moderate_listing(self.other_buyer["id"], listing, True),
        ):
            with self.assertRaises(FoodShareError):
                operation()

    def test_last_superadmin_cannot_be_deleted(self):
        with self.assertRaises(FoodShareError):
            self.db.delete_account(self.admin["id"], PASSWORD)
        self.assertIsNotNone(self.db.authenticate("admin@example.com", PASSWORD))
        self.assertTrue(self.db.has_superadmin())

    def test_pickup_token_is_private_single_use_and_owner_checked(self):
        _, reservation, token = self.create_order()
        self.assertRegex(token, r"^FS5-[A-Za-z0-9_-]{16,128}$")
        self.assertNotIn(self.buyer["email"], token)
        with self.assertRaises(FoodShareError):
            self.db.reservation_ticket(self.other_buyer["id"], reservation)
        with self.assertRaises(FoodShareError):
            self.db.lookup_pickup(self.other_seller["id"], token)
        with self.assertRaises(FoodShareError):
            self.db.lookup_pickup(self.seller["id"], "1 OR 1=1")
        found = self.db.lookup_pickup(self.seller["id"], token)
        self.assertEqual(found["id"], reservation)
        self.assertEqual(self.db.complete_pickup(self.seller["id"], token), reservation)
        with self.assertRaises(FoodShareError):
            self.db.complete_pickup(self.seller["id"], token)

    def test_pickup_window_expiry_cancellation_and_blocking(self):
        now = datetime.now().replace(microsecond=0)
        _, order, token = self.create_order(pickup_start=(now+timedelta(minutes=20)).isoformat())
        with self.assertRaises(FoodShareError):
            self.db.complete_pickup(self.seller["id"], token)
        with self.assertRaises(FoodShareError):
            self.db.set_reservation_status(self.seller["id"], order, "completed")
        self.db.set_reservation_status(self.buyer["id"], order, "cancelled")
        with self.assertRaises(FoodShareError):
            self.db.lookup_pickup(self.seller["id"], token)
        _, _, token2 = self.create_order()
        self.db.set_blocked(self.admin["id"], self.buyer["id"], True)
        with self.assertRaises(FoodShareError):
            self.db.complete_pickup(self.seller["id"], token2)

    def test_expired_food_disappears_from_catalog_favorites_and_pickup(self):
        listing, _, token = self.create_order()
        self.db.toggle_favorite(self.buyer["id"], listing)
        expired = (datetime.now()-timedelta(minutes=1)).isoformat(timespec="seconds")
        self.db.connection.execute("UPDATE listings SET expires_at=? WHERE id=?", (expired, listing))
        self.assertEqual(self.db.search(), [])
        self.assertEqual(self.db.favorite_listings(self.buyer["id"]), [])
        with self.assertRaises(FoodShareError):
            self.db.reserve(self.buyer["id"], listing)
        with self.assertRaises(FoodShareError):
            self.db.complete_pickup(self.seller["id"], token)

    def test_food_fields_validation_and_storage(self):
        listing = self.db.create_listing(self.seller["id"], listing_values())
        result = self.db.listing(listing)
        self.assertEqual(result["ingredients"], "Ұн, су")
        self.assertEqual(result["allergens"], "Бидай")
        self.assertEqual(result["storage_conditions"], "Мекеме көрсеткен шарттар")
        for invalid in (
            listing_values(expires_at="not a date"),
            listing_values(expires_at=(datetime.now()+timedelta(minutes=1)).isoformat()),
            listing_values(pickup_start=datetime.now().isoformat()+"+05:00"),
            listing_values(ingredients="x"*1201), listing_values(quantity=1.5),
        ):
            with self.assertRaises(FoodShareError):
                self.db.create_listing(self.seller["id"], invalid)

    def test_analytics_uses_completed_orders_price_snapshots_and_scope(self):
        listing, reservation, token = self.create_order()
        self.db.update_listing(self.seller["id"], listing, listing_values(price=1200, original_price=1600))
        self.assertEqual(self.db.customer_reservations(self.buyer["id"])[0]["price"], 500)
        self.db.complete_pickup(self.seller["id"], token)
        unfinished = self.db.reserve(self.other_buyer["id"], listing, 1)
        cancelled = self.db.reserve(self.buyer["id"], listing, 1)
        self.db.set_reservation_status(self.buyer["id"], cancelled, "cancelled")
        result = self.db.analytics(self.seller["id"])
        self.assertEqual(result["totals"]["saved_servings"], 2)
        self.assertEqual(result["totals"]["total_paid"], 1000)
        self.assertEqual(result["totals"]["savings"], 2000)
        self.assertEqual(result["totals"]["active_orders"], 1)
        self.assertEqual(result["totals"]["cancelled_orders"], 1)
        self.assertEqual(sum(day["servings"] for day in result["daily"]), 2)
        self.assertEqual(result["categories"], [{"category": "bakery", "servings": 2}])
        self.assertEqual(self.db.analytics(self.other_seller["id"])["totals"]["saved_servings"], 0)
        self.assertEqual(self.db.analytics(self.other_buyer["id"])["totals"]["savings"], 0)
        self.assertEqual(self.db.analytics(self.admin["id"])["totals"]["savings"], 2000)

    def test_analytics_excludes_samples_by_default_and_rejects_moderator(self):
        _, _, token = self.create_order(sample=True)
        self.db.complete_pickup(self.seller["id"], token)
        self.assertEqual(self.db.analytics(self.seller["id"])["totals"]["saved_servings"], 0)
        self.assertEqual(self.db.analytics(self.seller["id"], include_samples=True)["totals"]["saved_servings"], 2)
        self.db.set_moderator(self.admin["id"], self.other_buyer["id"], True)
        with self.assertRaises(FoodShareError):
            self.db.analytics(self.other_buyer["id"])

    def test_review_requires_completed_owned_order_and_is_unique(self):
        _, reservation, token = self.create_order()
        with self.assertRaises(FoodShareError):
            self.db.create_review(self.buyer["id"], reservation, 5, "Too soon")
        self.db.complete_pickup(self.seller["id"], token)
        with self.assertRaises(FoodShareError):
            self.db.create_review(self.other_buyer["id"], reservation, 5, "Not mine")
        with self.assertRaises(FoodShareError):
            self.db.create_review(self.buyer["id"], reservation, 6, "Not valid")
        review = self.db.create_review(self.buyer["id"], reservation, 4, "Жақсы!")
        with self.assertRaises(FoodShareError):
            self.db.create_review(self.buyer["id"], reservation, 1, "Duplicate")
        self.assertEqual(self.db.customer_reservations(self.buyer["id"])[0]["review_id"], review)
        self.assertEqual(self.db.review_summary(self.seller["id"]), {"average": 4.0, "count": 1})
        with self.assertRaises(FoodShareError):
            self.db.moderate_review(self.seller["id"], review, True)
        self.db.moderate_review(self.admin["id"], review, True)
        self.assertEqual(self.db.reviews_for_restaurant(self.seller["id"]), [])
        self.assertEqual(self.db.review_summary(self.seller["id"])["count"], 0)
        self.db.moderate_review(self.admin["id"], review, False)
        self.assertEqual(len(self.db.reviews_for_restaurant(self.seller["id"])), 1)

    def test_support_owner_staff_permissions_and_closed_ticket(self):
        ticket = self.db.create_ticket(self.buyer["id"], "Көмек керек", "Брондау туралы сұрақ")
        self.assertEqual(len(self.db.tickets(self.buyer["id"])), 1)
        self.assertEqual(self.db.tickets(self.other_buyer["id"]), [])
        for call in (
            lambda: self.db.ticket_messages(self.other_buyer["id"], ticket),
            lambda: self.db.reply_ticket(self.other_buyer["id"], ticket, "Wrong account"),
            lambda: self.db.set_ticket_status(self.other_buyer["id"], ticket, "closed"),
        ):
            with self.assertRaises(FoodShareError):
                call()
        self.db.reply_ticket(self.admin["id"], ticket, "Сұрағыңыз қабылданды")
        self.assertEqual(len(self.db.ticket_messages(self.buyer["id"], ticket)), 2)
        self.db.set_ticket_status(self.admin["id"], ticket, "closed")
        with self.assertRaises(FoodShareError):
            self.db.reply_ticket(self.buyer["id"], ticket, "Closed")
        self.db.set_ticket_status(self.buyer["id"], ticket, "open")
        self.db.reply_ticket(self.buyer["id"], ticket, "Рақмет")
        self.assertEqual(len(self.db.ticket_messages(self.admin["id"], ticket)), 3)

    def test_parallel_reservation_cannot_oversell_last_portion(self):
        listing = self.db.create_listing(self.seller["id"], listing_values(quantity=1))
        barrier = threading.Barrier(2)
        results = []
        def reserve(user_id):
            db = Database(self.path)
            try:
                barrier.wait(timeout=3)
                try:
                    db.reserve(user_id, listing, 1)
                    results.append("reserved")
                except FoodShareError:
                    results.append("unavailable")
            finally:
                db.close()
        threads = [threading.Thread(target=reserve, args=(user["id"],)) for user in (self.buyer, self.other_buyer)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=5)
        self.assertCountEqual(results, ["reserved", "unavailable"])
        self.assertEqual(self.db.listing(listing)["reserved"], 1)

    def test_migration_backup_preserves_original_database_and_is_idempotent(self):
        legacy_path = Path(self.folder.name)/"legacy.db"
        legacy = sqlite3.connect(legacy_path)
        legacy.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY,display_name TEXT NOT NULL,email TEXT UNIQUE,
                password_hash TEXT,password_salt TEXT,role TEXT,restaurant_name TEXT DEFAULT '',created_at TEXT);
            CREATE TABLE listings(id INTEGER PRIMARY KEY,owner_id INTEGER,title TEXT,description TEXT DEFAULT '',
                category TEXT,original_price INTEGER,price INTEGER,quantity INTEGER,address TEXT,
                pickup_start TEXT,pickup_end TEXT,status TEXT DEFAULT 'active',created_at TEXT,updated_at TEXT);
            CREATE TABLE reservations(id INTEGER PRIMARY KEY,listing_id INTEGER,customer_id INTEGER,
                quantity INTEGER,status TEXT,created_at TEXT);
        """)
        salt = os.urandom(16)
        for user_id, role in ((1, "restaurant"), (2, "customer")):
            legacy.execute("INSERT INTO users VALUES (?,?,?,?,?,?,?,?)",
                (user_id, "Old User", f"old{user_id}@example.com", hash_password(PASSWORD, salt), salt.hex(), role, "Old Cafe", now_iso()))
        data = listing_values()
        legacy.execute("INSERT INTO listings VALUES (1,1,?,?,?,?,?,?,?,?,?,?,?,?)",
            (data["title"], "Original description", "bakery", 1500, 500, 6, data["address"],
             data["pickup_start"], data["pickup_end"], "active", now_iso(), now_iso()))
        legacy.execute("INSERT INTO reservations VALUES (1,1,2,2,'completed',?)", (now_iso(),))
        legacy.commit()
        legacy.close()
        migrated = Database(legacy_path)
        backup_path = migrated.migration_backup
        self.assertTrue(Path(backup_path).is_file())
        self.assertEqual(migrated.listing(1)["description"], "Original description")
        self.assertEqual(migrated.listing(1)["expires_at"], "")
        self.assertIsNotNone(migrated.authenticate("old2@example.com", PASSWORD))
        self.assertEqual(migrated.analytics(1)["totals"]["savings"], 2000)
        self.assertEqual(migrated.analytics(1)["totals"]["estimated_orders"], 1)
        token = migrated.reservation_ticket(2, 1)["pickup_token"]
        migrated.close()
        original = sqlite3.connect(backup_path)
        self.assertNotIn("phone", {row[1] for row in original.execute("PRAGMA table_info(users)")})
        self.assertEqual(original.execute("SELECT description FROM listings WHERE id=1").fetchone()[0], "Original description")
        original.close()
        migrated = Database(legacy_path)
        self.assertIsNone(migrated.migration_backup)
        self.assertEqual(migrated.reservation_ticket(2, 1)["pickup_token"], token)
        self.assertEqual(len(list((legacy_path.parent/"backups").glob("*.db"))), 1)
        migrated.close()

    def test_memory_database_does_not_create_backup(self):
        db = Database(":memory:")
        self.assertIsNone(db.migration_backup)
        self.assertEqual(db.get_meta("schema_version"), "5")
        db.close()


if __name__ == "__main__":
    unittest.main()
