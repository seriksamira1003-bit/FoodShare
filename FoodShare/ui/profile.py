"""FoodShare profile UI module."""
from __future__ import annotations

from PySide6.QtWidgets import QCheckBox
from database import FoodShareError

class ProfileMixin:
    def build_profile(self, content):
        box=self.card(content,25)
        box.addWidget(self.label(self.t("my_account"),22,True))
        box.addWidget(self.label(self.user["display_name"]+"  •  "+self.user["email"],16))
        box.addWidget(self.label(self.t(self.user["role"]),15,muted=True))
        if self.role=="restaurant":box.addWidget(self.label(self.user["restaurant_name"],16,True))
        if self.user.get("phone"):
            box.addWidget(self.label(self.t("phone")+": "+self.user["phone"],15))
        controls=self.row(box)
        controls.addWidget(self.button(self.t("edit_profile"),lambda:self.go("edit_profile"),True,name="edit_profile_button"))
        controls.addWidget(self.button(self.t("change_password"),lambda:self.go("change_password"),name="change_password_button"))
        controls.addStretch()
        box.addWidget(self.button(self.t("logout"),self.logout))
        settings=self.card(content,25);settings.addWidget(self.label(self.t("language"),18,True))
        r=self.row(settings)
        for code,title in [("kk","Қазақша"),("ru","Русский"),("en","English")]:
            r.addWidget(self.button(title,lambda c=code:self.set_language(c),code==self.lang))
        settings.addWidget(self.label(self.t("access"),18,True))
        r2=self.row(settings);r2.addWidget(self.button(self.t("large"),self.toggle_large));r2.addWidget(self.button(self.t("contrast"),self.toggle_contrast));r2.addStretch()
        settings.addWidget(self.label(self.t("local_notice"),14,muted=True))
        danger=self.card(content,25)
        danger.addWidget(self.label(self.t("delete_account"),18,True))
        danger.addWidget(self.label(self.t("delete_account_hint"),14,muted=True))
        danger.addWidget(self.button(self.t("delete_account"),lambda:self.go("delete_account"),name="delete_account_button"))

    def build_edit_profile(self, content):
        box=self.card(content,25)
        box.addWidget(self.label(self.t("profile_email_hint"),14,muted=True))
        name=self.field(box,"name",value=self.user["display_name"])
        email=self.field(box,"email",value=self.user["email"])
        phone=self.field(box,"phone","+7 700 000 00 00",value=self.user.get("phone", ""))
        phone.setMaxLength(24)
        box.addWidget(self.label(self.t("phone_hint"),13,muted=True))
        restaurant=None
        if self.user.get("base_role",self.role)=="restaurant":
            restaurant=self.field(box,"restaurant_name",value=self.user["restaurant_name"])
        current=self.field(box,"current_password",password=True)
        def submit():
            if not self.require_session():return
            try:
                self.user=self.db.update_profile(self.user["id"],name.text(),email.text(),phone.text(),
                    restaurant.text() if restaurant else self.user.get("restaurant_name",""),current.text())
            except FoodShareError as error:self.handle_error(error);return
            current.clear();self.info(self.t("profile_saved"));self.go("profile")
        actions=self.row(box)
        actions.addWidget(self.button(self.t("save"),submit,True,name="save_profile"))
        actions.addWidget(self.button(self.t("back"),lambda:self.go("profile")))
        actions.addStretch()

    def build_change_password(self, content):
        box=self.card(content,25)
        current=self.field(box,"current_password",password=True)
        new=self.new_password_field(box,"new_password")
        repeat=self.field(box,"confirm_password",password=True)
        def submit():
            if not self.require_session():return
            if new.text()!=repeat.text():self.warning(self.t("passwords_mismatch"));return
            try:self.db.change_password(self.user["id"],current.text(),new.text())
            except FoodShareError as error:self.handle_error(error);return
            current.clear();new.clear();repeat.clear()
            self.info(self.t("password_changed"));self.go("profile")
        controls=self.row(box)
        controls.addWidget(self.button(self.t("save"),submit,True,name="save_password"))
        controls.addWidget(self.button(self.t("back"),lambda:self.go("profile")))
        controls.addStretch()

    def build_delete_account(self, content):
        box=self.card(content,25)
        box.addWidget(self.label(self.t("delete_account_hint"),16))
        if self.role=="superadmin":
            box.addWidget(self.label(self.t("delete_account_protected"),15,muted=True))
        current=self.field(box,"current_password",password=True)
        acknowledgement=QCheckBox();acknowledgement.setObjectName("delete_acknowledgement")
        acknowledgement.setAccessibleName(self.t("delete_account_ack"))
        bar=self.row(box);bar.addWidget(acknowledgement)
        bar.addWidget(self.label(self.t("delete_account_ack"),14),1)
        def submit():
            if not self.require_session() or not acknowledgement.isChecked():return
            if not self.confirm(self.t("delete_account_confirm")):return
            try:self.db.delete_account(self.user["id"],current.text())
            except FoodShareError as error:self.handle_error(error);return
            current.clear();self.info(self.t("delete_account_done"));self.logout()
        actions=self.row(box)
        remove=self.button(self.t("delete_account"),submit,name="confirm_delete_account")
        remove.setProperty("destructive",True)
        remove.setEnabled(False)
        acknowledgement.toggled.connect(lambda checked:remove.setEnabled(checked and bool(current.text())))
        current.textChanged.connect(lambda value:remove.setEnabled(acknowledgement.isChecked() and bool(value)))
        actions.addWidget(remove);actions.addWidget(self.button(self.t("back"),lambda:self.go("profile")));actions.addStretch()


