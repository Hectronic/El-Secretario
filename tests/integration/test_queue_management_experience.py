"""Queue view contracts across real Qt signals and temporary SQLite."""
import threading

from PyQt6.QtCore import QThread, pyqtSignal

from src.database import DBManager
from src.ui.queue_management_widget import QueueManagementWidget
from src.ui.summary_queue.manager import SummaryTaskQueueManager


class ControlledTranscriber(QThread):
    finished = pyqtSignal(dict)
    progress = pyqtSignal(int)
    status_update = pyqtSignal(str)
    error = pyqtSignal(str)
    release = threading.Event()

    def __init__(self, audio_path, **kwargs):
        super().__init__()
        self.kwargs = kwargs

    def run(self):
        self.status_update.emit("Decoding audio")
        self.progress.emit(42)
        self.release.wait(5)
        self.finished.emit({"text": "Recognized", "model_name": "base", "is_diarized": False})


def test_view_reopens_with_live_progress_and_keeps_selected_pending_task(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr("src.ui.summary_queue.worker_runtime.TranscriberThread", ControlledTranscriber)
    monkeypatch.setattr("src.app.summary_queue.workers.read_audio_duration_seconds", lambda _: 1.0)
    ControlledTranscriber.release.clear()
    db = DBManager(str(tmp_path / "queue.sqlite"))
    records = [db.save(f"{n}.wav", "", 1.0, f"Recording {n}") for n in range(3)]
    queue = SummaryTaskQueueManager(persistence=db)
    try:
        assert queue.enqueue_transcription(records[0], str(tmp_path / "0.wav"), title="First", source="batch_process")
        qtbot.waitUntil(lambda: queue.get_live_state()["progress"] == 42, timeout=5000)
        assert queue.enqueue_transcription(records[1], str(tmp_path / "1.wav"), title="Second", source="batch_process")
        assert queue.enqueue_transcription(records[2], str(tmp_path / "2.wav"), title="Third", source="batch_process")
        view = QueueManagementWidget(queue)
        qtbot.addWidget(view)
        assert view.live_progress.value() == 42
        assert "Decoding audio" in view.live_status_label.text()
        view.queue_list.setCurrentRow(1)
        assert "Third" in view.queue_list.currentItem().text()
        assert queue.move_task(1, 0)
        assert "Third" in view.queue_list.currentItem().text()
        assert [job["record_id"] for job in db.load_queue_jobs()] == [records[2], records[1]]
        view.remove_btn.click()
        assert [job["record_id"] for job in db.load_queue_jobs()] == [records[1]]
        assert queue.get_current_task()["record_id"] == records[0]
    finally:
        ControlledTranscriber.release.set()
        qtbot.waitUntil(lambda: not queue.is_running, timeout=10000)
        queue.cancel_all()


def test_selected_task_can_open_its_source_record(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "queue-navigation.sqlite"))
    record = db.save("meeting.wav", "Transcript", 1, "Meeting")
    db.save_queue_jobs([{"type": "summary", "record_id": record, "title": "Meeting", "text": "Transcript"}])
    queue = SummaryTaskQueueManager(persistence=db)
    view = QueueManagementWidget(queue)
    qtbot.addWidget(view)
    opened = []
    view.open_recording_requested.connect(opened.append)
    view.queue_list.setCurrentRow(0)
    view.open_pending_record_btn.click()
    assert opened == [record]


def test_queue_view_fits_compact_window(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "queue-layout.sqlite"))
    queue = SummaryTaskQueueManager(persistence=db)
    view = QueueManagementWidget(queue)
    qtbot.addWidget(view)
    view.resize(680, 540)
    view.show()
    qtbot.waitExposed(view)
    assert view.width() == 680 and view.height() == 540
    assert view.scroll_area.widgetResizable()


def test_restored_pending_tasks_can_be_started_without_new_submission(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr("src.ui.summary_queue.worker_runtime.TranscriberThread", ControlledTranscriber)
    monkeypatch.setattr("src.app.summary_queue.workers.read_audio_duration_seconds", lambda _: 1.0)
    ControlledTranscriber.release.set()
    db = DBManager(str(tmp_path / "restored.sqlite"))
    record = db.save("meeting.wav", "", 1, "Meeting")
    db.save_queue_jobs([{"type": "transcription", "record_id": record, "audio_path": str(tmp_path / "meeting.wav"),
                         "model_size": "base", "language": None, "diarization": False,
                         "title": "Meeting", "source": "batch_process"}])
    queue = SummaryTaskQueueManager(persistence=db)
    view = QueueManagementWidget(queue)
    qtbot.addWidget(view)
    assert view.start_pending_btn.isEnabled()
    view.start_pending_btn.click()
    qtbot.waitUntil(lambda: db.fetch_record(record)["transcription"] == "Recognized", timeout=10000)
    qtbot.waitUntil(lambda: not queue.is_running, timeout=10000)
    assert db.load_queue_jobs() == []
    assert not view.start_pending_btn.isEnabled()


def test_restored_queue_continues_after_worker_construction_fails(qtbot, tmp_path, monkeypatch):
    from src.ui.summary_queue import worker_runtime

    original_build = worker_runtime.build_queue_worker
    attempts = []

    def fail_first(task, **kwargs):
        attempts.append(task["record_id"])
        if len(attempts) == 1:
            raise RuntimeError("worker unavailable")
        return original_build(task, **kwargs)

    monkeypatch.setattr(worker_runtime, "build_queue_worker", fail_first)
    monkeypatch.setattr(worker_runtime, "TranscriberThread", ControlledTranscriber)
    monkeypatch.setattr("src.app.summary_queue.workers.read_audio_duration_seconds", lambda _: 1.0)
    ControlledTranscriber.release.set()
    db = DBManager(str(tmp_path / "startup-failure.sqlite"))
    records = [db.save(f"{n}.wav", "", 1, f"Recording {n}") for n in range(2)]
    db.save_queue_jobs([
        {"type": "transcription", "record_id": record, "audio_path": str(tmp_path / f"{n}.wav"),
         "model_size": "base", "language": None, "diarization": False, "title": f"Recording {n}",
         "source": "batch_process"}
        for n, record in enumerate(records)
    ])
    queue = SummaryTaskQueueManager(persistence=db)
    view = QueueManagementWidget(queue)
    qtbot.addWidget(view)
    failures = []
    queue.task_failed.connect(lambda task, message: failures.append((task["record_id"], message)))
    view.start_pending_btn.click()
    qtbot.waitUntil(lambda: db.fetch_record(records[1])["transcription"] == "Recognized", timeout=10000)
    qtbot.waitUntil(lambda: queue.get_current_task() is None and not queue.is_running, timeout=10000)
    assert attempts == records
    assert failures == [(records[0], "worker unavailable")]
    assert db.load_queue_jobs() == []
    assert any(entry["event"] == "failed" and entry["task"]["record_id"] == records[0]
               for entry in queue.get_session_history())


def test_latest_trace_refreshes_view_after_session_history_reaches_limit(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "history.sqlite"))
    queue = SummaryTaskQueueManager(persistence=db)
    task = {"type": "summary", "record_id": 1, "title": "Meeting"}
    queue._current_task = task
    for index in range(300):
        queue._append_history("trace", task, f"old {index}")
    view = QueueManagementWidget(queue)
    qtbot.addWidget(view)
    view.history_filter.setCurrentIndex(view.history_filter.findData("all"))
    queue._on_worker_status_update("latest diagnostic")
    assert "latest diagnostic" in view.history_list.item(0).text()
    queue._current_task = None


def test_queue_tab_navigation_uses_existing_main_window_recording_action(qtbot, tmp_path):
    from types import SimpleNamespace
    from PyQt6.QtWidgets import QTabWidget
    from src.ui.main_window.summary_queue_status import SummaryQueueStatusCoordinator

    db = DBManager(str(tmp_path / "navigation.sqlite"))
    record = db.save("meeting.wav", "Transcript", 1, "Meeting")
    db.save_queue_jobs([{"type": "summary", "record_id": record, "title": "Meeting", "text": "Transcript"}])
    queue = SummaryTaskQueueManager(persistence=db)
    tabs = QTabWidget()
    qtbot.addWidget(tabs)
    opened = []
    window = SimpleNamespace(central_tabs=tabs, summary_task_queue=queue, open_recording_tab=opened.append)
    SummaryQueueStatusCoordinator(window).open_queue_manager_tab()
    view = tabs.currentWidget()
    view.queue_list.setCurrentRow(0)
    view.open_pending_record_btn.click()
    assert opened == [record]
