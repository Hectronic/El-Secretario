from PyQt6.QtCore import QObject, pyqtSignal

from src.ui.queue_management_widget import QueueManagementWidget
from src.ui.summary_queue.view_text import queue_text


class _FakeQueue(QObject):
    queue_changed = pyqtSignal(int, bool)
    task_started = pyqtSignal(dict, int)
    task_finished = pyqtSignal(dict)
    wait_state_changed = pyqtSignal(bool, int, str)
    task_status_update = pyqtSignal(str)
    task_progress = pyqtSignal(int)
    task_failed = pyqtSignal(dict, str)
    task_skipped = pyqtSignal(dict, str)
    history_changed = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self._current = {"type": "summary", "title": "Demo"}
        self._pending = []
        self._history = []

    def get_current_task(self):
        return self._current

    def get_queue_list(self):
        return list(self._pending)

    def get_wait_state(self):
        return False, 0, ""

    def get_session_history(self):
        return list(self._history)

    def get_runtime_stats(self):
        return {
            "running": 1 if self._current else 0,
            "pending": len(self._pending),
            "queued": 3,
            "finished": 2,
            "failed": 1,
            "skipped": 1,
        }

    @property
    def pending_count(self):
        return len(self._pending) + (1 if self._current else 0)

    @property
    def is_running(self):
        return self._current is not None

    def move_task(self, *_args):
        return False

    def remove_task_at(self, *_args):
        return False

    def cancel_current(self):
        self._current = None
        self.queue_changed.emit(self.pending_count, self.is_running)

    def cancel_all(self):
        self._pending = []
        self._current = None
        self.queue_changed.emit(self.pending_count, self.is_running)


def test_queue_widget_shows_live_status_with_empty_pending(qtbot):
    fake_queue = _FakeQueue()
    widget = QueueManagementWidget(fake_queue)
    qtbot.addWidget(widget)

    # Running task is visible even when pending queue is empty.
    assert widget.queue_list.count() == 0
    assert "Demo" in widget.current_task_label.text()

    # Live status/progress are shown via queue signals.
    fake_queue.task_status_update.emit("Transcribing...")
    assert "Transcribing..." in widget.live_status_label.text()

    fake_queue.task_progress.emit(42)
    assert widget.live_progress.value() == 42
    assert widget.live_progress.format() == "42%"


def test_queue_widget_renders_session_history(qtbot):
    fake_queue = _FakeQueue()
    fake_queue._history = [
        {
            "time": "12:00:00",
            "event": "finished",
            "task": {"type": "summary", "title": "Demo"},
            "message": "",
        }
    ]
    widget = QueueManagementWidget(fake_queue)
    qtbot.addWidget(widget)

    assert widget.history_list.count() == 1
    assert queue_text("Finished") in widget.history_list.item(0).text()
    assert "Demo" in widget.history_list.item(0).text()


def test_queue_widget_renders_skipped_history_entry(qtbot):
    fake_queue = _FakeQueue()
    fake_queue._history = [
        {
            "time": "12:05:00",
            "event": "skipped",
            "task": {"type": "transcription", "title": "Broken recording"},
            "message": "Transcription subprocess timed out.",
        }
    ]
    widget = QueueManagementWidget(fake_queue)
    qtbot.addWidget(widget)

    assert widget.history_list.count() == 1
    assert any(label in widget.history_list.item(0).text() for label in ("Skipped", "Omitida"))
    assert "Broken recording" in widget.history_list.item(0).text()
    assert "timed out" in widget.history_list.item(0).text()


def test_queue_widget_shows_runtime_metrics(qtbot):
    fake_queue = _FakeQueue()
    widget = QueueManagementWidget(fake_queue)
    qtbot.addWidget(widget)

    text = widget.metrics_label.text()
    assert f"{queue_text('Waiting')}: 0" in text
    assert f"{queue_text('Completed')}: 2" in text
    assert f"{queue_text('Failed')}: 1" in text
    assert f"{queue_text('Skipped')}: 1" in text


def test_queue_selection_tracks_same_task_when_pending_order_changes(qtbot):
    queue = _FakeQueue()
    queue._pending = [{"type": "summary", "record_id": 1, "title": "First"},
                      {"type": "summary", "record_id": 2, "title": "Second"}]
    widget = QueueManagementWidget(queue)
    qtbot.addWidget(widget)
    widget.queue_list.setCurrentRow(1)
    queue._pending.insert(0, {"type": "summary", "record_id": 3, "title": "New"})
    queue.queue_changed.emit(queue.pending_count, True)
    assert "Second" in widget.queue_list.currentItem().text()
    assert widget.remove_btn.isEnabled()


def test_history_filter_shows_problems_without_hiding_details(qtbot):
    queue = _FakeQueue()
    queue._history = [
        {"time": "10:01", "event": "trace", "task": {"type": "summary", "title": "A"}, "message": "technical trace"},
        {"time": "10:02", "event": "failed", "task": {"type": "summary", "title": "B"}, "message": "provider unavailable"},
        {"time": "10:03", "event": "finished", "task": {"type": "summary", "title": "C"}, "message": ""},
    ]
    widget = QueueManagementWidget(queue)
    qtbot.addWidget(widget)
    assert widget.history_list.count() == 2
    widget.history_filter.setCurrentIndex(widget.history_filter.findData("problems"))
    assert widget.history_list.count() == 1
    widget.history_list.setCurrentRow(0)
    assert "provider unavailable" in widget.history_details.toPlainText()
    widget.history_filter.setCurrentIndex(widget.history_filter.findData("all"))
    assert widget.history_list.count() == 3


def test_pending_controls_reflect_current_selection(qtbot):
    queue = _FakeQueue()
    queue._pending = [{"type": "summary", "record_id": 1, "title": "First"},
                      {"type": "summary", "record_id": 2, "title": "Second"}]
    widget = QueueManagementWidget(queue)
    qtbot.addWidget(widget)
    assert not widget.remove_btn.isEnabled()
    widget.queue_list.setCurrentRow(0)
    assert widget.remove_btn.isEnabled() and not widget.move_up_btn.isEnabled()
    assert widget.move_down_btn.isEnabled()
    widget.queue_list.setCurrentRow(1)
    assert widget.move_up_btn.isEnabled() and not widget.move_down_btn.isEnabled()


def test_current_transcription_details_and_unknown_progress_are_visible(qtbot):
    queue = _FakeQueue()
    queue._current = {"type": "transcription", "record_id": 1, "title": "Call", "model_size": "small", "diarization": True}
    widget = QueueManagementWidget(queue)
    qtbot.addWidget(widget)
    assert "small" in widget.current_details_label.text()
    assert queue_text("requested") in widget.current_details_label.text()
    assert widget.live_progress.minimum() == widget.live_progress.maximum() == 0


def test_empty_history_explains_current_filter(qtbot):
    widget = QueueManagementWidget(_FakeQueue())
    qtbot.addWidget(widget)
    assert not widget.history_empty_label.isHidden()
    assert widget.history_list.count() == 0


def test_stop_current_control_is_adjacent_to_current_task(qtbot):
    widget = QueueManagementWidget(_FakeQueue())
    qtbot.addWidget(widget)
    assert widget.stop_current_btn.parentWidget() is widget.open_current_record_btn.parentWidget()
