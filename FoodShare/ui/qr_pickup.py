"""Reservation QR display and a complete, single-use restaurant pickup flow."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QVBoxLayout, QWidget

from database import FoodShareError
from services.qr_service import qr_png_bytes, read_qr_image


class QRPickupMixin:
    def build_ticket(self, content):
        try:
            data=self.db.reservation_ticket(self.user["id"],self.selected_id)
        except FoodShareError as error:
            content.addWidget(self.label(self.error_text(error)));return
        box=self.card(content,24)
        box.addWidget(self.label(f"#{data['id']} · {self.display_value(data['title'])}",23,True))
        box.addWidget(self.label(self.display_value(data["restaurant_name"]),16,muted=True))
        box.addWidget(self.label(f"{self.t('qty')}: {data['quantity']} · {self.t('status')}: {self.t(data['status'])}",15))
        box.addWidget(self.label(self.t("pickup")+": "+data["pickup_start"].replace("T"," ")[:16]+" – "+data["pickup_end"].replace("T"," ")[:16],15))
        if data["status"]!="reserved":
            box.addWidget(self.label(self.t("qr_inactive"),15))
        else:
            token=data["pickup_token"]
            try:
                png=qr_png_bytes(token)
                pixmap=QPixmap();pixmap.loadFromData(png,"PNG")
                qr=QLabel();qr.setObjectName("reservation_qr")
                qr.setPixmap(pixmap.scaled(270,270,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.FastTransformation))
                qr.setAccessibleName(self.t("ticket"));qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
                qr.setStyleSheet("background:white;padding:12px;border-radius:12px;")
                box.addWidget(qr,0,Qt.AlignmentFlag.AlignHCenter)
            except (ValueError,ImportError):
                pixmap=None
                box.addWidget(self.label(self.t("qr_image_error"),14))
            box.addWidget(self.label(self.t("qr_hint"),14,muted=True))
            code=self.field(box,"pickup_code",value=token)
            code.setReadOnly(True)
            controls=self.row(box)
            def copy_code():
                QApplication.clipboard().setText(token)
                self.info(self.t("code_copied"))
            def save_image():
                path,_=QFileDialog.getSaveFileName(self,self.t("save_qr"),f"FoodShare_order_{data['id']}.png","PNG (*.png)")
                if not path:return
                if not path.lower().endswith(".png"):path+=".png"
                if pixmap and pixmap.save(path,"PNG"):self.info(self.t("qr_saved"))
                else:self.warning(self.t("qr_image_error"))
            controls.addWidget(self.button(self.t("copy_code"),copy_code,name="copy_pickup_code"))
            save=self.button(self.t("save_qr"),save_image,True,name="save_qr_image")
            save.setEnabled(pixmap is not None);controls.addWidget(save);controls.addStretch()
        box.addWidget(self.button(self.t("back"),lambda:self.go("reservations")))

    def build_pickup(self, content):
        box=self.card(content,24)
        box.addWidget(self.label(self.t("pickup_check_hint"),16))
        token=self.field(box,"pickup_code","FS5-…")
        token.setMaxLength(128)
        token.setObjectName("pickup_token_entry")
        controls=self.row(box)
        result=QWidget();result.setObjectName("pickup_result")
        result_layout=QVBoxLayout(result);result_layout.setContentsMargins(0,0,0,0)
        content.addWidget(result)
        def clear_result():
            while result_layout.count():
                item=result_layout.takeAt(0)
                if item.widget():item.widget().deleteLater()
        def verify():
            if not self.require_session():return
            clear_result()
            try:data=self.db.lookup_pickup(self.user["id"],token.text())
            except FoodShareError as error:self.handle_error(error);return
            verified_token=token.text().strip()
            summary=self.card(result_layout,22)
            summary.addWidget(self.label(f"#{data['id']} · {data['title']}",22,True))
            summary.addWidget(self.label(f"{self.t('qty')}: {data['quantity']}",17))
            summary.addWidget(self.label(self.t("pickup")+": "+data["pickup_start"].replace("T"," ")[:16]+" – "+data["pickup_end"].replace("T"," ")[:16],14))
            def complete():
                if not self.require_session() or not self.confirm(self.t("pickup_confirm")):return
                try:self.db.complete_pickup(self.user["id"],verified_token)
                except FoodShareError as error:self.handle_error(error);return
                self.info(self.t("success_complete"));self.go("incoming")
            summary.addWidget(self.button(self.t("confirm_pickup"),complete,True,name="confirm_pickup"))
        def import_image():
            path,_=QFileDialog.getOpenFileName(self,self.t("import_qr"),"",self.t("image_files")+" (*.png *.jpg *.jpeg *.webp)")
            if not path:return
            try:token.setText(read_qr_image(path))
            except (OSError,ValueError,ImportError) as error:
                self.handle_error(error);return
            verify()
        controls.addWidget(self.button(self.t("verify_code"),verify,True,name="verify_pickup_code"))
        controls.addWidget(self.button(self.t("import_qr"),import_image,name="import_qr_image"))
        controls.addStretch()
        token.returnPressed.connect(verify)
        token.textChanged.connect(clear_result)
        box.addWidget(self.label(self.t("qr_no_camera"),13,muted=True))
