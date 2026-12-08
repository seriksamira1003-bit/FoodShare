"""Verified restaurant reviews and staff review moderation."""
from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QTextEdit
from database import FoodShareError


class ReviewsMixin:
    def build_reviews(self, content):
        restaurant=self.db.user(self.selected_id) if self.selected_id else None
        if not restaurant or restaurant.get("is_deleted") or restaurant.get("is_blocked"):
            content.addWidget(self.label(self.t("not_available")));return
        headline=self.card(content,23)
        headline.addWidget(self.label(restaurant["restaurant_name"],25,True))
        rating=self.db.review_summary(restaurant["id"])
        headline.addWidget(self.label(f"★ {rating['average']:.1f} / 5 · {rating['count']} {self.t('review_count')}" if rating["count"] else self.t("no_reviews"),17))
        for review in self.db.reviews_for_restaurant(restaurant["id"]):
            self.review_card(content,review)
        headline.addWidget(self.button(self.t("back"),lambda:self.go("catalog")))

    def review_card(self,content,review,moderation=False):
        box=self.card(content,20)
        top=self.row(box)
        top.addWidget(self.label("★"*review["rating"]+"☆"*(5-review["rating"]),20,True))
        top.addStretch()
        top.addWidget(self.label(review["created_at"].replace("T"," ")[:16],12,muted=True))
        author=self.t("deleted_user") if review["display_name"]=="Deleted account" else review["display_name"]
        box.addWidget(self.label(author,15,True))
        body=self.t("deleted_content") if review["body"]=="Deleted account content" else review["body"]
        box.addWidget(self.label(body,15))
        if moderation:
            box.addWidget(self.label(self.display_value(review["restaurant_name"]),14,muted=True))
            box.addWidget(self.pill(self.t("hidden") if review["is_hidden"] else self.t("visible")))
            def toggle():
                if not self.require_session():return
                try:self.db.moderate_review(self.user["id"],review["id"],not bool(review["is_hidden"]))
                except FoodShareError as error:self.handle_error(error);return
                self.render()
            box.addWidget(self.button(self.t("restore_review") if review["is_hidden"] else self.t("hide_review"),toggle,name=f"moderate_review_{review['id']}"))

    def build_write_review(self,content):
        try:data=self.db.reservation_ticket(self.user["id"],self.selected_id)
        except FoodShareError as error:content.addWidget(self.label(self.error_text(error)));return
        if data["status"]!="completed":
            content.addWidget(self.label(self.t("review_rules")));return
        box=self.card(content,24)
        box.addWidget(self.label(data["restaurant_name"],23,True))
        box.addWidget(self.label(data["title"],16,muted=True))
        box.addWidget(self.label(self.t("review_rules"),14))
        box.addWidget(self.label(self.t("rating"),14,True))
        rating=QComboBox();rating.setObjectName("review_rating");rating.setAccessibleName(self.t("rating"))
        for value in range(1,6):rating.addItem("★"*value+"☆"*(5-value),value)
        rating.setCurrentIndex(4);box.addWidget(rating)
        box.addWidget(self.label(self.t("review_text"),14,True))
        body=QTextEdit();body.setAcceptRichText(False);body.setObjectName("review_body")
        body.setAccessibleName(self.t("review_text"));body.setMinimumHeight(130);box.addWidget(body)
        def submit():
            if not self.require_session():return
            try:self.db.create_review(self.user["id"],data["id"],rating.currentData(),body.toPlainText())
            except FoodShareError as error:self.handle_error(error);return
            self.info(self.t("review_saved"));self.go("reviews",data["owner_id"])
        controls=self.row(box)
        controls.addWidget(self.button(self.t("save"),submit,True,name="submit_review"))
        controls.addWidget(self.button(self.t("back"),lambda:self.go("reservations")));controls.addStretch()

    def build_review_moderation(self,content):
        content.addWidget(self.label(self.t("review_moderation_hint"),15,muted=True))
        try:reviews=self.db.moderation_reviews(self.user["id"])
        except FoodShareError as error:content.addWidget(self.label(self.error_text(error)));return
        if not reviews:content.addWidget(self.label(self.t("no_reviews"),16))
        for review in reviews:self.review_card(content,review,moderation=True)
