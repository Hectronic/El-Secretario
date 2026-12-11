from unittest.mock import MagicMock

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QLineEdit, QListWidget, QMainWindow, QTabWidget

from src.database import DBManager
from src.notebook_database import NotebookDBManager
from src.ui.main_window.sidebar_content import SidebarContentCoordinator


class _SidebarWindow(QMainWindow):
    def __init__(self, db, notebook_db):
        super().__init__()
        self.db = db
        self.notebook_db = notebook_db
        self.history_list = QListWidget()
        self.collections_list = QListWidget()
        self.notebooks_list = QListWidget()
        self.sessions_list = QListWidget()
        self.central_tabs = QTabWidget()
        self.tag_filter_combo = QComboBox()
        self.tag_filter_combo.addItem("All")
        self.fav_filter_cb = QCheckBox()
        self.search_input = QLineEdit()
        self.current_week_monday = None
        self.current_date_filter = None
        self.welcome_widget = None
        self.rag = None
        self.open_chat_tab = MagicMock()

    def filter_history_list(self, text):
        self.coordinator.filter_history_list(text)

    def on_favorite_toggled(self, record_id, checked):
        self.coordinator.on_favorite_toggled(record_id, checked)

    def delete_recording(self, record_id):
        self.coordinator.delete_recording(record_id)


def test_sidebar_content_reads_real_record_and_notebook_stores(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "sidebar.sqlite"))
    record_id = db.save("planning.wav", "Transcript", 10.0, "Planning")
    db.update_tags(record_id, "planning")
    notebook_db = NotebookDBManager(str(tmp_path / "notebooks.sqlite"))
    notebook_id = notebook_db.create_notebook("Research")
    notebook_db.add_text_entry(notebook_id, "Persisted notebook entry")
    window = _SidebarWindow(db, notebook_db)
    window.coordinator = SidebarContentCoordinator(window)
    qtbot.addWidget(window)

    window.coordinator.load_history()
    window.coordinator.load_collections()
    window.coordinator.load_notebooks()
    window.coordinator.open_notebook_chat(notebook_id, "Research")

    assert window.history_list.count() == 1
    assert window.collections_list.item(0).text() == "planning"
    assert window.notebooks_list.item(0).text() == "📓 Research"
    window.open_chat_tab.assert_called_once_with(
        initial_contexts=[{"type": "notebook", "value": notebook_id, "label": "Research"}]
    )


def test_sidebar_pomodoro_obeys_filters_and_opens_its_source(qtbot, tmp_path):
    from src.ui.main_window.history_navigation_actions import HistoryNavigationActionsCoordinator

    db = DBManager(str(tmp_path / "focus-sidebar.sqlite"))
    focus = db.create_pomodoro("Focus work", ["Work"], 60, "2026-09-09T10:00:00+00:00")
    db.complete_pomodoro(focus, "2026-09-09T10:01:00+00:00", 60, "completed")
    active = db.create_pomodoro("Focus now", ["Home"], 60, "2026-09-10T10:00:00+00:00")
    window = _SidebarWindow(db, NotebookDBManager(str(tmp_path / "notes.sqlite")))
    window.productivity = MagicMock()
    window.coordinator = SidebarContentCoordinator(window)
    navigation = HistoryNavigationActionsCoordinator(window)
    window.history_list.itemClicked.connect(navigation.on_history_item_clicked)
    qtbot.addWidget(window)
    window.coordinator.load_history()
    assert window.history_list.count() == 2
    completed_item = next(window.history_list.item(i) for i in range(2)
                          if window.history_list.item(i).data(Qt.ItemDataRole.UserRole)["id"] == focus)
    window.history_list.itemClicked.emit(completed_item)
    window.productivity.open_source.assert_called_once_with("pomodoro", focus)
    active_item = next(window.history_list.item(i) for i in range(2)
                       if window.history_list.item(i).data(Qt.ItemDataRole.UserRole)["id"] == active)
    window.history_list.itemClicked.emit(active_item)
    window.productivity.open_pomodoro.assert_called_once()
    window.current_date_filter = "2026-09-09"
    window.tag_filter_combo.addItems(["Work", "Home"])
    window.tag_filter_combo.setCurrentText("Work")
    window.coordinator.load_history()
    assert window.history_list.count() == 1
    assert window.history_list.item(0).data(Qt.ItemDataRole.UserRole)["title"] == "Focus work"
    window.current_week_monday = QDate(2026, 9, 7)
    window.current_date_filter = None
    window.tag_filter_combo.setCurrentText("Home")
    window.coordinator.load_history()
    assert window.history_list.count() == 1
    window.fav_filter_cb.setChecked(True)
    window.coordinator.load_history()
    assert window.history_list.count() == 0


def test_sidebar_orders_recordings_and_pomodoros_by_time(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "focus-order.sqlite"))
    focus = db.create_pomodoro("Earlier focus", [], 60, "2026-09-09T10:00:00+00:00")
    db.complete_pomodoro(focus, "2026-09-09T10:01:00+00:00", 60, "completed")
    record = db.save("later.wav", "Transcript", 1, "Later meeting")
    with db.get_connection() as conn:
        conn.execute("UPDATE records SET created_at=? WHERE id=?", ("2026-09-09 11:00:00", record))
        conn.commit()
    window = _SidebarWindow(db, NotebookDBManager(str(tmp_path / "order-notes.sqlite")))
    window.coordinator = SidebarContentCoordinator(window)
    qtbot.addWidget(window)
    window.coordinator.load_history()
    assert [window.history_list.item(i).data(Qt.ItemDataRole.UserRole)["title"] for i in range(2)] == [
        "Later meeting", "Earlier focus"]
