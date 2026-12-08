"""FoodShare listing editor UI module."""
from __future__ import annotations

import shutil
from pathlib import Path
from uuid import uuid4
from PySide6.QtCore import QDateTime, Qt
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import QVBoxLayout, QComboBox, QSpinBox, QDateTimeEdit, QTextEdit, QFileDialog
from database import FoodShareError
from ui.widgets import FoodPhoto, photo_path, PROJECT_ROOT

class ListingEditorMixin:
    def listing_form(self, content, editing=False):
        current=self.db.listing(self.selected_id) if editing and self.selected_id else None
        if editing and (not current or current["owner_id"]!=self.user["id"]):
            content.addWidget(self.label(self.t("not_available")));return
        box=self.card(content)
        box.addWidget(self.label(self.t("formhint"),14,muted=True))
        title=self.field(box,"title",value=current["title"] if current else "")
        category_keys=["bakery","meal","produce","dessert","other"]
        box.addWidget(self.label(self.t("category"),14,True))
        category=QComboBox();category.addItems([self.t(x) for x in category_keys]);box.addWidget(category)
        if current:category.setCurrentIndex(category_keys.index(current["category"]))
        r=self.row(box)
        halves=[]
        for key,initial in [("original_price",current["original_price"] if current else 0),("price",current["price"] if current else 0),("qty",current["quantity"] if current else 1)]:
            section=QVBoxLayout();section.addWidget(self.label(self.t(key),14,True))
            w=QSpinBox();w.setRange(0 if key!="qty" else 1,10_000_000 if key!="qty" else 10_000)
            w.setValue(initial);w.setAccessibleName(self.t(key));section.addWidget(w);r.addLayout(section);halves.append(w)
        original,price,qty=halves
        address=self.field(box,"address",value=current["address"] if current else "")
        times=self.row(box);date_widgets=[]
        start_default=QDateTime.currentDateTime().addSecs(3600)
        for key,default in [("pickup_start",current["pickup_start"] if current else None),("pickup_end",current["pickup_end"] if current else None)]:
            section=QVBoxLayout();section.addWidget(self.label(self.t(key),14,True))
            picker=QDateTimeEdit();picker.setCalendarPopup(True);picker.setDisplayFormat("yyyy-MM-dd HH:mm")
            picker.setLocale(self.locale_value);picker.setObjectName(key)
            picker.setDateTime(QDateTime.fromString(default,Qt.DateFormat.ISODate) if default else start_default.addSecs(3600 if key=="pickup_end" else 0))
            picker.setAccessibleName(self.t(key));section.addWidget(picker);times.addLayout(section);date_widgets.append(picker)
        box.addWidget(self.label(self.t("description"),14,True))
        desc=QTextEdit();desc.setAcceptRichText(False);desc.setObjectName("description");desc.setPlainText(current["description"] if current else "");desc.setMinimumHeight(110)
        desc.setAccessibleName(self.t("description"));box.addWidget(desc)
        box.addWidget(self.label(self.t("food_information"),20,True))
        ingredients=self.field(box,"ingredients",value=current.get("ingredients","") if current else "")
        allergens=self.field(box,"allergens",self.t("allergens_placeholder"),value=current.get("allergens","") if current else "")
        storage=self.field(box,"storage_conditions",value=current.get("storage_conditions","") if current else "")
        box.addWidget(self.label(self.t("expires_at"),14,True))
        expires=QDateTimeEdit();expires.setObjectName("expires_at");expires.setLocale(self.locale_value)
        expires.setCalendarPopup(True);expires.setDisplayFormat("yyyy-MM-dd HH:mm")
        expiry=current.get("expires_at") or current["pickup_end"] if current else None
        expires.setDateTime(QDateTime.fromString(expiry,Qt.DateFormat.ISODate) if expiry else date_widgets[1].dateTime())
        expires.setAccessibleName(self.t("expires_at"));box.addWidget(expires)
        box.addWidget(self.label(self.t("expiry_hint"),13,muted=True))
        box.addWidget(self.label(self.t("food_info_hint"),13,muted=True))
        photo_reference={"path":current.get("image_path","") if current else ""}
        box.addWidget(self.label(self.t("photo_upload"),14,True))
        photo_row=self.row(box)
        preview=FoodPhoto(photo_path(current or {"category":"bakery"}),self.t("photo_preview"),115)
        photo_row.addWidget(preview,1)
        def choose_photo():
            filename,_=QFileDialog.getOpenFileName(self,self.t("photo_upload"),"",
                self.t("image_files")+" (*.png *.jpg *.jpeg *.webp)")
            if not filename:return
            source=Path(filename)
            try:
                if source.suffix.lower() not in {".png",".jpg",".jpeg",".webp"} or source.stat().st_size>12_000_000:
                    raise ValueError("Photo too large or unsupported")
                if not QImageReader(str(source)).canRead():
                    raise ValueError("Unreadable image")
                destination=PROJECT_ROOT/"uploads"/(uuid4().hex+source.suffix.lower())
                destination.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(source,destination)
                photo_reference["path"]="uploads/"+destination.name
                preview.image=QPixmap(str(destination))
                preview.update()
            except (OSError,ValueError):
                self.warning(self.t("photo_error"))
        photo_row.addWidget(self.button(self.t("choose_photo"),choose_photo),0,Qt.AlignmentFlag.AlignVCenter)
        def submit():
            if not self.require_session():return
            values=dict(title=title.text(),category=category_keys[category.currentIndex()],original_price=original.value(),
                price=price.value(),quantity=qty.value(),address=address.text(),
                pickup_start=date_widgets[0].dateTime().toString(Qt.DateFormat.ISODate),
                pickup_end=date_widgets[1].dateTime().toString(Qt.DateFormat.ISODate),
                description=desc.toPlainText(),image_path=photo_reference["path"],
                ingredients=ingredients.text(),allergens=allergens.text(),storage_conditions=storage.text(),
                expires_at=expires.dateTime().toString(Qt.DateFormat.ISODate))
            try:
                if editing:self.db.update_listing(self.user["id"],self.selected_id,values)
                else:self.db.create_listing(self.user["id"],values)
            except FoodShareError as error:self.handle_error(error);return
            self.info(self.t("success_edit" if editing else "success_add"));self.go("mine")
        buttons=self.row(box);buttons.addWidget(self.button(self.t("save"),submit,True,name="save_listing"))
        buttons.addWidget(self.button(self.t("cancel"),lambda:self.go("mine")));buttons.addStretch(1)


    def build_add(self, content):self.listing_form(content)


    def build_edit(self, content):self.listing_form(content,True)


