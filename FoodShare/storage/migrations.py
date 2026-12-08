"""Бұрынғы базаны жоғалтпай жаңарту және жаңартудың резервтік көшірмесі."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from .common import new_pickup_token


BASE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL, password_salt TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('customer','restaurant')),
    restaurant_name TEXT NOT NULL DEFAULT '',
    is_blocked INTEGER NOT NULL DEFAULT 0,
    phone TEXT NOT NULL DEFAULT '', is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'other',
    original_price INTEGER NOT NULL DEFAULT 0 CHECK(original_price>=0),
    price INTEGER NOT NULL CHECK(price>=0), quantity INTEGER NOT NULL CHECK(quantity>=0),
    address TEXT NOT NULL, pickup_start TEXT NOT NULL, pickup_end TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed','removed')),
    image_path TEXT NOT NULL DEFAULT '', is_sample INTEGER NOT NULL DEFAULT 0,
    is_hidden INTEGER NOT NULL DEFAULT 0, moderation_note TEXT NOT NULL DEFAULT '',
    ingredients TEXT NOT NULL DEFAULT '', allergens TEXT NOT NULL DEFAULT '',
    storage_conditions TEXT NOT NULL DEFAULT '', expires_at TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL, CHECK(pickup_end>pickup_start)
);
CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL REFERENCES listings(id),
    customer_id INTEGER NOT NULL REFERENCES users(id),
    quantity INTEGER NOT NULL CHECK(quantity>0),
    status TEXT NOT NULL DEFAULT 'reserved' CHECK(status IN ('reserved','completed','cancelled')),
    created_at TEXT NOT NULL, pickup_token TEXT NOT NULL DEFAULT '',
    unit_price INTEGER NOT NULL DEFAULT 0, unit_original_price INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT NOT NULL DEFAULT '', price_snapshot_estimated INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS favorites (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    PRIMARY KEY(user_id,listing_id)
);
CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS staff_roles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id),
    staff_role TEXT NOT NULL CHECK(staff_role IN ('moderator','superadmin')),
    assigned_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL UNIQUE REFERENCES reservations(id),
    customer_id INTEGER NOT NULL REFERENCES users(id),
    restaurant_id INTEGER NOT NULL REFERENCES users(id),
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    body TEXT NOT NULL DEFAULT '', is_hidden INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS support_tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id),
    subject TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed')),
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS support_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id INTEGER NOT NULL REFERENCES support_tickets(id),
    sender_id INTEGER NOT NULL REFERENCES users(id), body TEXT NOT NULL, created_at TEXT NOT NULL
);
"""


def _columns(db, table):
    # Table names here are internal constants, never user input.
    return {row["name"] for row in db.connection.execute(f"PRAGMA table_info({table})")}


def initialize_database(db):
    tables = {row["name"] for row in db.connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    prior_version = 0
    if "app_meta" in tables:
        row = db.connection.execute("SELECT value FROM app_meta WHERE key='schema_version'").fetchone()
        if row and str(row["value"]).isdigit():
            prior_version = int(row["value"])
    if "users" in tables and prior_version < 5 and db.path != ":memory:":
        source = Path(db.path)
        folder = source.parent / "backups"
        folder.mkdir(parents=True, exist_ok=True)
        name = f"{source.stem}_before_phase5_{datetime.now():%Y%m%d_%H%M%S}_{uuid4().hex[:6]}.db"
        target = folder / name
        destination = sqlite3.connect(target)
        try:
            db.connection.backup(destination)
        finally:
            destination.close()
        db.migration_backup = str(target)

    db.connection.executescript(BASE_SCHEMA)
    with db.transaction():
        user_columns = _columns(db, "users")
        for name, spec in {
            "is_blocked": "INTEGER NOT NULL DEFAULT 0", "phone": "TEXT NOT NULL DEFAULT ''",
            "is_deleted": "INTEGER NOT NULL DEFAULT 0",
        }.items():
            if name not in user_columns:
                db.connection.execute(f"ALTER TABLE users ADD COLUMN {name} {spec}")
        listing_columns = _columns(db, "listings")
        for name, spec in {
            "image_path": "TEXT NOT NULL DEFAULT ''", "is_sample": "INTEGER NOT NULL DEFAULT 0",
            "is_hidden": "INTEGER NOT NULL DEFAULT 0", "moderation_note": "TEXT NOT NULL DEFAULT ''",
            "ingredients": "TEXT NOT NULL DEFAULT ''", "allergens": "TEXT NOT NULL DEFAULT ''",
            "storage_conditions": "TEXT NOT NULL DEFAULT ''", "expires_at": "TEXT NOT NULL DEFAULT ''",
        }.items():
            if name not in listing_columns:
                db.connection.execute(f"ALTER TABLE listings ADD COLUMN {name} {spec}")
        reservation_columns = _columns(db, "reservations")
        prices_were_missing = "unit_price" not in reservation_columns
        for name, spec in {
            "pickup_token": "TEXT NOT NULL DEFAULT ''", "unit_price": "INTEGER NOT NULL DEFAULT 0",
            "unit_original_price": "INTEGER NOT NULL DEFAULT 0", "completed_at": "TEXT NOT NULL DEFAULT ''",
            "price_snapshot_estimated": "INTEGER NOT NULL DEFAULT 0",
        }.items():
            if name not in reservation_columns:
                db.connection.execute(f"ALTER TABLE reservations ADD COLUMN {name} {spec}")
        # Do not invent an expiry date for legacy food. Empty means unknown;
        # the existing collection end remains the latest possible pickup.
        for row in db.connection.execute("SELECT id FROM reservations WHERE pickup_token=''").fetchall():
            db.connection.execute("UPDATE reservations SET pickup_token=? WHERE id=?",
                                  (new_pickup_token(), row["id"]))
        if prices_were_missing:
            db.connection.execute("""UPDATE reservations SET
                unit_price=(SELECT price FROM listings WHERE id=reservations.listing_id),
                unit_original_price=(SELECT original_price FROM listings WHERE id=reservations.listing_id),
                price_snapshot_estimated=1""")
        db.connection.execute("""UPDATE reservations SET completed_at=created_at,
            price_snapshot_estimated=1 WHERE status='completed' AND completed_at=''""")
        for sql in (
            "CREATE INDEX IF NOT EXISTS idx_listings_status_end ON listings(status,pickup_end)",
            "CREATE INDEX IF NOT EXISTS idx_listings_owner ON listings(owner_id)",
            "CREATE INDEX IF NOT EXISTS idx_reservations_customer ON reservations(customer_id,status)",
            "CREATE INDEX IF NOT EXISTS idx_reservations_listing ON reservations(listing_id,status)",
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_reservations_token ON reservations(pickup_token)",
            "CREATE INDEX IF NOT EXISTS idx_reviews_restaurant ON reviews(restaurant_id,is_hidden)",
            "CREATE INDEX IF NOT EXISTS idx_support_owner ON support_tickets(user_id,status)",
        ):
            db.connection.execute(sql)
        db.set_meta("schema_version", "5")
