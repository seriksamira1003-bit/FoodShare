"""FoodShare catalog UI module."""
from __future__ import annotations

from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget, QGridLayout, QLineEdit, QComboBox, QInputDialog, QDialog
from database import FoodShareError
from ui.widgets import FoodPhoto, photo_path, PROJECT_ROOT

class CatalogMixin:
    def offer_card(self, layout, data: dict):
        available=data["quantity"]-data["reserved"]-data["completed"]
        card=self.card(layout,15)
        card.setSpacing(9)
        card.addWidget(FoodPhoto(photo_path(data),data["title"],165))
        badges=self.row(card)
        badges.addWidget(self.pill(self.t(data["category"])))
        if data.get("is_sample"):
            badges.addWidget(self.pill(self.t("example_badge"),dark=True))
        if data["original_price"] and data["price"]<data["original_price"]:
            percent=round(100*(data["original_price"]-data["price"])/data["original_price"])
            badges.addWidget(self.pill(f"−{percent}%"))
        badges.addStretch()
        card.addWidget(self.label(data["title"],20,True))
        card.addWidget(self.label("•  "+data["restaurant_name"],13,muted=True))
        summary=self.db.review_summary(data["owner_id"])
        if summary["count"]:
            card.addWidget(self.label(f"★ {summary['average']:.1f} / 5 · {summary['count']} {self.t('review_count')}",13,True))
        price_line=self.row(card)
        price_line.addWidget(self.label(self.t("free") if data["price"]==0 else f"{data['price']:,} ₸",22,True))
        if data["original_price"]>data["price"]:
            old=self.label(f"{data['original_price']:,} ₸",14,muted=True)
            font=old.font();font.setStrikeOut(True);old.setFont(font)
            price_line.addWidget(old)
        price_line.addStretch()
        card.addWidget(self.label(f"{self.t('pickup')}: {data['pickup_start'][11:16]}–{data['pickup_end'][11:16]}   ·   {self.t('available')}: {max(0,available)}",13,muted=True))
        if data.get("expires_at"):
            card.addWidget(self.label(self.t("expires_at")+": "+data["expires_at"].replace("T"," ")[:16],12,muted=True))
        buttons=self.row(card)
        buttons.addWidget(self.button(self.t("more"),lambda i=data["id"]:self.go("details",i),True))
        if self.role=="customer":
            fav=data["id"] in self.db.favorite_ids(self.user["id"])
            buttons.addWidget(self.button(self.t("unfavorite") if fav else self.t("favorite"),
                lambda i=data["id"]:self.flip_favorite(i)))
        buttons.addStretch(1)


    def build_home(self, content):
        hero_frame=QFrame();hero_frame.setObjectName("heroCard")
        hero_layout=QHBoxLayout(hero_frame);hero_layout.setContentsMargins(27,23,23,23);hero_layout.setSpacing(20)
        left=QVBoxLayout();left.setSpacing(11)
        kicker=self.pill("✳  FOODSHARE",dark=True);left.addWidget(kicker,0,Qt.AlignmentFlag.AlignLeft)
        left.addWidget(self.label(self.t("tagline"),32,True))
        left.addWidget(self.label(self.t("intro"),16,muted=True))
        left.addSpacing(4)
        actions=self.row(left)
        actions.addWidget(self.button(self.t("browse"),lambda:self.go("catalog"),True))
        if self.role=="restaurant":
            actions.addWidget(self.button(self.t("publish"),lambda:self.go("add")))
        elif not self.user:
            actions.addWidget(self.button(self.t("register"),lambda:self.go("register")))
        actions.addStretch(1)
        hero_layout.addLayout(left,5)
        photo=FoodPhoto(PROJECT_ROOT/"assets"/"hero.png",self.t("hero_alt"),226,18)
        hero_layout.addWidget(photo,4)
        content.addWidget(hero_frame)
        if any(offer.get("is_sample") for offer in self.db.search()):
            content.addWidget(self.label("•  "+self.t("example_notice"),13,muted=True))
        content.addWidget(self.label(self.t("today"),22,True))
        offers=self.db.search()[:4]
        if not offers:content.addWidget(self.label(self.t("no_offers"),16,muted=True))
        else:
            grid=QGridLayout();grid.setSpacing(15);content.addLayout(grid)
            for ix,item in enumerate(offers):
                wrapper=QWidget();vl=QVBoxLayout(wrapper);vl.setContentsMargins(0,0,0,0)
                self.offer_card(vl,item);grid.addWidget(wrapper,ix//2,ix%2)


    def build_catalog(self, content):
        controls=self.card(content)
        query=QLineEdit(self.query);query.setPlaceholderText(self.t("search"));query.setAccessibleName(self.t("search"))
        query.setObjectName("catalog_search")
        controls.addWidget(query)
        r=self.row(controls)
        categories=["all","bakery","meal","produce","dessert","other"]
        category=QComboBox();category.addItems([self.t(x) for x in categories])
        category.setCurrentIndex(categories.index(self.filter_category))
        category.setAccessibleName(self.t("category"));r.addWidget(category)
        prices=["all","free","paid"]
        price=QComboBox();price.addItems([self.t(x) for x in prices]);price.setCurrentIndex(prices.index(self.filter_price))
        price.setAccessibleName(self.t("price_filter"));r.addWidget(price)
        listing_grid=QGridLayout();listing_grid.setSpacing(16);content.addLayout(listing_grid)
        def refresh():
            self.query=query.text();self.filter_category=categories[category.currentIndex()];self.filter_price=prices[price.currentIndex()]
            while listing_grid.count():
                item=listing_grid.takeAt(0)
                if item.widget():item.widget().deleteLater()
            rows=self.db.search(self.query,self.filter_category,self.filter_price)
            if not rows:
                listing_grid.addWidget(self.label(self.t("empty_search"),16,muted=True),0,0)
            for ix,offer in enumerate(rows):
                wrapper=QWidget();v=QVBoxLayout(wrapper);v.setContentsMargins(0,0,0,0)
                self.offer_card(v,offer);listing_grid.addWidget(wrapper,ix//2,ix%2)
        query.textChanged.connect(refresh);category.currentIndexChanged.connect(refresh);price.currentIndexChanged.connect(refresh)
        refresh()


    def build_details(self, content):
        data=self.db.listing(self.selected_id) if self.selected_id else None
        owner=self.db.user(data["owner_id"]) if data else None
        if not data or data["status"]=="removed" or not owner or owner.get("is_blocked") or (data["is_hidden"] and self.role not in {"moderator","superadmin"}):
            content.addWidget(self.label(self.t("not_available")))
            content.addWidget(self.button(self.t("back"),lambda:self.go("catalog")));return
        v=self.card(content,25)
        v.addWidget(FoodPhoto(photo_path(data),data["title"],260,18))
        if data.get("is_sample"):
            v.addWidget(self.pill(self.t("example_badge"),dark=True),0,Qt.AlignmentFlag.AlignLeft)
            v.addWidget(self.label(self.t("example_notice"),14,muted=True))
        v.addWidget(self.label(data["title"],31,True))
        for k,value in [("place",data["restaurant_name"]),("price",self.t("free") if data["price"]==0 else str(data["price"])+" ₸"),("address",data["address"]),("pickup_start",data["pickup_start"].replace("T"," ")[:16]),("pickup_end",data["pickup_end"].replace("T"," ")[:16]),("available",str(max(0,data["quantity"]-data["reserved"]-data["completed"]))),("status",self.t(data["status"]))]:
            v.addWidget(self.label(self.t(k)+":  "+value,16))
        if data["description"]:v.addWidget(self.label(data["description"],16,muted=True))
        information=self.card(content,22)
        information.addWidget(self.label(self.t("food_information"),21,True))
        for key in ("ingredients","allergens","storage_conditions","expires_at"):
            value=data.get(key,"") or self.t("not_specified")
            if key=="expires_at" and data.get(key):value=value.replace("T"," ")[:16]
            information.addWidget(self.label(self.t(key)+": "+value,15))
        information.addWidget(self.label(self.t("food_info_hint"),13,muted=True))
        actions=self.row(v)
        remaining=data["quantity"]-data["reserved"]-data["completed"]
        ended=min(data["pickup_end"],data.get("expires_at") or data["pickup_end"])<=datetime.now().isoformat(timespec="seconds")
        if ended:v.addWidget(self.label(self.t("expired_offer"),14,True))
        if data["status"]=="active" and not data["is_hidden"] and remaining>0 and not ended:
            actions.addWidget(self.button(self.t("reserve"),lambda:self.reserve(data["id"]),True))
        if self.role=="customer":
            fav=data["id"] in self.db.favorite_ids(self.user["id"])
            actions.addWidget(self.button(self.t("unfavorite") if fav else self.t("favorite"),lambda:self.flip_favorite(data["id"])))
        actions.addWidget(self.button(self.t("back"),lambda:self.go("catalog")));actions.addStretch(1)
        information.addWidget(self.button(self.t("view_reviews"),lambda:self.go("reviews",data["owner_id"]),name="view_restaurant_reviews"))


    def build_favorites(self, content):
        offers=self.db.favorite_listings(self.user["id"])
        if not offers:content.addWidget(self.label(self.t("empty_favorites"),17,muted=True))
        for offer in offers:self.offer_card(content,offer)


    def flip_favorite(self, listing_id:int):
        if not self.user:self.after_login="details";self.go("login");return
        if self.role!="customer":self.warning(self.t("role_required"));return
        try:self.db.toggle_favorite(self.user["id"],listing_id)
        except FoodShareError as error:self.handle_error(error);return
        self.render()


    def reserve(self, listing_id:int):
        if not self.user:self.after_login="details";self.go("login");return
        if self.role!="customer":self.warning(self.t("role_required"));return
        offer=self.db.listing(listing_id)
        if not offer:return
        available=offer["quantity"]-offer["reserved"]-offer["completed"]
        if available<1:self.warning(self.t("no_reservation_stock"));return
        dialog=QInputDialog(self)
        dialog.setObjectName("reserve_quantity_dialog")
        dialog.setLocale(self.locale_value);dialog.setWindowTitle(self.t("reserve"))
        dialog.setInputMode(QInputDialog.InputMode.IntInput)
        dialog.setLabelText(self.t("choose_qty"));dialog.setIntRange(1,available);dialog.setIntValue(1)
        dialog.setOkButtonText(self.t("reserve"));dialog.setCancelButtonText(self.t("cancel"))
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        count=dialog.intValue()
        if not self.require_session():return
        try:reservation_id=self.db.reserve(self.user["id"],listing_id,count)
        except FoodShareError as error:self.handle_error(error);return
        self.info(self.t("success_reserve"));self.go("ticket",reservation_id)


