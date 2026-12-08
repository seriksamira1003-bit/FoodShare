"""FoodShare listings UI module."""
from __future__ import annotations

from database import FoodShareError

class ListingManagementMixin:
    def build_mine(self, content):
        offers=self.db.my_listings(self.user["id"])
        content.addWidget(self.button("+  "+self.t("publish"),lambda:self.go("add"),True))
        if not offers:content.addWidget(self.label(self.t("empty_mine"),16,muted=True))
        for offer in offers:
            box=self.card(content)
            bar=self.row(box);bar.addWidget(self.label(offer["title"],21,True));bar.addStretch()
            bar.addWidget(self.label(self.t(offer["status"]),14,muted=True))
            box.addWidget(self.label(f"{self.t('available')}: {offer['quantity']-offer['reserved']-offer['completed']}  •  {self.t('price')}: {offer['price']} ₸",14,muted=True))
            actions=self.row(box)
            actions.addWidget(self.button(self.t("more"),lambda i=offer["id"]:self.go("details",i)))
            if offer["status"]=="active":
                actions.addWidget(self.button(self.t("edit_btn"),lambda i=offer["id"]:self.go("edit",i),True))
                actions.addWidget(self.button(self.t("close"),lambda i=offer["id"]:self.change_listing_status(i,"close")))
            actions.addWidget(self.button(self.t("delete"),lambda i=offer["id"]:self.change_listing_status(i,"delete")))
            actions.addStretch()


    def change_listing_status(self,listing_id:int,action:str):
        if not self.confirm(self.t("confirm_delete" if action=="delete" else "confirm_close")):return
        try:
            if action=="delete":self.db.remove_listing(self.user["id"],listing_id)
            else:self.db.close_listing(self.user["id"],listing_id)
        except FoodShareError as error:self.handle_error(error);return
        self.info(self.t("success_delete" if action=="delete" else "success_close"));self.render()


