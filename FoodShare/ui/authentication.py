"""FoodShare authentication UI module."""
from __future__ import annotations

from PySide6.QtWidgets import QComboBox
from database import FoodShareError

class AuthenticationMixin:
    def build_login(self, content):
        box=self.card(content,26)
        email=self.field(box,"email","user@example.com")
        password=self.field(box,"password",self.t("password_hint"),password=True)
        def submit():
            account=self.db.authenticate(email.text(),password.text())
            if not account:self.warning(self.t("auth_error"));return
            self._session_epoch+=1
            self.chat_history.clear()
            self.user=account
            target=self.after_login or "home";self.after_login=None
            self.go(target)
        password.returnPressed.connect(submit)
        bar=self.row(box);bar.addWidget(self.button(self.t("login"),submit,True,name="submit_login"));bar.addWidget(self.button(self.t("register"),lambda:self.go("register")));bar.addStretch(1)


    def build_register(self, content):
        box=self.card(content,26)
        name=self.field(box,"name");email=self.field(box,"email","user@example.com")
        password=self.new_password_field(box)
        box.addWidget(self.label(self.t("role"),14,True))
        role=QComboBox();role.addItems([self.t("customer"),self.t("restaurant")]);box.addWidget(role)
        restaurant=self.field(box,"restaurant_name")
        restaurant.setEnabled(False)
        role.currentIndexChanged.connect(lambda i:restaurant.setEnabled(i==1))
        def submit():
            try:
                account=self.db.register(name.text(),email.text(),password.text(),"restaurant" if role.currentIndex() else "customer",restaurant.text())
            except FoodShareError as error:self.handle_error(error);return
            self._session_epoch+=1;self.chat_history.clear()
            self.user=account;self.after_login=None
            self.go("home")
        bar=self.row(box);bar.addWidget(self.button(self.t("register"),submit,True));bar.addWidget(self.button(self.t("login"),lambda:self.go("login")));bar.addStretch(1)


