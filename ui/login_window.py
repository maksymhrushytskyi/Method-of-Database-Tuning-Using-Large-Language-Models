
from PySide6.QtWidgets import (
    QWidget,
    QPushButton,
    QLabel,
    QVBoxLayout,
    QLineEdit,
    QMessageBox,
)

from database.connection import connect_to_database


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("A new Database Connection")
        self.resize(600, 400)

        # Layout
        layout = QVBoxLayout(self)

        # Повідомлення
        self.it_clicked = QLabel(
            "To connect database enter this data"
        )
        layout.addWidget(self.it_clicked)

        # Host
        self.host_label = QLabel("Host:")
        layout.addWidget(self.host_label)

        self.host = QLineEdit()
        self.host.setPlaceholderText("Enter your localhost")
        layout.addWidget(self.host)

        # Port
        self.port_label = QLabel("Port:")
        layout.addWidget(self.port_label)

        self.port = QLineEdit()
        self.port.setPlaceholderText("Enter your 3306")
        layout.addWidget(self.port)

        # User
        self.user_label = QLabel("User:")
        layout.addWidget(self.user_label)

        self.user = QLineEdit()
        self.user.setPlaceholderText("Enter your username")
        layout.addWidget(self.user)

        # Password
        self.password_label = QLabel("Password:")
        layout.addWidget(self.password_label)

        self.password = QLineEdit()
        self.password.setPlaceholderText("Enter your password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.password)

        # Database
        self.database_label = QLabel("Database:")
        layout.addWidget(self.database_label)

        self.database = QLineEdit()
        self.database.setPlaceholderText("Enter your database")
        layout.addWidget(self.database)

        # Connect button
        self.enter_button = QPushButton("Connect")
        layout.addWidget(self.enter_button)

        # Button event
        self.enter_button.clicked.connect(self.see_click)

    def see_click(self):
        host_value = self.host.text().strip()
        user_value = self.user.text().strip()
        password_value = self.password.text()
        database_value = self.database.text().strip()

        try:
            port_value = int(self.port.text())
        except ValueError:
            QMessageBox.warning(
                self,
                "Invalid port",
                "Port must be a number, for example 3306."
            )
            return

        connection = connect_to_database(
            host_value,
            port_value,
            user_value,
            password_value,
            database_value,
        )

        if connection:
            self.it_clicked.setText("Connection successful!")

            from ui.main_window import MainWindow

            self.main_window = MainWindow(connection)
            self.main_window.show()
            self.hide()

        else:
            self.it_clicked.setText("Connection failed!")
            QMessageBox.warning(
                self,
                "Connection failed",
                "Could not connect to the database. Check your details."
            )
