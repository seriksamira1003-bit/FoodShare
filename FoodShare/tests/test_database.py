import tempfile
import unittest
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from database import Database, FoodShareError
from seed_data import prepare_first_launch
from security import generate_password, valid_password


def offer(**changes):
    # Food can only be handed out during the actual collection window.
    first=datetime.now()-timedelta(minutes=10)
    data={"title":"Тоқаш","description":"Жаңа піскен нан","category":"bakery",
          "original_price":1000,"price":400,"quantity":3,"address":"Астана, орталық",
          "pickup_start":first.isoformat(timespec="seconds"),
          "pickup_end":(first+timedelta(hours=1)).isoformat(timespec="seconds")}
    data.update(changes)
    return data


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"test.db"
        self.db=Database(self.path)
        self.seller=self.db.register("Dana","cafe@example.com","Strong-pass-123!","restaurant","Dala Cafe")
        self.buyer=self.db.register("Aruzhan","food@example.com","Strong-pass-456!","customer")

    def tearDown(self):
        self.db.close();self.tmp.cleanup()

    def test_registration_authentication_and_roles(self):
        self.assertIsNone(self.db.authenticate("food@example.com","incorrect"))
        self.assertEqual(self.db.authenticate("FOOD@example.com","Strong-pass-456!")["id"],self.buyer["id"])
        self.assertNotEqual(self.buyer["password_hash"],"Strong-pass-456!")
        with self.assertRaises(FoodShareError):
            self.db.register("Again","FOOD@example.com","Another-pass-123!","customer")
        with self.assertRaises(FoodShareError):
            self.db.register("M","x@a.kz","short","customer")
        with self.assertRaises(FoodShareError):
            self.db.create_listing(self.buyer["id"],offer())

    def test_create_search_edit_and_persistence(self):
        item=self.db.create_listing(self.seller["id"],offer())
        self.assertEqual(len(self.db.search()),1)
        self.assertEqual(len(self.db.search("дала")),0)
        self.assertEqual(len(self.db.search("Dala")),1)
        self.assertEqual(len(self.db.search(category="bakery",price="paid")),1)
        self.assertEqual(len(self.db.search(price="free")),0)
        self.assertEqual(len(self.db.search("%' OR 1=1 --")),0)
        with self.assertRaises(FoodShareError):self.db.update_listing(self.buyer["id"],item,offer(price=200))
        self.db.update_listing(self.seller["id"],item,offer(price=200))
        self.assertEqual(self.db.listing(item)["price"],200)
        self.db.close();self.db=Database(self.path)
        self.assertEqual(self.db.listing(item)["price"],200)

    def test_validation(self):
        for values in (offer(price=-1),offer(price=1500),offer(quantity=0),
                       offer(pickup_end=(datetime.now()-timedelta(hours=1)).isoformat()),
                       offer(address="bad"),offer(category="invalid")):
            with self.assertRaises(FoodShareError):self.db.create_listing(self.seller["id"],values)

    def test_favorites_and_reservation_inventory(self):
        item=self.db.create_listing(self.seller["id"],offer())
        self.assertTrue(self.db.toggle_favorite(self.buyer["id"],item))
        self.assertIn(item,self.db.favorite_ids(self.buyer["id"]))
        self.assertFalse(self.db.toggle_favorite(self.buyer["id"],item))
        reservation=self.db.reserve(self.buyer["id"],item,2)
        self.assertEqual(self.db.listing(item)["reserved"],2)
        with self.assertRaises(FoodShareError):self.db.reserve(self.buyer["id"],item,2)
        with self.assertRaises(FoodShareError):self.db.remove_listing(self.seller["id"],item)
        with self.assertRaises(FoodShareError):self.db.update_listing(self.seller["id"],item,offer(quantity=1))
        with self.assertRaises(FoodShareError):self.db.set_reservation_status(self.buyer["id"],reservation,"completed")
        self.db.set_reservation_status(self.seller["id"],reservation,"completed")
        self.assertEqual(self.db.listing(item)["completed"],2)
        self.assertEqual(self.db.stats(self.seller["id"])["saved_servings"],2)
        self.assertEqual(self.db.listing(item)["quantity"]-self.db.listing(item)["completed"],1)

    def test_cancel_release_and_soft_delete(self):
        item=self.db.create_listing(self.seller["id"],offer(quantity=1))
        reservation=self.db.reserve(self.buyer["id"],item,1)
        self.assertEqual(len(self.db.search()),0)
        self.db.set_reservation_status(self.buyer["id"],reservation,"cancelled")
        self.assertEqual(len(self.db.search()),1)
        self.db.remove_listing(self.seller["id"],item)
        self.assertEqual(len(self.db.search()),0)
        self.assertEqual(self.db.listing(item)["status"],"removed")

    def test_photos_and_sample_examples_are_persistent_and_idempotent(self):
        item=self.db.create_listing(self.seller["id"],offer(image_path="uploads/test.jpg"))
        self.assertEqual(self.db.listing(item)["image_path"],"uploads/test.jpg")
        self.assertEqual(self.db.listing(item)["is_sample"],0)
        self.db.update_listing(self.seller["id"],item,offer(image_path="assets/bakery.png"))
        self.assertEqual(self.db.listing(item)["image_path"],"assets/bakery.png")
        with self.assertRaises(FoodShareError):
            self.db.create_listing(self.seller["id"],offer(image_path="../../secrets.png"))
        with self.assertRaises(FoodShareError):
            self.db.create_listing(self.seller["id"],offer(image_path="/tmp/private.jpg"))
        # Existing real listings stop automatic example insertion.
        self.assertEqual(prepare_first_launch(self.db),0)
        self.assertEqual(len(self.db.search()),1)
        self.assertEqual(prepare_first_launch(self.db),0)

    def test_empty_database_gets_ten_labeled_photo_examples_only_once(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Database(Path(folder)/"examples.db")
            self.assertEqual(prepare_first_launch(db),10)
            offers=db.search()
            self.assertEqual(len(offers),10)
            self.assertTrue(all(x["is_sample"] for x in offers))
            self.assertTrue(all(x["image_path"].startswith("assets/") for x in offers))
            self.assertEqual(prepare_first_launch(db),0)
            self.assertEqual(len(db.search()),10)
            db.close()
            db=Database(Path(folder)/"examples.db")
            self.assertEqual(prepare_first_launch(db),0)
            self.assertEqual(len(db.search()),10)
            db.close()

    def test_legacy_database_columns_migrate_without_erasing_data(self):
        # Simulate an older release with neither photo nor sample columns.
        self.db.close()
        conn=sqlite3.connect(self.path)
        conn.execute("ALTER TABLE listings DROP COLUMN is_sample")
        conn.execute("ALTER TABLE listings DROP COLUMN image_path")
        conn.execute("ALTER TABLE listings DROP COLUMN moderation_note")
        conn.execute("ALTER TABLE listings DROP COLUMN is_hidden")
        conn.execute("ALTER TABLE users DROP COLUMN is_blocked")
        conn.commit();conn.close()
        self.db=Database(self.path)
        names={row["name"] for row in self.db.connection.execute("PRAGMA table_info(listings)")}
        self.assertIn("image_path",names)
        self.assertIn("is_sample",names)
        self.assertIn("is_hidden",names)
        self.assertIn("moderation_note",names)
        self.assertIsNotNone(self.db.user(self.seller["id"]))

    def test_superadmin_moderator_and_blocking_permissions(self):
        listing_id=self.db.create_listing(self.seller["id"],offer())
        self.assertFalse(self.db.has_superadmin())
        admin=self.db.bootstrap_superadmin("Supervisor","admin@foodshare.test","Secure-Admin12!")
        self.assertEqual(admin["role"],"superadmin")
        self.assertTrue(self.db.has_superadmin())
        with self.assertRaises(FoodShareError):
            self.db.bootstrap_superadmin("Again","again@foodshare.test","Secure-Admin12!")
        self.assertNotIn("password_hash",self.db.list_users(admin["id"])[0])
        with self.assertRaises(FoodShareError):
            self.db.set_moderator(self.buyer["id"],self.seller["id"],True)
        self.db.set_moderator(admin["id"],self.buyer["id"],True)
        self.assertEqual(self.db.authenticate("food@example.com","Strong-pass-456!")["role"],"moderator")
        self.db.moderate_listing(self.buyer["id"],listing_id,True)
        self.assertEqual(len(self.db.search()),0)
        with self.assertRaises(FoodShareError):
            self.db.reserve(self.buyer["id"],listing_id,1)
        self.db.moderate_listing(admin["id"],listing_id,False)
        self.assertEqual(len(self.db.search()),1)
        self.db.set_moderator(admin["id"],self.buyer["id"],False)
        self.assertEqual(self.db.user(self.buyer["id"])["role"],"customer")
        self.db.set_blocked(admin["id"],self.seller["id"],True)
        self.assertIsNone(self.db.authenticate("cafe@example.com","Strong-pass-123!"))
        self.assertEqual(len(self.db.search()),0)
        with self.assertRaises(FoodShareError):
            self.db.create_listing(self.seller["id"],offer())
        self.db.set_blocked(admin["id"],self.seller["id"],False)
        self.assertEqual(len(self.db.search()),1)
        with self.assertRaises(FoodShareError):
            self.db.set_blocked(admin["id"],admin["id"],True)
        self.db.admin_remove_listing(admin["id"],listing_id)
        self.assertEqual(len(self.db.search()),0)

    def test_password_generator_and_policy(self):
        for _ in range(20):
            new_password=generate_password()
            self.assertTrue(valid_password(new_password))
            self.assertEqual(len(new_password),18)
        for bad in ("password123","PASSWORD123!","Abcdefghij1","Aa1!", "abcdeFGHIJ!"):
            self.assertFalse(valid_password(bad))


if __name__=="__main__":
    unittest.main()
