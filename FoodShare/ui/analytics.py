"""FoodShare analytics UI module."""
from __future__ import annotations

from PySide6.QtWidgets import QFrame, QGridLayout, QVBoxLayout, QComboBox, QCheckBox, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QTabWidget, QWidget
from database import FoodShareError
from ui.charts import ServingsChart

class AnalyticsMixin:
    def build_stats(self, content):
        intro=self.card(content,20)
        intro.addWidget(self.label(self.t("analytics_hint"),14,muted=True))
        controls=self.row(intro)
        controls.addWidget(self.label(self.t("period_days"),14,True))
        days=QComboBox();days.setObjectName("analytics_period");days.setAccessibleName(self.t("period_days"))
        for value in (7,30,90):days.addItem(str(value),value)
        days.setCurrentIndex((7,30,90).index(self.analytics_days));controls.addWidget(days)
        examples=QCheckBox(self.t("include_samples"));examples.setObjectName("include_samples")
        examples.setChecked(self.analytics_samples);controls.addWidget(examples);controls.addStretch()
        def update_days():self.analytics_days=days.currentData();self.render()
        def update_samples(value):self.analytics_samples=value;self.render()
        days.currentIndexChanged.connect(update_days);examples.toggled.connect(update_samples)
        try:data=self.db.analytics(self.user["id"],self.analytics_days,self.analytics_samples)
        except FoodShareError as error:content.addWidget(self.label(self.error_text(error)));return
        totals=data["totals"]
        labels=["completed_orders","saved_servings","savings","cancelled_orders","active_orders","total_paid"]
        grid=QGridLayout();grid.setSpacing(16);content.addLayout(grid)
        for i,key in enumerate(labels):
            frame=QFrame();frame.setObjectName("card");v=QVBoxLayout(frame)
            v.setContentsMargins(17,16,17,16)
            value=f"{totals[key]:,}"+(" ₸" if key in {"savings","total_paid"} else "")
            v.addWidget(self.label(self.t(key),14,muted=True));v.addWidget(self.label(value,27,True))
            grid.addWidget(frame,i//3,i%3)
        if totals.get("estimated_orders"):
            content.addWidget(self.label(self.t("analytics_estimates"),13,muted=True))
        charts=self.card(content,20)
        tabs=QTabWidget();tabs.setObjectName("analytics_tabs")
        tabs.setAccessibleName(self.t("stats"));charts.addWidget(tabs)
        daily=data["daily"];categories=data["categories"]
        daily_widget=QWidget();daily_layout=QVBoxLayout(daily_widget)
        daily_layout.addWidget(ServingsChart([row["date"] for row in daily],[row["servings"] for row in daily],self.t("daily_servings"),dark=self.contrast,large=self.large))
        if not any(row["servings"] for row in daily):daily_layout.addWidget(self.label(self.t("chart_empty"),14,muted=True))
        tabs.addTab(daily_widget,self.t("daily_servings"))
        category_widget=QWidget();category_layout=QVBoxLayout(category_widget)
        category_layout.addWidget(ServingsChart([self.t(row["category"]) for row in categories],[row["servings"] for row in categories],self.t("category_servings"),dark=self.contrast,large=self.large,horizontal=True))
        if not categories:category_layout.addWidget(self.label(self.t("chart_empty"),14,muted=True))
        tabs.addTab(category_widget,self.t("category_servings"))
        table=QTableWidget(len(daily),4);table.setObjectName("analytics_data")
        table.setAccessibleName(self.t("chart_data"))
        table.setHorizontalHeaderLabels([self.t("date"),self.t("saved_servings"),self.t("completed_orders"),self.t("savings")])
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setMinimumHeight(270)
        for i,row in enumerate(daily):
            for j,key in enumerate(("date","servings","orders","savings")):
                table.setItem(i,j,QTableWidgetItem(str(row[key])))
        tabs.addTab(table,self.t("chart_data"))


