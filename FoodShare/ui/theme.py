"""Shared FoodShare colour, typography and focus styles."""
from pathlib import Path

def stylesheet(self):
    bg="#111C17" if self.contrast else "#F7F8F2"
    panel="#172A20" if self.contrast else "#FFFFFF"
    fg="#FFFFFF" if self.contrast else "#20372C"
    line="#FFFFFF" if self.contrast else "#DDE8DE"
    fsize=17 if self.large else 14
    check_icon=(Path(__file__).parent/"icons"/"check.svg").as_posix()
    return f"""
        QWidget {{background:{bg};color:{fg};font-family:'DejaVu Sans','Arial';font-size:{fsize}px;}}
        QFrame#sidebar {{background:#245C47;border:0;}}
        QFrame#card {{background:{panel};border:1px solid {line};border-radius:18px;}}
        QFrame#heroCard {{background:{'#172F25' if self.contrast else '#E7F0E2'};
                          border:1px solid {line};border-radius:22px;}}
        QLabel {{background:transparent;}}
        QPushButton {{background:#E5F1E7;color:#245C47;border:1px solid #C4DCCC;
                     border-radius:10px;padding:9px 15px;font-weight:600;min-height:24px;}}
        QPushButton:hover {{background:#CEE7D3;}}
        QPushButton:pressed {{background:#B2D5BD;}}
        QPushButton[primary='true'] {{background:#245C47;color:white;border:1px solid #245C47;}}
        QPushButton[navigation='true'] {{background:transparent;color:white;text-align:left;border:0;padding:0;font-size:{14 if self.large else 12}px;}}
        QPushButton[navigation='true'][selected='true'] {{background:#E5F1E7;color:#245C47;}}
        QPushButton#small {{padding:5px 8px;min-height:22px;}}
        QLineEdit,QTextEdit,QComboBox,QSpinBox,QDateTimeEdit {{background:{panel};color:{fg};
                     border:1px solid #87AB95;border-radius:9px;padding:8px;min-height:29px;}}
        QLineEdit:focus,QTextEdit:focus,QComboBox:focus,QDateTimeEdit:focus,QSpinBox:focus,
        QPushButton:focus {{border:2px solid #D49A3B;}}
        QScrollArea {{border:0;background:transparent;}}
        QScrollBar:vertical {{width:10px;}}
        QCheckBox {{spacing:9px;background:transparent;}}
        QCheckBox::indicator {{width:19px;height:19px;background:#FFFFFF;border:2px solid #87AB95;border-radius:4px;}}
        QCheckBox::indicator:checked {{image:url("{check_icon}");border-color:{'#FFFFFF' if self.contrast else '#245C47'};}}
        QCheckBox:focus {{border:2px solid #D49A3B;border-radius:4px;}}
        QPushButton[destructive='true'] {{background:#943B38;color:white;border:1px solid #943B38;}}
        QPushButton:disabled {{background:{'#263C31' if self.contrast else '#EEF0EC'};color:{'#B9CABF' if self.contrast else '#64776B'};}}
    """


