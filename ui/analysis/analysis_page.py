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
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database.analysis import DatabaseAnalyzer
from ui.monitoring.widgets import MetricCard


def _format_size(value):
    units = ("B", "KB", "MB", "GB", "TB")
    size = float(value)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.1f} {unit}"
        size /= 1024


class AnalysisPage(QWidget):
    def __init__(self, connection):
        super().__init__()
        self._analyzer = DatabaseAnalyzer(connection)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(16)

        title = QLabel("DATABASE ANALYSIS")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        header = QGridLayout()
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setObjectName("refreshButton")
        self.refresh_button.clicked.connect(self.refresh)
        header.addWidget(self.refresh_button, 0, 1, alignment=Qt.AlignmentFlag.AlignRight)
        layout.addLayout(header)

        metrics = QGridLayout()
        self.metric_cards = [
            MetricCard("Database size", "N/A"),
            MetricCard("Tables", "N/A"),
            MetricCard("Indexes", "N/A"),
            MetricCard("Foreign keys", "N/A"),
        ]
        for index, card in enumerate(self.metric_cards):
            metrics.addWidget(card, 0, index)
        layout.addLayout(metrics)

        schema_label = QLabel("SCHEMA")
        schema_label.setObjectName("sectionTitle")
        layout.addWidget(schema_label)
        self.schema_tree = QTreeWidget()
        self.schema_tree.setHeaderLabels(["Table / column", "Type", "Key"])
        self.schema_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.schema_tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        issues_label = QLabel("POTENTIAL ISSUES")
        issues_label.setObjectName("sectionTitle")
        self.issues_table = QTableWidget(0, 2)
        self.issues_table.setHorizontalHeaderLabels(["", "Finding"])
        self.issues_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.issues_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.issues_table.verticalHeader().setVisible(False)
        self.issues_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        content_splitter = QSplitter(Qt.Orientation.Vertical)
        content_splitter.addWidget(self.schema_tree)
        issues_panel = QWidget()
        issues_layout = QVBoxLayout(issues_panel)
        issues_layout.setContentsMargins(0, 0, 0, 0)
        issues_layout.addWidget(issues_label)
        issues_layout.addWidget(self.issues_table)
        content_splitter.addWidget(issues_panel)
        content_splitter.setStretchFactor(0, 3)
        content_splitter.setStretchFactor(1, 1)
        content_splitter.setSizes([420, 150])
        layout.addWidget(content_splitter, 1)

        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)
        self.setStyleSheet(
            """
            QWidget { background: #f7f9fc; color: #172033; font-size: 13px; }
            QLabel#pageTitle { font-size: 22px; font-weight: 700; letter-spacing: 1px; }
            QLabel#sectionTitle { font-size: 14px; font-weight: 700; letter-spacing: .5px; }
            QLabel#statusLabel { color: #6b7280; font-size: 12px; }
            QTreeWidget, QTableWidget { background: white; border: 1px solid #e4e9f0; }
            QHeaderView::section { background: #f1f5f9; padding: 8px; border: none; }
            QPushButton#refreshButton { background: #2563eb; color: white; border: none;
                border-radius: 5px; padding: 8px 18px; font-weight: 600; }
            """
        )

    def refresh(self):
        try:
            data = self._analyzer.analyze()
        except Error as error:
            self.status_label.setText(f"Database error: {error}")
            return

        self.metric_cards[0].set_value(_format_size(data["database_size"]))
        self.metric_cards[1].set_value(str(data["tables_count"]))
        self.metric_cards[2].set_value(str(data["indexes_count"]))
        self.metric_cards[3].set_value(str(data["foreign_keys_count"]))

        self.schema_tree.clear()
        for table in data["schema"]:
            table_item = QTreeWidgetItem([table["name"], "", ""])
            self.schema_tree.addTopLevelItem(table_item)
            table_item.setExpanded(True)
            for column in table["columns"]:
                key = {"PRI": "PK", "MUL": "INDEX", "UNI": "UNIQUE"}.get(
                    column["key"], ""
                )
                QTreeWidgetItem(table_item, [column["name"], column["type"], key])

        self.issues_table.setRowCount(len(data["issues"]))
        for row, issue in enumerate(data["issues"]):
            icon = "⚠" if issue["level"] == "warning" else "✓"
            icon_item = QTableWidgetItem(icon)
            icon_item.setForeground(
                Qt.GlobalColor.darkYellow
                if issue["level"] == "warning"
                else Qt.GlobalColor.darkGreen
            )
            self.issues_table.setItem(row, 0, icon_item)
            self.issues_table.setItem(row, 1, QTableWidgetItem(issue["text"]))
        self.status_label.setText("Analysis refreshed from database")
