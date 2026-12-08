"""Searchable offline help, independent of any API subscription."""
from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget
from localization import get_faq


class HelpCenterMixin:
    def build_faq(self,content):
        intro=self.card(content,22)
        intro.addWidget(self.label(self.t("faq_hint"),16,muted=True))
        search=QLineEdit(self.faq_query);search.setObjectName("faq_search")
        search.setPlaceholderText(self.t("faq_search"));search.setAccessibleName(self.t("faq_search"))
        intro.addWidget(search)
        answers=QWidget();layout=QVBoxLayout(answers);layout.setContentsMargins(0,0,0,0);layout.setSpacing(15)
        content.addWidget(answers)
        entries=get_faq(self.lang)
        def refresh(value=""):
            self.faq_query=search.text()
            while layout.count():
                item=layout.takeAt(0)
                if item.widget():item.widget().deleteLater()
            needle=self.faq_query.casefold().strip()
            shown=0
            for entry in entries:
                if needle and needle not in (entry["question"]+" "+entry["answer"]).casefold():continue
                card=self.card(layout,20)
                card.addWidget(self.label(entry["question"],18,True))
                card.addWidget(self.label(entry["answer"],15))
                shown+=1
            if not shown:layout.addWidget(self.label(self.t("empty_search"),16,muted=True))
        search.textChanged.connect(refresh);refresh()
        intro.addWidget(self.button(self.t("support"),lambda:self.go("support"),name="faq_contact_support"))
