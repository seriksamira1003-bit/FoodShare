"""Уақытша оқу базасымен интерфейс суреттерін жасау.

Бұл құрал негізгі foodshare.db файлын ашпайды және өзгерпейді.
Іске қосу: python tools/capture_ui.py
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QSettings
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QScrollArea
from app import FoodShareWindow
from database import Database
from seed_data import prepare_first_launch


def main():
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    output = ROOT / "screenshots"
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="foodshare_capture_") as folder:
        db = Database(Path(folder) / "sample.db")
        prepare_first_launch(db)
        admin = db.bootstrap_superadmin("Әкімші", "admin@school.example", "Example-Admin123!")
        buyer = db.authenticate("student@foodshare.example", "SampleFood123!")
        seller = db.authenticate("sample1@foodshare.example", "SampleFood123!")
        rows = db.search()
        for index, listing in enumerate(rows[:7]):
            order = db.reserve(buyer["id"], listing["id"], 1 + index % 2)
            token = db.reservation_ticket(buyer["id"], order)["pickup_token"]
            db.complete_pickup(listing["owner_id"], token)
            timestamp = (datetime.now() - timedelta(days=6-index)).replace(microsecond=0).isoformat()
            db.connection.execute("UPDATE reservations SET created_at=?,completed_at=? WHERE id=?", (timestamp, timestamp, order))
            if listing["owner_id"] == seller["id"]:
                db.create_review(buyer["id"], order, 5, "Оқу пікірі: тапсырысты алу ыңғайлы болды.")
        listing = next(row for row in db.search() if row["owner_id"] == seller["id"])
        active_order = db.reserve(buyer["id"], listing["id"])
        token = db.reservation_ticket(buyer["id"], active_order)["pickup_token"]
        ticket = db.create_ticket(buyer["id"], "QR кодын алу туралы", "Брондау кодын қай жерден сақтауға болады?")
        db.reply_ticket(admin["id"], ticket, "Брондауларым бөліміне өтіп, QR бетін ашыңыз. PNG сақтау батырмасын басыңыз.")
        window = FoodShareWindow(db)
        window.settings = QSettings(str(Path(folder)/"screen.ini"), QSettings.Format.IniFormat)
        window.info = lambda text: None
        window.warning = lambda text: print("UI warning:", text)
        window.confirm = lambda text: True
        window.large = False
        window.contrast = False
        window.lang = "kk"
        window._set_locale()
        window.resize(1366, 920)
        window.show()

        def capture(filename, page, user=None, selected=None, bottom=False):
            window.user = user
            window.go(page, selected)
            QTest.qWait(220)
            if bottom:
                scroll = window.findChild(QScrollArea, "content_scroll")
                scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
                QTest.qWait(30)
            path = output/filename
            if not window.grab().save(str(path)):
                raise RuntimeError("Screenshot could not be saved")
            print(path)

        capture("phase5_home_kk.png", "home", buyer)
        capture("phase5_profile_kk.png", "edit_profile", buyer)
        capture("phase5_password_kk.png", "change_password", buyer)
        capture("phase5_qr_kk.png", "ticket", buyer, active_order)
        window.user = seller
        window.go("pickup")
        window.findChild(QLineEdit, "pickup_token_entry").setText(token)
        window.findChild(QPushButton, "verify_pickup_code").click()
        QTest.qWait(220)
        window.grab().save(str(output/"phase5_pickup_kk.png"))
        capture("phase5_food_form_kk.png", "edit", seller, listing["id"], bottom=True)
        window.analytics_samples = True
        window.analytics_days = 7
        capture("phase5_analytics_kk.png", "stats", admin)
        capture("phase5_reviews_kk.png", "reviews", buyer, seller["id"])
        capture("phase5_faq_kk.png", "faq", buyer)
        capture("phase5_support_kk.png", "support_thread", admin, ticket)
        window.lang = "ru"; window._set_locale()
        window.large = True; window.contrast = True; window.resize(990, 650)
        capture("phase5_accessibility_ru.png", "profile", admin)
        window.close()
        db.close()


if __name__ == "__main__":
    main()
