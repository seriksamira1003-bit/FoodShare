"""FoodShare administration UI module."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout
from database import FoodShareError
from ui.widgets import FoodPhoto, photo_path

class AdministrationMixin:
    def build_admin_setup(self,content):
        if self.db.has_superadmin():
            content.addWidget(self.label(self.t("admin_already_exists")));return
        box=self.card(content,26)
        box.addWidget(self.label(self.t("admin_setup_explanation"),16))
        name=self.field(box,"name")
        email=self.field(box,"email","admin@example.com")
        password=self.new_password_field(box)
        def submit():
            try:self.user=self.db.bootstrap_superadmin(name.text(),email.text(),password.text())
            except FoodShareError as error:self.handle_error(error);return
            self.info(self.t("admin_created"));self.go("manage_users")
        box.addWidget(self.button(self.t("create_superadmin"),submit,True),0,Qt.AlignmentFlag.AlignLeft)


    def build_manage_users(self,content):
        content.addWidget(self.label(self.t("manage_users_hint"),15,muted=True))
        try:users=self.db.list_users(self.user["id"])
        except FoodShareError as error:self.handle_error(error);return
        for person in users:
            box=self.card(content,17)
            row=self.row(box)
            row.addWidget(self.label(person["display_name"],19,True))
            row.addWidget(self.pill(self.t(person["role"]),dark=person["role"]=="superadmin"))
            row.addStretch()
            box.addWidget(self.label(person["email"],14,muted=True))
            box.addWidget(self.label(self.t("blocked") if person["is_blocked"] else self.t("account_active"),13,muted=True))
            if person["role"]!="superadmin":
                actions=self.row(box)
                is_mod=person["role"]=="moderator"
                actions.addWidget(self.button(self.t("remove_moderator") if is_mod else self.t("appoint_moderator"),
                    lambda uid=person["id"],enable=not is_mod:self.change_moderator(uid,enable),small=True))
                actions.addWidget(self.button(self.t("unblock_user") if person["is_blocked"] else self.t("block_user"),
                    lambda uid=person["id"],blocked=not bool(person["is_blocked"]):self.change_block(uid,blocked),small=True))
                actions.addStretch()


    def build_moderation(self,content):
        content.addWidget(self.label(self.t("moderation_hint"),15,muted=True))
        try:offers=self.db.moderation_queue(self.user["id"])
        except FoodShareError as error:self.handle_error(error);return
        if not offers:content.addWidget(self.label(self.t("no_offers")))
        for offer in offers:
            box=self.card(content,15)
            top=self.row(box)
            photo=FoodPhoto(photo_path(offer),offer["title"],112)
            top.addWidget(photo,1)
            info=QVBoxLayout()
            info.addWidget(self.label(offer["title"],20,True))
            info.addWidget(self.label(offer["restaurant_name"],14,muted=True))
            info.addWidget(self.pill(self.t("hidden") if offer["is_hidden"] else self.t("visible")),0,Qt.AlignmentFlag.AlignLeft)
            top.addLayout(info,2)
            actions=self.row(box)
            actions.addWidget(self.button(self.t("more"),lambda i=offer["id"]:self.go("details",i)))
            actions.addWidget(self.button(self.t("restore_listing") if offer["is_hidden"] else self.t("hide_listing"),
                lambda i=offer["id"],hidden=not bool(offer["is_hidden"]):self.change_visibility(i,hidden),True))
            if self.role=="superadmin":
                actions.addWidget(self.button(self.t("delete"),lambda i=offer["id"]:self.admin_delete(i)))
            actions.addStretch()


    def change_moderator(self,user_id:int,enabled:bool):
        try:self.db.set_moderator(self.user["id"],user_id,enabled)
        except FoodShareError as error:self.handle_error(error);return
        self.render()


    def change_block(self,user_id:int,blocked:bool):
        if blocked and not self.confirm(self.t("confirm_block")):return
        try:self.db.set_blocked(self.user["id"],user_id,blocked)
        except FoodShareError as error:self.handle_error(error);return
        self.render()


    def change_visibility(self,listing_id:int,hidden:bool):
        if hidden and not self.confirm(self.t("confirm_hide")):return
        try:self.db.moderate_listing(self.user["id"],listing_id,hidden)
        except FoodShareError as error:self.handle_error(error);return
        self.render()


    def admin_delete(self,listing_id:int):
        if not self.confirm(self.t("confirm_delete")):return
        try:self.db.admin_remove_listing(self.user["id"],listing_id)
        except FoodShareError as error:self.handle_error(error);return
        self.render()


