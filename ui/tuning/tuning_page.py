from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QGridLayout, QLabel, QMessageBox, QPushButton,
    QPlainTextEdit, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from database.analysis import DatabaseAnalyzer
from tuning.query_analyzer import QueryAnalyzer
from tuning.query_optimizer import QueryOptimizer
from tuning.validator import OptimizationValidator


class TuningPage(QWidget):
    def __init__(self, connection):
        super().__init__()
        self.analyzer = QueryAnalyzer(connection)
        self.optimizer = QueryOptimizer(connection)
        self.validator = OptimizationValidator(connection, self.analyzer)
        self.last_execution = self.last_plan = None
        self.suggested_sql = ""
        self._build_ui()
        self._load_example_query()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 28)
        layout.setSpacing(12)
        title = QLabel("SQL TUNING")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        layout.addWidget(QLabel("SQL QUERY"))
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("Enter a SELECT query...")
        self.editor.textChanged.connect(self._clear_query_state)
        self.editor.setMinimumHeight(130)
        layout.addWidget(self.editor)
        buttons = QGridLayout()
        for column, text, slot in (
            (0, "Execute Query", self.execute_query),
            (1, "Analyze", self.analyze_query),
            (2, "Tune", self.tune_query),
            (3, "Test Optimization", self.test_optimization),
        ):
            button = QPushButton(text)
            button.setObjectName("actionButton")
            button.clicked.connect(slot)
            buttons.addWidget(button, 0, column)
            if text == "Test Optimization":
                self.test_button = button
                self.test_button.setEnabled(False)
        layout.addLayout(buttons)
        self.execution_label = QLabel()
        self.execution_label.setObjectName("resultLabel")
        layout.addWidget(self.execution_label)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output)
        self.results = QTableWidget(0, 0)
        self.results.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.results, 1)
        self.setStyleSheet("""
            QWidget { background: #f7f9fc; color: #172033; font-size: 13px; }
            QLabel#pageTitle { font-size: 22px; font-weight: 700; }
            QLabel#resultLabel { color: #2563eb; font-weight: 600; }
            QPlainTextEdit, QTableWidget { background: white; border: 1px solid #e4e9f0; }
            QPushButton#actionButton { background: #2563eb; color: white; border: none;
                border-radius: 5px; padding: 8px 14px; font-weight: 600; }
        """)

    def _query(self):
        return self.editor.toPlainText()

    def _load_example_query(self):
        try:
            self.editor.setPlainText(self.analyzer.example_query())
            self.execution_label.setText(
                "Example query loaded from the selected database."
            )
        except Exception as error:
            self.execution_label.setText(f"Could not load database tables: {error}")

    def _clear_query_state(self):
        self.last_execution = None
        self.last_plan = None
        self.suggested_sql = ""
        if hasattr(self, "test_button"):
            self.test_button.setEnabled(False)

    def execute_query(self):
        try:
            self.last_execution = self.analyzer.execute(self._query())
            self.execution_label.setText(
                f"Execution time: {self.last_execution['execution_time']:.2f} sec    "
                f"Rows returned: {self.last_execution['row_count']}"
            )
            self._show_rows(self.last_execution["rows"])
        except Exception as error:
            self._show_error(error)

    def analyze_query(self):
        try:
            self.last_plan = self.analyzer.explain(self._query())
            lines = ["EXPLAIN ANALYZE", "EXECUTION PLAN",
                     f"Rows examined: {self.last_plan['rows_examined']:,}", ""]
            for row in self.last_plan["plan"]:
                lines.append(
                    f"Table: {row.get('table', 'N/A')}    "
                    f"Access type: {row.get('type', 'N/A')}    "
                    f"Rows: {row.get('rows', 'N/A')}    "
                    f"Key: {row.get('key') or 'None'}"
                )
            if self.last_plan["full_scan"]:
                lines.append("\n⚠ Full table scan detected.")
            self.output.setPlainText("\n".join(lines))
        except Exception as error:
            self._show_error(error)

    def tune_query(self):
        try:
            if not self.last_execution:
                self.last_execution = self.analyzer.execute(self._query())
            if not self.last_plan:
                self.last_plan = self.analyzer.explain(self._query())
            schema = DatabaseAnalyzer(self.analyzer.connection).analyze()
            schema_text = "\n".join(
                f"{table['name']}: " + ", ".join(
                    column["name"] for column in table["columns"]
                )
                for table in schema["schema"]
            )
            result = self.optimizer.suggest(
                self._query(), schema_text, schema["indexes_count"],
                self.last_plan["plan"], self.last_execution["execution_time"],
            )
            self.suggested_sql = result["suggested_sql"]
            self.test_button.setEnabled(bool(self.suggested_sql))
            self.output.setPlainText(
                f"ANALYSIS\n"
                f"Problem: {result['problem']}\n\n"
                f"Recommendation: {result['recommendation']}\n\n"
                f"Suggested SQL:\n{result['suggested_sql'] or 'N/A'}\n\n"
                f"Explanation: {result['explanation']}"
            )
            if not self.suggested_sql:
                self.output.append(
                    "\n\nNo executable optimization was suggested. "
                    "Test Optimization is not required for this query."
                )
        except Exception as error:
            self._show_error(error)

    def test_optimization(self):
        try:
            if not self.suggested_sql:
                self.output.setPlainText(
                    "No optimization SQL is available for this query.\n"
                    "The current execution plan does not justify a test index."
                )
                return
            result = self.validator.test(self._query(), self.suggested_sql)
            self.output.setPlainText(
                f"BEFORE\nExecution time: {result['before']['execution_time']:.2f} sec\n\n"
                f"AFTER\nExecution time: {result['after']['execution_time']:.2f} sec\n\n"
                f"Performance improvement: {result['improvement']:.1f}%\n"
                f"Result equivalence: {'✓ YES' if result['equivalent'] else '✗ NO'}\n"
                f"Optimization: {'SUCCESSFUL' if result['successful'] else 'NOT BENEFICIAL'}"
            )
        except Exception as error:
            self._show_error(error)

    def _show_rows(self, rows):
        self.results.clear()
        self.results.setColumnCount(len(rows[0]) if rows else 0)
        self.results.setRowCount(len(rows))
        if not rows:
            return
        self.results.setHorizontalHeaderLabels(list(rows[0].keys()))
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row.values()):
                self.results.setItem(row_index, column_index,
                                     QTableWidgetItem(str(value)))
        self.results.resizeColumnsToContents()

    def _show_error(self, error):
        self.output.setPlainText(f"Error: {error}")
        QMessageBox.warning(self, "Tuning error", str(error))
