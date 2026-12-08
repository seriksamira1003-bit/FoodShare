"""FoodShare assistant UI module."""
from __future__ import annotations

from PySide6.QtCore import Qt, QThread, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QTextEdit, QLineEdit
from ai_assistant import ask_foodshare, current_key, save_key, delete_key

class ChatWorker(QThread):
    succeeded=Signal(str)
    failed=Signal(str)

    def __init__(self,history:list[dict],language:str,key:str):
        super().__init__()
        self.history=[dict(row) for row in history]
        self.language=language
        self.key=key

    def run(self):
        try:self.succeeded.emit(ask_foodshare(self.history,self.language,self.key))
        except Exception as error:
            # Never show raw HTTP error details, which can contain sensitive data.
            kind=type(error).__name__
            self.failed.emit("auth" if "Authentication" in kind else ("quota" if "RateLimit" in kind else "network"))



class AssistantMixin:
    def build_chat(self,content):
        setup=self.card(content,22)
        setup.addWidget(self.label(self.t("chat_introduction"),17))
        setup.addWidget(self.button(self.t("faq"),lambda:self.go("faq"),name="ai_offline_faq"))
        connected=bool(self.chat_key_session or current_key())
        setup.addWidget(self.pill(self.t("ai_ready") if connected else self.t("ai_not_ready"),dark=connected),
                        0,Qt.AlignmentFlag.AlignLeft)
        if self.role=="superadmin":
            setup.addWidget(self.label(self.t("api_key_instructions"),14,muted=True))
            setup.addWidget(self.button(self.t("open_api_keys"),
                lambda:QDesktopServices.openUrl(QUrl("https://platform.openai.com/api-keys")),small=True),
                0,Qt.AlignmentFlag.AlignLeft)
            entry=self.field(setup,"api_key","sk-…",password=True)
            controls=self.row(setup)
            def save():
                value=entry.text().strip()
                try:
                    save_key(value)
                    self.chat_key_session=""
                    self.info(self.t("key_saved"))
                except ValueError:
                    self.warning(self.t("key_format_error"));return
                except Exception:
                    self.chat_key_session=value
                    self.warning(self.t("key_session_only"))
                entry.clear()
                self.render()
            controls.addWidget(self.button(self.t("connect_ai"),save,True))
            controls.addWidget(self.button(self.t("remove_ai_key"),self.remove_ai_key))
            controls.addStretch()
        elif not connected:
            setup.addWidget(self.label(self.t("ask_admin_for_key"),14,muted=True))
        chat=self.card(content,20)
        chat.addWidget(self.label(self.t("chat_title"),20,True))
        transcript=QTextEdit()
        transcript.setReadOnly(True)
        transcript.setMinimumHeight(230)
        transcript.setAccessibleName(self.t("chat_title"))
        entries=[(self.t("you") if item["role"]=="user" else "FoodShare AI")+":\n"+item["content"]
                 for item in self.chat_history]
        transcript.setPlainText("\n\n".join(entries) if entries else self.t("chat_empty"))
        chat.addWidget(transcript)
        question=QLineEdit()
        question.setMaxLength(600)
        question.setPlaceholderText(self.t("chat_placeholder"))
        question.setAccessibleName(self.t("chat_placeholder"))
        question.setEnabled(not self.chat_busy)
        chat.addWidget(question)
        send=self.button(self.t("thinking") if self.chat_busy else self.t("send_message"),
            lambda:self.send_chat_message(question.text()),True)
        send.setEnabled(not self.chat_busy and connected)
        chat.addWidget(send,0,Qt.AlignmentFlag.AlignLeft)
        chat.addWidget(self.label(self.t("chat_privacy"),12,muted=True))


    def remove_ai_key(self):
        try:delete_key()
        except Exception:self.warning(self.t("generic_error"));return
        self.chat_key_session=""
        self.info(self.t("key_removed"))
        self.render()


    def send_chat_message(self,question:str):
        question=question.strip()
        if not question or self.chat_busy:return
        if not self.require_session():return
        if self.chat_worker and self.chat_worker.isRunning():return
        key=self.chat_key_session or current_key()
        if not key:self.warning(self.t("ai_not_ready"));return
        if len(self.chat_history)>=40:
            self.warning(self.t("chat_limit"));return
        self.chat_history.append({"role":"user","content":question})
        self.chat_busy=True
        self.render()
        worker=ChatWorker(self.chat_history,self.lang,key)
        self.chat_worker=worker
        epoch=self._session_epoch
        worker.succeeded.connect(lambda text:self.ai_succeeded(text,epoch))
        worker.failed.connect(lambda kind:self.ai_failed(kind,epoch))
        def finished():
            if self.chat_worker is worker:self.chat_worker=None
            worker.deleteLater()
        worker.finished.connect(finished)
        worker.start()


    def ai_succeeded(self,text:str,epoch=None):
        if epoch is None or epoch==self._session_epoch:
            self.chat_history.append({"role":"assistant","content":text})
        self.chat_busy=False
        if self.page=="chat":self.render()


    def ai_failed(self,kind:str,epoch=None):
        self.chat_busy=False
        if epoch is None or epoch==self._session_epoch:
            self.chat_history.append({"role":"assistant","content":self.t("ai_error_"+kind)})
        if self.page=="chat":self.render()


