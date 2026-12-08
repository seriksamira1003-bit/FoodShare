"""FoodShare about UI module."""
from __future__ import annotations


class AboutMixin:
    def build_about(self, content):
        box=self.card(content,28)
        box.addWidget(self.label(self.t("tagline"),29,True))
        box.addWidget(self.label(self.t("about_text"),17))
        box.addWidget(self.label(self.t("how"),22,True))
        box.addWidget(self.label(self.t("steps"),16))
        box.addWidget(self.label(self.t("local_notice"),15,muted=True))
        box.addWidget(self.label(self.t("data_privacy"),14,muted=True))


