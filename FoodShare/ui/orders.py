"""FoodShare orders UI module."""
from __future__ import annotations

from database import FoodShareError

class OrdersMixin:
    def build_reservations(self, content):
        rows=self.db.customer_reservations(self.user["id"])
        if not rows:content.addWidget(self.label(self.t("empty_reservations"),17,muted=True))
        for data in rows:
            box=self.card(content);box.addWidget(self.label(self.display_value(data["title"]),20,True))
            box.addWidget(self.label(f"{self.display_value(data['restaurant_name'])}  •  {self.t('qty')}: {data['quantity']}  •  {self.t('status')}: {self.t(data['status'])}",15,muted=True))
            box.addWidget(self.label(f"{self.t('address')}: {data['address']}\n{self.t('pickup')}: {data['pickup_start'].replace('T',' ')[:16]}",14))
            if data["status"]=="reserved":
                actions=self.row(box)
                actions.addWidget(self.button(self.t("show_ticket"),lambda i=data["id"]:self.go("ticket",i),True,name=f"show_ticket_{data['id']}"))
                actions.addWidget(self.button(self.t("cancel"),lambda i=data["id"]:self.update_reservation(i,"cancelled")))
                actions.addStretch()
            elif data["status"]=="completed":
                actions=self.row(box)
                if not data.get("review_id"):
                    actions.addWidget(self.button(self.t("write_review"),lambda i=data["id"]:self.go("write_review",i),True,name=f"review_order_{data['id']}"))
                else:
                    actions.addWidget(self.label(self.t("review_already_written"),14,muted=True))
                actions.addWidget(self.button(self.t("view_reviews"),lambda i=data["owner_id"]:self.go("reviews",i)))
                actions.addStretch()


    def build_incoming(self, content):
        rows=self.db.seller_reservations(self.user["id"])
        if not rows:content.addWidget(self.label(self.t("empty_incoming"),17,muted=True))
        for data in rows:
            box=self.card(content);box.addWidget(self.label(self.display_value(data["title"]),20,True))
            customer=self.display_value(data["display_name"])
            if data["display_name"]!="Deleted account":customer+="  •  "+data["email"]
            box.addWidget(self.label(f"{self.t('customer_name')}: {customer}",15,muted=True))
            box.addWidget(self.label(f"{self.t('qty')}: {data['quantity']}  •  {self.t('status')}: {self.t(data['status'])}",15))
            if data.get("pickup_start"):
                box.addWidget(self.label(self.t("pickup")+": "+data["pickup_start"].replace("T"," ")[:16]+" – "+data["pickup_end"].replace("T"," ")[:16],14,muted=True))
            if data["status"]=="reserved":
                bar=self.row(box)
                bar.addWidget(self.button(self.t("verify_code"),lambda:self.go("pickup"),True))
                bar.addWidget(self.button(self.t("cancel"),lambda i=data["id"]:self.update_reservation(i,"cancelled")))
                bar.addStretch()


    def update_reservation(self,reservation_id:int,status:str):
        if not self.require_session():return
        if status=="cancelled" and not self.confirm(self.t("confirm_cancel")):return
        try:self.db.set_reservation_status(self.user["id"],reservation_id,status)
        except FoodShareError as error:self.handle_error(error);return
        self.info(self.t("success_complete" if status=="completed" else "success_cancel"));self.render()


