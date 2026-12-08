"""UI smoke and click-through tests; all writes stay in temporary databases."""
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt, QSettings, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QLabel, QLineEdit,
    QPushButton, QScrollArea, QTableWidget, QTextEdit,
)
from app import FoodShareWindow
from database import Database
from services.qr_service import qr_png_bytes, read_qr_image


def food():
    now = datetime.now()
    return {
        "title": "Нан себеті", "description": "Оқу тесті", "category": "bakery",
        "original_price": 1200, "price": 400, "quantity": 12,
        "address": "Оқу мекенжайы, 10", "image_path": "assets/bakery.png",
        "pickup_start": (now-timedelta(minutes=30)).isoformat(timespec="seconds"),
        "pickup_end": (now+timedelta(hours=2)).isoformat(timespec="seconds"),
        "expires_at": (now+timedelta(hours=3)).isoformat(timespec="seconds"),
        "ingredients": "Ұн, су, тұз", "allergens": "Бидай және глютен",
        "storage_conditions": "Оқу мысалы",
    }


class UISmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.temp.name)/"ui.db")
        self.window = FoodShareWindow(self.db)
        self.old_settings = {
            key: self.window.settings.value(key, None)
            for key in ("language", "large_text", "high_contrast")
        }
        self.window.settings = QSettings(str(Path(self.temp.name)/"settings.ini"), QSettings.Format.IniFormat)
        self.messages, self.errors = [], []
        self.window.info = self.messages.append
        self.window.warning = self.errors.append
        self.window.confirm = lambda text: True
        self.window.large = False
        self.window.contrast = False
        self.window.resize(1280, 850)
        self.window.show()
        self.admin = self.db.bootstrap_superadmin("Admin", "admin@school.test", "Admin-strong123!")
        self.seller = self.db.register("Мекеме", "seller@school.test", "Seller-strong123!", "restaurant", "Dala Cafe")
        self.buyer = self.db.register("Алуа", "buyer@school.test", "Buyer-strong123!", "customer")
        mod = self.db.register("Модератор", "mod@school.test", "Moder-strong123!", "customer")
        self.db.set_moderator(self.admin["id"], mod["id"], True)
        self.mod = self.db.user(mod["id"])
        self.item = self.db.create_listing(self.seller["id"], food())

    def tearDown(self):
        self.window.close()
        self.app.processEvents()
        self.db.close()
        self.temp.cleanup()

    def go(self, page, user=None, selected=None):
        self.window.user = user
        self.window.go(page, selected)
        self.app.processEvents()
        QTest.qWait(4)

    def get(self, cls, name):
        result = self.window.centralWidget().findChild(cls, name)
        self.assertIsNotNone(result, name)
        return result

    def click(self, name):
        button = self.get(QPushButton, name)
        self.assertTrue(button.isEnabled(), name)
        button.click()
        self.app.processEvents()

    def test_all_pages_and_languages_render_with_valid_records(self):
        active = self.db.reserve(self.buyer["id"], self.item)
        complete = self.db.reserve(self.buyer["id"], self.item)
        self.db.complete_pickup(self.seller["id"], self.db.reservation_ticket(self.buyer["id"], complete)["pickup_token"])
        support = self.db.create_ticket(self.buyer["id"], "QR сұрағы", "QR кодымды қайдан ашамын?")
        seller_pages = {"add", "edit", "mine", "incoming", "pickup", "stats"}
        customer_pages = {"favorites", "reservations", "profile", "edit_profile", "change_password",
                          "delete_account", "chat", "ticket", "write_review", "support", "support_thread"}
        for lang in ("kk", "ru", "en"):
            self.go("home")
            self.window.set_language(lang)
            for page in self.window.PAGES:
                if page == "admin_setup":
                    continue
                user = self.seller if page in seller_pages else self.buyer if page in customer_pages else None
                if page in {"moderation", "review_moderation"}: user = self.mod
                if page == "manage_users": user = self.admin
                selected = self.item
                if page == "ticket": selected = active
                if page == "write_review": selected = complete
                if page == "reviews": selected = self.seller["id"]
                if page == "support_thread": selected = support
                self.go(page, user, selected)
                self.assertEqual(self.window.page, page, (page, lang))
                title_key = "pickup_verification" if page == "pickup" else page
                self.assertEqual(self.get(QLabel, "page_heading").text(), self.window.t(title_key))
        self.assertEqual(self.errors, [])
        with tempfile.TemporaryDirectory() as folder:
            fresh = Database(Path(folder)/"fresh.db")
            setup = FoodShareWindow(fresh)
            setup.go("admin_setup")
            self.assertEqual(setup.page, "admin_setup")
            setup.close()
            fresh.close()

    def test_profile_password_delete_clicks(self):
        self.go("edit_profile", self.buyer)
        self.get(QLineEdit, "name").setText("Алуа жаңартылған")
        self.get(QLineEdit, "phone").setText("+7 700 123 45 67")
        self.click("save_profile")
        self.assertEqual(self.window.page, "profile")
        self.assertEqual(self.db.user(self.buyer["id"])["phone"], "+77001234567")
        self.assertEqual(self.get(QLabel, "sidebar_account_name").text(), "Алуа жаңартылған")
        self.go("change_password", self.buyer)
        self.get(QLineEdit, "current_password").setText("Buyer-strong123!")
        self.get(QLineEdit, "new_password").setText("New-strong456!")
        self.get(QLineEdit, "confirm_password").setText("New-strong456!")
        self.click("save_password")
        self.assertIsNone(self.db.authenticate("buyer@school.test", "Buyer-strong123!"))
        self.assertIsNotNone(self.db.authenticate("buyer@school.test", "New-strong456!"))
        self.go("delete_account", self.db.user(self.buyer["id"]))
        self.get(QLineEdit, "current_password").setText("New-strong456!")
        self.get(QCheckBox, "delete_acknowledgement").setChecked(True)
        self.click("confirm_delete_account")
        self.assertIsNone(self.window.user)
        self.assertIsNone(self.db.authenticate("buyer@school.test", "New-strong456!"))
        self.assertEqual(self.errors, [])

    def test_qr_export_import_pickup_review_and_analytics(self):
        self.go("details", self.buyer, self.item)
        def accept_quantity():
            dialog = QApplication.activeModalWidget()
            dialog.setIntValue(2)
            dialog.accept()
        QTimer.singleShot(0, accept_quantity)
        self.window.reserve(self.item)
        self.app.processEvents()
        rows = self.db.customer_reservations(self.buyer["id"])
        self.assertEqual(len(rows), 1)
        reservation = rows[0]
        self.assertEqual(self.window.page, "ticket")
        image_path = Path(self.temp.name)/"order.png"
        with patch("ui.qr_pickup.QFileDialog.getSaveFileName", return_value=(str(image_path), "PNG")):
            self.click("save_qr_image")
        self.assertTrue(image_path.is_file())
        self.assertEqual(read_qr_image(image_path), reservation["pickup_token"])
        self.go("pickup", self.seller)
        with patch("ui.qr_pickup.QFileDialog.getOpenFileName", return_value=(str(image_path), "PNG")):
            self.click("import_qr_image")
        self.click("confirm_pickup")
        self.assertEqual(self.db.reservation_ticket(self.buyer["id"], reservation["id"])["status"], "completed")
        self.go("reservations", self.buyer)
        self.click(f"review_order_{reservation['id']}")
        self.get(QTextEdit, "review_body").setPlainText("Дәмді нан, рахмет!")
        self.get(QComboBox, "review_rating").setCurrentIndex(4)
        self.click("submit_review")
        self.assertEqual(self.db.review_summary(self.seller["id"]), {"average": 5.0, "count": 1})
        self.go("stats", self.buyer)
        table = self.get(QTableWidget, "analytics_data")
        self.assertEqual(sum(int(table.item(i, 1).text()) for i in range(table.rowCount())), 2)
        self.assertEqual(self.db.analytics(self.buyer["id"])["totals"]["savings"], 1600)
        self.assertEqual(self.errors, [])

    def test_support_create_staff_reply_close_and_reopen(self):
        self.go("support", self.buyer)
        self.get(QLineEdit, "ticket_subject").setText("Брондау туралы")
        self.get(QTextEdit, "support_body").setPlainText("Кодты қайдан көремін?")
        self.click("submit_support_ticket")
        self.assertEqual(self.window.page, "support_thread")
        ticket_id = self.window.selected_id
        self.go("support_thread", self.mod, ticket_id)
        self.get(QTextEdit, "support_reply").setPlainText("Брондауларым бөлімінен QR бетін ашыңыз.")
        self.click("send_support_reply")
        self.go("support_thread", self.buyer, ticket_id)
        self.assertEqual(len(self.db.ticket_messages(self.buyer["id"], ticket_id)), 2)
        self.click("change_support_status")
        self.assertEqual(self.db.tickets(self.buyer["id"])[0]["status"], "closed")
        self.assertIsNone(self.window.centralWidget().findChild(QTextEdit, "support_reply"))
        self.click("change_support_status")
        self.assertEqual(self.db.tickets(self.buyer["id"])[0]["status"], "open")
        self.assertEqual(self.errors, [])

    def test_small_screen_accessibility_and_blocked_session(self):
        self.window.resize(990, 650)
        self.window.large = True
        self.window.contrast = True
        self.go("profile", self.seller)
        self.assertEqual(self.window.size().width(), 990)
        bottom = self.get(QLabel, "sidebar_account_role")
        self.assertTrue(bottom.isVisible())
        self.assertLessEqual(bottom.mapTo(self.window, bottom.rect().bottomRight()).y(), self.window.height())
        self.get(QScrollArea, "navigation_scroll")
        self.go("faq")
        self.get(QLineEdit, "faq_search").setText("QR")
        self.app.processEvents()
        self.assertEqual(self.window.page, "faq")
        self.go("edit_profile", self.buyer)
        self.db.set_blocked(self.admin["id"], self.buyer["id"], True)
        self.click("save_profile")
        self.assertIsNone(self.window.user)
        self.assertTrue(self.errors)


if __name__ == "__main__":
    unittest.main()
