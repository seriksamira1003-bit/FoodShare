"""FoodShare widgets UI module."""
from __future__ import annotations

from pathlib import Path
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QFrame, QVBoxLayout, QHBoxLayout, QSizePolicy, QLineEdit, QMessageBox
from localization import translate_error
from security import generate_password, valid_password

PROJECT_ROOT=Path(__file__).resolve().parents[1]
_PHOTO_CACHE:dict[str,QPixmap]={}


def photo_path(data: dict) -> Path:
    """Safely resolve only bundled or uploaded images; otherwise use a themed fallback."""
    named=str(data.get("image_path","") or "").replace("\\","/")
    relative=Path(named)
    if (named and not relative.is_absolute() and len(relative.parts)==2
            and relative.parts[0] in {"assets","uploads"} and ".." not in relative.parts):
        existing=PROJECT_ROOT/relative
        if existing.is_file():return existing
    fallback={"bakery":"bakery.png","dessert":"cafe.png","produce":"salad.png",
              "meal":"bowl.png","other":"cafe.png"}
    return PROJECT_ROOT/"assets"/fallback.get(data.get("category","other"),"cafe.png")


class FoodPhoto(QWidget):
    """Accessible cover-cropped food photography with soft rounded edges."""
    def __init__(self, path: Path, alt: str, height: int = 164, radius: int = 15):
        super().__init__()
        self.radius=radius
        self.setFixedHeight(height)
        self.setMinimumWidth(80)
        self.setAccessibleName(alt)
        self.setToolTip(alt)
        path_key=str(path)
        if path_key not in _PHOTO_CACHE:
            _PHOTO_CACHE[path_key]=QPixmap(path_key)
        self.image=_PHOTO_CACHE[path_key]

    def paintEvent(self, event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(self.rect())
        clip=QPainterPath()
        clip.addRoundedRect(rect,self.radius,self.radius)
        painter.setClipPath(clip)
        painter.fillRect(rect,QColor("#E5EBDC"))
        if not self.image.isNull():
            w,h=self.image.width(),self.image.height()
            ratio=rect.width()/max(rect.height(),1)
            if w/h>ratio:
                crop_width=h*ratio
                source=QRectF((w-crop_width)/2,0,crop_width,h)
            else:
                crop_height=w/ratio
                source=QRectF(0,(h-crop_height)/2,w,crop_height)
            painter.drawPixmap(rect,self.image,source)
        painter.end()



class ToolkitMixin:
    def label(self, text: str, size=15, bold=False, muted=False):
        widget=QLabel(str(text))
        widget.setTextFormat(Qt.TextFormat.PlainText)
        widget.setWordWrap(True)
        base=size+(3 if self.large else 0)
        color=("#E6F4E8" if self.contrast else "#64786C") if muted else ("#FFFFFF" if self.contrast else "#20372C")
        widget.setStyleSheet(f"font-size:{base}px;font-weight:{700 if bold else 400};color:{color};background:transparent;")
        return widget


    def button(self, text: str, handler, primary=False, small=False, name=None):
        b=QPushButton(text)
        b.setProperty("primary", primary)
        if small:b.setObjectName("small")
        if name:b.setObjectName(name)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setAccessibleName(text)
        b.clicked.connect(lambda checked=False: handler())
        return b


    def card(self, layout, padding=20):
        frame=QFrame();frame.setObjectName("card")
        v=QVBoxLayout(frame);v.setContentsMargins(padding,padding,padding,padding);v.setSpacing(13)
        layout.addWidget(frame)
        return v


    def pill(self, text: str, *, dark=False):
        w=QLabel(text)
        w.setTextFormat(Qt.TextFormat.PlainText)
        bg="#245C47" if dark else ("#294839" if self.contrast else "#ECF4E8")
        fg="#FFFFFF" if dark else ("#FFFFFF" if self.contrast else "#245C47")
        w.setStyleSheet(f"background:{bg};color:{fg};border-radius:10px;padding:5px 10px;font-size:12px;font-weight:700;")
        w.setAlignment(Qt.AlignmentFlag.AlignCenter)
        w.setSizePolicy(QSizePolicy.Policy.Fixed,QSizePolicy.Policy.Fixed)
        return w


    def row(self, layout):
        r=QHBoxLayout();r.setSpacing(10);layout.addLayout(r);return r


    def field(self, layout, key, placeholder="", value="", password=False):
        layout.addWidget(self.label(self.t(key),14,True))
        w=QLineEdit(value);w.setPlaceholderText(placeholder)
        w.setObjectName(key)
        w.setMaxLength(254 if key=="email" else (64 if password else 1000))
        if password:w.setEchoMode(QLineEdit.EchoMode.Password)
        w.setAccessibleName(self.t(key));layout.addWidget(w)
        return w


    def new_password_field(self,layout,key="password"):
        password=self.field(layout,key,self.t("password_hint"),password=True)
        layout.addWidget(self.label(self.t("password_rules"),13,muted=True))
        controls=self.row(layout)
        def make_password():
            password.setText(generate_password())
            password.setEchoMode(QLineEdit.EchoMode.Normal)
        def toggle_visibility():
            password.setEchoMode(QLineEdit.EchoMode.Normal if
                password.echoMode()==QLineEdit.EchoMode.Password else QLineEdit.EchoMode.Password)
        generate=self.button(self.t("generate_password"),make_password,small=True)
        generate.setObjectName("generate_password")
        controls.addWidget(generate)
        controls.addWidget(self.button(self.t("show_password"),toggle_visibility,small=True))
        controls.addStretch()
        return password


    def info(self, message: str):
        dialog=QMessageBox(QMessageBox.Icon.Information,"FoodShare",str(message),QMessageBox.StandardButton.Ok,self)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.button(QMessageBox.StandardButton.Ok).setText(self.t("close_window"))
        dialog.exec()


    def warning(self, message: str):
        dialog=QMessageBox(QMessageBox.Icon.Warning,self.t("error"),str(message),QMessageBox.StandardButton.Ok,self)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.button(QMessageBox.StandardButton.Ok).setText(self.t("close_window"))
        dialog.exec()


    def handle_error(self, error: Exception):
        self.warning(translate_error(str(error),self.lang))

    def error_text(self, error: Exception):
        return translate_error(str(error),self.lang)

    def display_value(self,value):
        return self.t("deleted_content") if value=="Deleted account content" else (self.t("deleted_user") if value=="Deleted account" else str(value))


    def confirm(self, text: str) -> bool:
        dialog=QMessageBox(QMessageBox.Icon.Question,"FoodShare",text,
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,self)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.button(QMessageBox.StandardButton.Yes).setText(self.t("yes"))
        dialog.button(QMessageBox.StandardButton.No).setText(self.t("no"))
        dialog.setDefaultButton(QMessageBox.StandardButton.No)
        return dialog.exec()==QMessageBox.StandardButton.Yes


