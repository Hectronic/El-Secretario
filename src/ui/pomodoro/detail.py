"""A reusable tab for a completed focus session and its saved notes."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget


class PomodoroDetailWidget(QWidget):
    note_requested = pyqtSignal(str, int)
    delete_requested = pyqtSignal(int)

    def __init__(self, db, pomodoro_id, parent=None):
        super().__init__(parent)
        self.db = db
        self.pomodoro_id = int(pomodoro_id)
        layout = QVBoxLayout(self)
        self.title_label = QLabel()
        self.title_label.setWordWrap(True)
        self.title_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(self.title_label)
        self.details_label = QLabel()
        self.details_label.setWordWrap(True)
        layout.addWidget(self.details_label)
        layout.addWidget(QLabel("Notes"))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.note_content = QWidget()
        self.notes_layout = QVBoxLayout(self.note_content)
        scroll.setWidget(self.note_content)
        layout.addWidget(scroll, 1)
        delete = QPushButton("Delete Pomodoro")
        delete.clicked.connect(lambda: self.delete_requested.emit(self.pomodoro_id))
        layout.addWidget(delete)
        self.refresh()

    def refresh(self):
        session = self.db.fetch_pomodoro(self.pomodoro_id)
        if not session:
            return
        self.title_label.setText(session["title"])
        self.details_label.setText(f"{session['state']} · {int(session['elapsed_seconds'])} seconds focused")
        while self.notes_layout.count():
            item = self.notes_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for note in self.db.fetch_productivity_notes(self.pomodoro_id):
            button = QPushButton(f"{note['kind']}: {note['title']}")
            button.clicked.connect(lambda _checked=False, kind=note["kind"], note_id=note["id"]:
                                   self.note_requested.emit(f"{kind}_note", note_id))
            self.notes_layout.addWidget(button)
        self.notes_layout.addStretch()
