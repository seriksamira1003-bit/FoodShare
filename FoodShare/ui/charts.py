"""Small native Qt charts with accessible descriptions and exact value tables."""
from __future__ import annotations

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QPainterPath, QFont
from PySide6.QtWidgets import QWidget


class ServingsChart(QWidget):
    def __init__(self, labels, values, title, *, dark=False, large=False, horizontal=False):
        super().__init__()
        self.labels=list(labels);self.values=list(values);self.dark=dark;self.large=large
        self.horizontal=horizontal
        self.setMinimumHeight(230 if horizontal else 270)
        self.setMinimumWidth(300)
        self.setAccessibleName(title)
        self.setAccessibleDescription("; ".join(f"{label}: {value}" for label,value in zip(labels,values)))
        self.setObjectName("category_chart" if horizontal else "daily_chart")

    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fg=QColor("#ECF4EB" if self.dark else "#284536")
        grid=QColor("#506559" if self.dark else "#D9E5DC")
        accent=QColor("#A7DAB7" if self.dark else "#327758")
        painter.setFont(QFont("DejaVu Sans",11 if self.large else 9))
        maximum=max(1,max(self.values,default=0))
        if self.horizontal:
            label_width=min(210,self.width()*0.38)
            width=max(70,self.width()-label_width-60)
            row_height=max(34,(self.height()-20)/max(1,len(self.values)))
            for i,(name,value) in enumerate(zip(self.labels,self.values)):
                y=10+i*row_height
                painter.setPen(fg)
                painter.drawText(QRectF(0,y,label_width-12,row_height),Qt.AlignmentFlag.AlignVCenter|Qt.TextFlag.TextWordWrap,name)
                painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(grid)
                painter.drawRoundedRect(QRectF(label_width,y+8,width,max(14,row_height-18)),5,5)
                painter.setBrush(accent)
                if value>0:painter.drawRoundedRect(QRectF(label_width,y+8,width*value/maximum,max(14,row_height-18)),5,5)
                painter.setPen(fg)
                painter.drawText(QRectF(label_width+width+6,y,44,row_height),Qt.AlignmentFlag.AlignVCenter,str(value))
        else:
            plot=QRectF(48,16,max(100,self.width()-68),self.height()-58)
            max_tick=max(4,((maximum+3)//4)*4)
            for tick in range(5):
                y=plot.bottom()-plot.height()*tick/4
                painter.setPen(QPen(grid,1));painter.drawLine(QPointF(plot.left(),y),QPointF(plot.right(),y))
                painter.setPen(fg)
                painter.drawText(QRectF(0,y-10,38,22),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,str(int(max_tick*tick/4)))
            path=QPainterPath();points=[]
            for i,value in enumerate(self.values):
                x=plot.left()+plot.width()*i/max(1,len(self.values)-1)
                y=plot.bottom()-plot.height()*value/max_tick
                point=QPointF(x,y);points.append(point)
                if i==0:path.moveTo(point)
                else:path.lineTo(point)
            painter.setPen(QPen(accent,3));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawPath(path)
            painter.setBrush(accent)
            if len(points)<=31:
                for point in points:painter.drawEllipse(point,3,3)
            indexes=sorted({round(i*(len(self.labels)-1)/4) for i in range(5)}) if self.labels else []
            painter.setPen(fg)
            for i in indexes:
                x=plot.left()+plot.width()*i/max(1,len(self.labels)-1)
                painter.drawText(QRectF(x-35,plot.bottom()+9,70,25),Qt.AlignmentFlag.AlignHCenter,self.labels[i][5:])
        painter.end()
