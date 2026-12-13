from datetime import datetime

from mysql.connector import Error
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGridLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.monitoring.widgets import MetricCard
from database.monitoring import MonitoringRepository


class MonitoringPage(QWidget):
    def __init__(self, connection):
        super().__init__()
        self._monitoring = MonitoringRepository(connection)

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(20)

        heading = QLabel("MONITORING")
        heading.setObjectName("pageTitle")
        layout.addWidget(heading)

        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        metrics_layout = QGridLayout()
        metrics_layout.setHorizontalSpacing(12)
        metrics_layout.setVerticalSpacing(12)
        self.metric_cards = [
            MetricCard("Active connections", "12"),
            MetricCard("Active queries", "7"),
            MetricCard("Queries/min", "134"),
            MetricCard("Average query time", "0.82 s"),
            MetricCard("Peak load", "14:00–15:00"),
        ]
        for index, card in enumerate(self.metric_cards):
            metrics_layout.addWidget(card, index // 3, index % 3)
        layout.addLayout(metrics_layout)

        queries_header = QGridLayout()
        queries_title = QLabel("ACTIVE QUERIES")
        queries_title.setObjectName("sectionTitle")
        queries_header.addWidget(queries_title, 0, 0)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setObjectName("refreshButton")
        self.refresh_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_button.clicked.connect(self.refresh)
        queries_header.addWidget(
            self.refresh_button,
            0,
            1,
            alignment=Qt.AlignmentFlag.AlignRight,
        )
        layout.addLayout(queries_header)

        self.queries_table = QTableWidget(0, 3)
        self.queries_table.setHorizontalHeaderLabels(["Query", "Time", "Status"])
        self.queries_table.setObjectName("queriesTable")
        self.queries_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.queries_table.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )
        self.queries_table.verticalHeader().setVisible(False)
        self.queries_table.horizontalHeader().setStretchLastSection(True)
        self.queries_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.queries_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )
        layout.addWidget(self.queries_table, 1)

        self.setStyleSheet(
            """
            QWidget {
                background: #f7f9fc;
                color: #172033;
                font-size: 13px;
            }
            QLabel#pageTitle {
                color: #172033;
                font-size: 22px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            QLabel#statusLabel {
                color: #6b7280;
                font-size: 12px;
            }
            QFrame#metricCard {
                background: white;
                border: 1px solid #e4e9f0;
                border-radius: 8px;
            }
            QLabel#metricTitle {
                color: #667085;
                font-size: 12px;
            }
            QLabel#metricValue {
                color: #172033;
                font-size: 22px;
                font-weight: 700;
            }
            QLabel#sectionTitle {
                color: #172033;
                font-size: 14px;
                font-weight: 700;
                letter-spacing: 0.5px;
            }
            QPushButton#refreshButton {
                background: #2563eb;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 18px;
                font-weight: 600;
            }
            QPushButton#refreshButton:hover {
                background: #1d4ed8;
            }
            QTableWidget#queriesTable {
                background: white;
                border: 1px solid #e4e9f0;
                border-radius: 8px;
                gridline-color: #edf0f4;
                selection-background-color: #eff6ff;
            }
            QHeaderView::section {
                background: #f1f5f9;
                color: #667085;
                border: none;
                border-bottom: 1px solid #e4e9f0;
                padding: 10px 12px;
                font-weight: 600;
            }
            QTableWidget::item {
                padding: 10px 12px;
                border-bottom: 1px solid #f1f3f5;
            }
            """
        )

    def refresh(self):
        try:
            data = self._monitoring.snapshot()
        except Error as error:
            self.status_label.setText(f"Database error: {error}")
            self.queries_table.setRowCount(0)
            return

        self.metric_cards[0].set_value(str(data["active_connections"]))
        self.metric_cards[1].set_value(str(data["active_queries"]))
        self.metric_cards[2].set_value(f"{data['queries_per_minute']:.0f}")
        average_time = data["average_query_time"]
        self.metric_cards[3].set_value(
            f"{average_time:.2f} s" if average_time is not None else "N/A"
        )
        self.metric_cards[4].set_value(data["peak_load"])

        query_rows = [
            (row["query"], row["time"], row["status"])
            for row in data["queries"]
        ]
        self.queries_table.setRowCount(len(query_rows))
        for row_index, row in enumerate(query_rows):
            for column_index, value in enumerate(row):
                item = QTableWidgetItem(value)
                if column_index == 2:
                    item.setForeground(Qt.GlobalColor.darkGreen)
                self.queries_table.setItem(row_index, column_index, item)

        updated_at = datetime.now().strftime("%H:%M:%S")
        self.status_label.setText(f"Last updated: {updated_at}")
