"""Window shell, routing and accessibility preferences."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSettings, Qt, QLocale
from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QFrame, QVBoxLayout, QLabel, QScrollArea, QGraphicsOpacityEffect
from database import Database
from localization import LANGS, tr
from ui.theme import stylesheet
from ui.widgets import ToolkitMixin
from ui.catalog import CatalogMixin
from ui.authentication import AuthenticationMixin
from ui.listing_editor import ListingEditorMixin
from ui.listings import ListingManagementMixin
from ui.orders import OrdersMixin
from ui.profile import ProfileMixin
from ui.analytics import AnalyticsMixin
from ui.administration import AdministrationMixin
from ui.assistant import AssistantMixin
from ui.about import AboutMixin
from ui.assistant import ChatWorker
from ui.qr_pickup import QRPickupMixin
from ui.reviews import ReviewsMixin
from ui.help_center import HelpCenterMixin
from ui.support import SupportMixin

class FoodShareWindow(ToolkitMixin, CatalogMixin, AuthenticationMixin, ListingEditorMixin, ListingManagementMixin, OrdersMixin, ProfileMixin, AnalyticsMixin, AdministrationMixin, AssistantMixin, AboutMixin, QRPickupMixin, ReviewsMixin, HelpCenterMixin, SupportMixin, QMainWindow):
    PAGES = (
        "home", "catalog", "details", "login", "register", "add", "edit",
        "mine", "favorites", "reservations", "incoming", "profile", "stats", "about",
        "chat", "moderation", "manage_users", "admin_setup",
        "edit_profile", "change_password", "delete_account", "ticket", "pickup",
        "reviews", "write_review", "faq", "support", "support_thread", "review_moderation",
    )
    PRIMARY = "#245C47"
    stylesheet = stylesheet

    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.settings = QSettings("FoodShare", "FoodShare")
        saved_lang = self.settings.value("language", "kk")
        self.lang = saved_lang if saved_lang in LANGS else "kk"
        self.large = self.settings.value("large_text", False, type=bool)
        self.contrast = self.settings.value("high_contrast", False, type=bool)
        self.user: dict | None = None
        self.page = "home"
        self.selected_id: int | None = None
        self.after_login: str | None = None
        self.query = ""
        self.filter_category = "all"
        self.filter_price = "all"
        self._animation: QPropertyAnimation | None = None
        self.chat_history:list[dict]=[]
        self.chat_busy=False
        self.chat_worker:ChatWorker|None=None
        self.chat_key_session=""
        self._session_epoch = 0
        self.analytics_days = 30
        self.analytics_samples = False
        self.faq_query = ""
        self._set_locale()
        self.setWindowTitle("FoodShare")
        self.resize(1280, 800)
        self.setMinimumSize(990, 650)
        self.render()


    def t(self, key: str) -> str:
        return tr(key, self.lang)


    @property
    def role(self) -> str:
        return self.user["role"] if self.user else "guest"


    def go(self, page: str, selected_id: int | None = None):
        if page not in self.PAGES:
            return
        if self.user:
            fresh = self.db.user(self.user["id"])
            if not fresh or fresh.get("is_deleted") or fresh.get("is_blocked"):
                self.user = None
                self.chat_history.clear()
                self._session_epoch += 1
            else:
                self.user = fresh
        seller = {"add", "edit", "mine", "incoming", "pickup"}
        customer = {"favorites", "reservations", "write_review", "ticket"}
        protected = seller | customer | {"profile", "edit_profile", "change_password", "delete_account", "chat", "moderation", "manage_users", "stats", "support", "support_thread", "review_moderation"}
        if page=="admin_setup" and self.db.has_superadmin():
            self.warning(self.t("admin_already_exists"));return
        if page in protected and not self.user:
            self.after_login = page
            page = "login"
        elif page in seller and self.role != "restaurant":
            self.warning(self.t("role_required")); return
        elif page in customer and self.role != "customer":
            self.warning(self.t("role_required")); return
        elif page in {"moderation", "review_moderation"} and self.role not in {"moderator","superadmin"}:
            self.warning(self.t("role_required"));return
        elif page=="manage_users" and self.role!="superadmin":
            self.warning(self.t("role_required"));return
        elif page=="stats" and self.role not in {"customer", "restaurant", "superadmin"}:
            self.warning(self.t("role_required"));return
        if selected_id is not None:
            self.selected_id = selected_id
        self.page = page
        self.render()


    def set_language(self, lang: str):
        if lang not in LANGS:
            return
        self.lang=lang
        self._set_locale()
        self.settings.setValue("language", lang)
        self.render()

    def _set_locale(self):
        self.locale_value = QLocale({"kk": "kk_KZ", "ru": "ru_RU", "en": "en_GB"}[self.lang])
        QLocale.setDefault(self.locale_value)
        self.setLocale(self.locale_value)

    def require_session(self):
        if self.user:
            fresh = self.db.user(self.user["id"])
            if fresh and not fresh.get("is_deleted") and not fresh.get("is_blocked"):
                self.user = fresh
                return True
        self.warning(self.t("session_expired"))
        self.logout()
        return False


    def toggle_large(self):
        self.large=not self.large
        self.settings.setValue("large_text", self.large)
        self.render()


    def toggle_contrast(self):
        self.contrast=not self.contrast
        self.settings.setValue("high_contrast", self.contrast)
        self.render()


    def render(self):
        # Refresh local sessions before every view, including theme/language changes.
        if self.user:
            fresh=self.db.user(self.user["id"])
            if not fresh or fresh.get("is_deleted") or fresh.get("is_blocked"):
                self.user=None;self.chat_history.clear();self._session_epoch+=1
                self.page="login"
            else:
                self.user=fresh
                allowed={"add":{"restaurant"},"edit":{"restaurant"},"mine":{"restaurant"},"incoming":{"restaurant"},"pickup":{"restaurant"},"favorites":{"customer"},"reservations":{"customer"},"ticket":{"customer"},"write_review":{"customer"},"stats":{"customer","restaurant","superadmin"},"moderation":{"moderator","superadmin"},"review_moderation":{"moderator","superadmin"},"manage_users":{"superadmin"}}
                if self.page in allowed and self.role not in allowed[self.page]:self.page="home"
        central=QWidget();central.setStyleSheet(self.stylesheet())
        layout=QHBoxLayout(central);layout.setSpacing(0);layout.setContentsMargins(0,0,0,0)
        aside=QFrame();aside.setObjectName("sidebar");aside.setFixedWidth(250)
        sidebar=QVBoxLayout(aside);sidebar.setContentsMargins(18,24,18,20);sidebar.setSpacing(7)
        brand=QLabel("✳  foodshare");brand.setStyleSheet("color:white;font-size:25px;font-weight:700;background:transparent;")
        sidebar.addWidget(brand);sidebar.addSpacing(12)
        nav=["home","catalog"]
        if self.role=="restaurant":nav+=["add","mine","incoming","pickup","stats"]
        elif self.role=="customer":nav+=["favorites","reservations","stats"]
        elif self.role=="moderator":nav+=["moderation","review_moderation"]
        elif self.role=="superadmin":nav+=["moderation","review_moderation","manage_users","stats"]
        nav += ["faq","support","chat"]
        if not self.user:nav += ["login","register"]
        if not self.db.has_superadmin():nav+=["admin_setup"]
        nav += ["about"]
        navigation = QScrollArea();navigation.setObjectName("navigation_scroll")
        navigation.setWidgetResizable(True)
        navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        navigation.setStyleSheet("QScrollArea,QWidget#navigation_body {background:#245C47;border:0;}")
        nav_body=QWidget();nav_body.setObjectName("navigation_body")
        nav_layout=QVBoxLayout(nav_body);nav_layout.setContentsMargins(0,0,3,0);nav_layout.setSpacing(5)
        for page in nav:
            title=self.t("pickup_verification" if page=="pickup" else page)
            b=self.button("",lambda p=page:self.go(p))
            b.setAccessibleName(title)
            b.setObjectName("nav_"+page)
            b.setProperty("navigation",True)
            b.setProperty("selected",self.page==page)
            b.setToolTip(title)
            nav_text=QLabel(title);nav_text.setWordWrap(True);nav_text.setTextFormat(Qt.TextFormat.PlainText)
            nav_text.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            nav_text.setStyleSheet(f"background:transparent;color:{'#245C47' if self.page==page else '#FFFFFF'};font-weight:600;font-size:{14 if self.large else 12}px;")
            nav_button_layout=QVBoxLayout(b);nav_button_layout.setContentsMargins(10,8,9,8);nav_button_layout.addWidget(nav_text)
            b.setMinimumHeight(40);nav_layout.addWidget(b)
        nav_layout.addStretch()
        navigation.setWidget(nav_body);sidebar.addWidget(navigation,1)
        profile=QFrame()
        profile.setStyleSheet("background:#1A4A38;border:1px solid #578371;border-radius:11px;")
        profile_layout=QVBoxLayout(profile);profile_layout.setContentsMargins(12,9,12,9)
        profile_layout.setSpacing(3)
        name=QLabel(self.user["display_name"] if self.user else self.t("guest"))
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setObjectName("sidebar_account_name")
        name.setWordWrap(True)
        name.setStyleSheet("color:#FFFFFF;font-size:14px;font-weight:700;background:transparent;border:0;")
        profile_layout.addWidget(name)
        role=QLabel(self.t(self.role))
        role.setObjectName("sidebar_account_role")
        role.setWordWrap(True)
        role.setStyleSheet("color:#D8EFDA;font-size:12px;background:transparent;border:0;")
        profile_layout.addWidget(role)
        sidebar.addWidget(profile)
        sidebar.addWidget(self.button(self.t("my_account") if self.user else self.t("login"),
            lambda:self.go("profile" if self.user else "login"),small=True))
        bottom=QLabel("FoodShare  •  SQLite")
        bottom.setStyleSheet("color:#D8EFDA;font-size:12px;background:transparent;")
        sidebar.addWidget(bottom)
        layout.addWidget(aside)

        area=QWidget();outer=QVBoxLayout(area);outer.setContentsMargins(28,18,28,22);outer.setSpacing(16)
        header=QHBoxLayout()
        heading=self.label(self.t("pickup_verification" if self.page=="pickup" else self.page),24,True)
        heading.setObjectName("page_heading")
        heading.setWordWrap(True)
        header.addWidget(heading,1)
        header.addStretch()
        for code,title in [("kk","ҚАЗ"),("ru","РУС"),("en","ENG")]:
            language=self.button(title,lambda v=code:self.set_language(v),primary=self.lang==code,small=True)
            language.setObjectName("language_"+code);header.addWidget(language)
        larger=self.button("A+",self.toggle_large,small=True);larger.setAccessibleName(self.t("large"));larger.setToolTip(self.t("large"));header.addWidget(larger)
        contrast=self.button("◐",self.toggle_contrast,small=True);contrast.setAccessibleName(self.t("contrast"));contrast.setToolTip(self.t("contrast"));header.addWidget(contrast)
        outer.addLayout(header)
        scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setObjectName("content_scroll")
        body=QWidget();content=QVBoxLayout(body);content.setSpacing(18);content.setContentsMargins(0,0,6,15)
        getattr(self,"build_"+self.page)(content)
        content.addStretch(1)
        scroll.setWidget(body);outer.addWidget(scroll)
        layout.addWidget(area,1)
        if self._animation:
            self._animation.stop()
            self._animation.deleteLater()
        self.setCentralWidget(central)
        opacity=QGraphicsOpacityEffect(body);body.setGraphicsEffect(opacity)
        self._animation=QPropertyAnimation(opacity,b"opacity",self)
        self._animation.setDuration(170)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.start()


    def logout(self):
        self._session_epoch += 1
        self.chat_history.clear()
        self.user=None;self.after_login=None;self.selected_id=None;self.go("home")

    def closeEvent(self, event):
        # A QThread must remain alive until its HTTP call returns.
        if self.chat_worker and self.chat_worker.isRunning():
            self.warning(self.t("thinking"))
            event.ignore()
            return
        event.accept()


