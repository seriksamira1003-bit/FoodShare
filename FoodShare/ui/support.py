"""Persistent local support requests and moderator conversations."""
from PySide6.QtWidgets import QTextEdit
from database import FoodShareError


class SupportMixin:
    def build_support(self,content):
        content.addWidget(self.label(self.t("support_hint"),15,muted=True))
        controls=self.row(content)
        controls.addWidget(self.button(self.t("refresh_data"),self.render,name="refresh_support"));controls.addStretch()
        compose=self.card(content,22)
        compose.addWidget(self.label(self.t("new_ticket"),21,True))
        subject=self.field(compose,"ticket_subject");subject.setMaxLength(120)
        compose.addWidget(self.label(self.t("ticket_message"),14,True))
        body=QTextEdit();body.setAcceptRichText(False);body.setObjectName("support_body")
        body.setAccessibleName(self.t("ticket_message"));body.setMinimumHeight(100);body.setMaximumHeight(150)
        compose.addWidget(body)
        def create():
            if not self.require_session():return
            try:ticket_id=self.db.create_ticket(self.user["id"],subject.text(),body.toPlainText())
            except FoodShareError as error:self.handle_error(error);return
            self.info(self.t("support_ticket_created"));self.go("support_thread",ticket_id)
        compose.addWidget(self.button(self.t("create_ticket"),create,True,name="submit_support_ticket"))
        try:rows=self.db.tickets(self.user["id"])
        except FoodShareError as error:content.addWidget(self.label(self.error_text(error)));return
        if not rows:content.addWidget(self.label(self.t("empty_tickets"),16))
        for ticket in rows:
            box=self.card(content,18)
            top=self.row(box)
            top.addWidget(self.label(f"#{ticket['id']} · {self.display_value(ticket['subject'])}",19,True));top.addStretch()
            top.addWidget(self.pill(self.t("ticket_open") if ticket["status"]=="open" else self.t("ticket_closed")))
            author=self.t("deleted_user") if ticket["display_name"]=="Deleted account" else ticket["display_name"]
            box.addWidget(self.label(author+" · "+ticket["updated_at"].replace("T"," ")[:16],13,muted=True))
            box.addWidget(self.button(self.t("open_ticket"),lambda i=ticket["id"]:self.go("support_thread",i),name=f"support_ticket_{ticket['id']}"))

    def build_support_thread(self,content):
        try:
            ticket=next((row for row in self.db.tickets(self.user["id"]) if row["id"]==self.selected_id),None)
            if not ticket:
                content.addWidget(self.label(self.t("not_available")));return
            messages=self.db.ticket_messages(self.user["id"],ticket["id"])
        except FoodShareError as error:content.addWidget(self.label(self.error_text(error)));return
        intro=self.card(content,22)
        intro.addWidget(self.label(f"#{ticket['id']} · {self.display_value(ticket['subject'])}",23,True))
        intro.addWidget(self.pill(self.t("ticket_open") if ticket["status"]=="open" else self.t("ticket_closed")))
        intro.addWidget(self.label(self.t("support_hint"),13,muted=True))
        def change_status():
            if not self.require_session() or not self.confirm(self.t("support_status_confirm")):return
            try:self.db.set_ticket_status(self.user["id"],ticket["id"],"closed" if ticket["status"]=="open" else "open")
            except FoodShareError as error:self.handle_error(error);return
            self.render()
        controls=self.row(intro)
        controls.addWidget(self.button(self.t("close_ticket") if ticket["status"]=="open" else self.t("reopen_ticket"),change_status,name="change_support_status"))
        controls.addWidget(self.button(self.t("refresh_data"),self.render,name="refresh_support_thread"))
        controls.addWidget(self.button(self.t("back"),lambda:self.go("support")));controls.addStretch()
        for message in messages:
            card=self.card(content,19)
            author=self.t("deleted_user") if message["display_name"]=="Deleted account" else message["display_name"]
            card.addWidget(self.label(author+" · "+self.t(message["role"]),16,True))
            card.addWidget(self.label(message["created_at"].replace("T"," ")[:16],12,muted=True))
            text=self.t("deleted_content") if message["body"]=="Deleted account content" else message["body"]
            card.addWidget(self.label(text,15))
        if ticket["status"]=="closed":
            content.addWidget(self.label(self.t("support_closed_hint"),15,muted=True));return
        reply=self.card(content,20)
        reply.addWidget(self.label(self.t("ticket_message"),14,True))
        body=QTextEdit();body.setAcceptRichText(False);body.setObjectName("support_reply")
        body.setAccessibleName(self.t("ticket_message"));body.setMinimumHeight(100);reply.addWidget(body)
        def send():
            if not self.require_session():return
            try:self.db.reply_ticket(self.user["id"],ticket["id"],body.toPlainText())
            except FoodShareError as error:self.handle_error(error);return
            self.render()
        reply.addWidget(self.button(self.t("reply_ticket"),send,True,name="send_support_reply"))
