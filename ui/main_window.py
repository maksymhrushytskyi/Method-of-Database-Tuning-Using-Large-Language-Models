
from PySide6.QtWidgets import (
    QWidget,
    QPushButton,
    QVBoxLayout,
    QStackedWidget,
    QHBoxLayout,
)

from ui.monitoring.monitoring_page import MonitoringPage
from ui.analysis.analysis_page import AnalysisPage
from ui.tuning.tuning_page import TuningPage


class MainWindow(QWidget):
    def __init__(self, connection):
        super().__init__()

        self.setWindowTitle("Database Tuning Using LLM")
        self.setMinimumSize(1000, 700)
        self.resize(1200, 800)

        # Main layout
        main_layout = QHBoxLayout(self)

        # Left menu
        menu_layout = QVBoxLayout()

        self.monitoring_button = QPushButton("Monitoring")
        self.analysis_button = QPushButton("Analysis")
        self.tuning_button = QPushButton("Tuning")

        menu_layout.addWidget(self.monitoring_button)
        menu_layout.addWidget(self.analysis_button)
        menu_layout.addWidget(self.tuning_button)
        menu_layout.addStretch()

        # Pages
        self.pages = QStackedWidget()

        self.monitoring_page = MonitoringPage(connection)
        self.analysis_page = AnalysisPage(connection)
        self.tuning_page = TuningPage(connection)

        self.pages.addWidget(self.monitoring_page)  # Index 0
        self.pages.addWidget(self.analysis_page)    # Index 1
        self.pages.addWidget(self.tuning_page)      # Index 2

        # Button connections
        self.monitoring_button.clicked.connect(
            lambda: self.pages.setCurrentIndex(0)
        )

        self.analysis_button.clicked.connect(
            lambda: self.pages.setCurrentIndex(1)
        )

        self.tuning_button.clicked.connect(
            lambda: self.pages.setCurrentIndex(2)
        )

        # Combine menu and pages
        main_layout.addLayout(menu_layout)
        main_layout.addWidget(self.pages, 1)
