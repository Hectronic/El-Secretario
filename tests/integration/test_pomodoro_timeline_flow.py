from pathlib import Path
from datetime import datetime, timezone

from PyQt6.QtCore import QDate, QPoint, QSettings, Qt, QTimer
from PyQt6.QtWidgets import QComboBox, QMainWindow, QTabWidget

from src.app.pomodoro.service import PomodoroService
from src.app.scheduling.scheduler import MeetingScheduler
from src.database import DBManager
from src.notebook_database import NotebookDBManager
from src.ui.pomodoro.widget import PomodoroWidget
from src.ui.timeline.widget import TimelineWidget
from src.ui.main_window.productivity import ProductivityCoordinator
from src.ui.main_window.sidebar_sync import SidebarSyncCoordinator
from src.ui.chat.add_context_dialog import AddContextDialog
from src.ui.chat.context_builder import build_chat_context_text, build_chat_session_contexts
from src.ui.welcome.pomodoro_labels import pomodoro_labels
from types import SimpleNamespace


class Clock:
    elapsed = 0.0

    def monotonic(self):
        return self.elapsed

    def now(self):
        return "2026-09-25T09:00:00+00:00"


class Recorder:
    def __init__(self, path):
        self.path = path
        self.is_recording = False

    def start(self):
        self.is_recording = True

    def stop(self):
        self.is_recording = False
        self.path.write_bytes(b"audio-double")
        return str(self.path)

    def get_duration(self, _path):
        return 12


def test_focus_notes_and_timeline_cross_real_sqlite_qt_boundaries(qtbot, tmp_path, monkeypatch):
    db = DBManager(str(tmp_path / "app.sqlite"))
    clock = Clock()
    # Keep note timestamps in the same controlled time domain as the focus
    # session, so date filtering does not depend on the machine's current day.
    monkeypatch.setattr("src.persistence.productivity.now_iso", clock.now)
    service = PomodoroService(db, clock=clock, notify=lambda *_args: (_ for _ in ()).throw(RuntimeError("no tray")))
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "capture.wav"),
                            audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    widget.secondary_group.setChecked(True)
    changed = []
    widget.activity_changed.connect(lambda: changed.append(True))
    widget.title_input.setText("Deep work")
    widget.tags_input.setText("Work")
    widget.start_button.click()
    assert service.state == "running"

    widget.note_title.setText("Outline")
    widget.note_body.setPlainText("Draft the outline")
    widget.save_note_button.click()
    widget.audio_button.click()
    widget.audio_button.click()
    assert widget.audio.active is False
    assert widget._audio_transcription is None

    clock.elapsed = 1500
    service.tick()
    widget.refresh()
    assert service.state == "completed"
    assert "Completed" in widget.time_label.text()
    assert len(changed) == 3
    assert {note["kind"] for note in db.fetch_productivity_notes(service.pomodoro_id)} == {"text", "audio"}

    timeline = TimelineWidget(db)
    qtbot.addWidget(timeline)
    timeline.set_global_filters(None, QDate(2026, 9, 25), "Work")
    assert timeline.list_widget.count() == 3
    sources = []
    timeline.source_requested.connect(lambda kind, source_id: sources.append((kind, source_id)))
    timeline._open_item(timeline.list_widget.item(0))
    assert sources[0][0] in {"pomodoro", "text_note", "audio_note"}
    timeline.set_global_filters(None, QDate(2026, 9, 24), "Work")
    assert timeline.list_widget.count() == 0


def test_timer_first_view_starts_with_valid_default_title_and_collapsed_details(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "timer-first.sqlite"))
    service = PomodoroService(db, clock=Clock())
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "timer-first.wav"),
                            audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    assert widget.secondary_group.isChecked() is False
    assert widget.title_input.isVisibleTo(widget)
    widget.secondary_group.setChecked(True)
    assert widget.title_input.isVisibleTo(widget)
    widget.secondary_group.setChecked(False)
    assert widget.title_input.text() == pomodoro_labels()["quick_focus"]
    widget.start_button.click()
    assert service.state == "running"
    assert db.fetch_active_pomodoro()["title"] == pomodoro_labels()["quick_focus"]


def test_pomodoro_disclosures_use_arrow_buttons_and_keyboard(qtbot, tmp_path):
    from PyQt6.QtWidgets import QToolButton

    db = DBManager(str(tmp_path / "disclosures.sqlite"))
    widget = PomodoroWidget(PomodoroService(db, clock=Clock()), db,
                            recorder=Recorder(tmp_path / "capture.wav"), audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    widget.show()
    for button, content in ((widget.secondary_group, widget.secondary_content),):
        assert isinstance(button, QToolButton)
        assert button.arrowType() == Qt.ArrowType.RightArrow
        assert not content.isVisible()
        button.setFocus()
        qtbot.keyClick(button, Qt.Key.Key_Space)
        assert button.arrowType() == Qt.ArrowType.DownArrow
        assert content.isVisible()
        qtbot.keyClick(button, Qt.Key.Key_Space)
        assert button.arrowType() == Qt.ArrowType.RightArrow
        assert not content.isVisible()
    widget.cleanup()


def test_visible_title_autosaves_and_audio_is_available_from_notes(qtbot, tmp_path):
    from src.ui.pomodoro.note_styles import AUDIO_NOTE_STYLE, AUDIO_RECORDING_STYLE

    db = DBManager(str(tmp_path / "direct-controls.sqlite"))
    service = PomodoroService(db, clock=Clock())
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "voice.wav"), audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    widget.show()
    assert widget.title_input.isVisible()
    assert widget.audio_button.isVisible()
    assert widget.new_note_button.parentWidget() is widget.note_actions
    assert widget.save_note_button.parentWidget() is widget.note_actions
    assert widget.audio_button.parentWidget() is widget.note_actions
    assert widget.audio_button.styleSheet() == AUDIO_NOTE_STYLE
    assert not widget.secondary_group.isChecked()
    widget.start_button.click()
    widget.title_input.setFocus()
    widget.title_input.selectAll()
    qtbot.keyClicks(widget.title_input, "Write report")
    qtbot.waitUntil(lambda: db.fetch_pomodoro(service.pomodoro_id)["title"] == "Write report", timeout=3000)
    widget.audio_button.click()
    assert widget.cancel_audio_button.isVisible()
    assert widget.audio_button.styleSheet() == AUDIO_RECORDING_STYLE
    assert service.state == "running"
    widget.audio_button.click()
    assert not widget.cancel_audio_button.isVisible()
    assert widget.audio_button.styleSheet() == AUDIO_NOTE_STYLE
    assert db.fetch_productivity_notes(service.pomodoro_id)[0]["title"] == "Nota #1"
    assert widget.notes_list.count() == 1
    assert service.state == "running"
    widget.finish_button.click()
    widget.title_input.setFocus()
    widget.title_input.selectAll()
    qtbot.keyClicks(widget.title_input, "Final report")
    qtbot.waitUntil(lambda: db.fetch_pomodoro(service.pomodoro_id)["title"] == "Final report", timeout=3000)
    assert next(event for event in db.fetch_timeline() if event["event_type"] == "pomodoro")["title_snapshot"] == "Final report"
    widget.cleanup()


def test_expanded_pomodoro_options_scroll_without_resizing_window(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "scroll.sqlite"))
    service = PomodoroService(db, clock=Clock())
    window = QMainWindow()
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "capture.wav"), audio_dir=tmp_path / "audio")
    window.setCentralWidget(widget)
    qtbot.addWidget(window)
    window.resize(900, 600)
    window.show()
    qtbot.waitExposed(window)
    original_size = window.size()
    widget.start_button.click()
    widget.secondary_group.click()
    qtbot.waitUntil(lambda: widget.scroll_area.verticalScrollBar().maximum() > 0)
    assert window.size() == original_size
    assert widget.time_label.isVisible()
    assert widget.pause_button.isVisible()
    scrollbar = widget.scroll_area.verticalScrollBar()
    scrollbar.setValue(scrollbar.maximum())
    qtbot.waitUntil(lambda: scrollbar.value() > 0)
    viewport = widget.scroll_area.viewport()
    note_status_pos = widget.note_status.mapTo(viewport, QPoint(0, 0))
    assert 0 <= note_status_pos.y() < viewport.height()
    assert widget.note_status.isVisible()
    assert service.state == "running"
    widget.cleanup()


def test_pomodoro_timer_text_does_not_widen_window_with_large_font(qtbot, tmp_path):
    from PyQt6.QtGui import QFontMetrics

    db = DBManager(str(tmp_path / "large-timer.sqlite"))
    service = PomodoroService(db, clock=Clock())
    window = QMainWindow()
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "capture.wav"), audio_dir=tmp_path / "audio")
    widget.time_label.setStyleSheet("font-size: 100px; font-weight: bold; padding: 18px;")
    window.setCentralWidget(widget)
    qtbot.addWidget(window)
    window.resize(900, 600)
    window.show()
    qtbot.waitExposed(window)
    original_size = window.size()
    widget.start_button.click()
    widget.secondary_group.click()
    qtbot.waitUntil(lambda: widget.scroll_area.verticalScrollBar().maximum() > 0)
    assert window.size() == original_size
    assert window.minimumSizeHint().width() <= original_size.width()
    assert widget.time_label.isVisible() and widget.pause_button.isVisible()
    assert QFontMetrics(widget.time_label.font()).horizontalAdvance(widget.time_label.text()) <= widget.time_label.width() - 36
    window.resize(500, 600)
    qtbot.waitUntil(lambda: QFontMetrics(widget.time_label.font()).horizontalAdvance(widget.time_label.text())
                    <= widget.time_label.width() - 36)
    widget.cleanup()


def test_session_notes_autosave_navigate_edit_and_reopen(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "focus-notes.sqlite"))
    service = PomodoroService(db, clock=Clock())
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "capture.wav"), audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    widget.start_button.click()
    session_id = service.pomodoro_id
    assert widget.notes_list.isVisibleTo(widget)
    widget.note_body.setPlainText("First thought")
    qtbot.waitUntil(lambda: len(db.fetch_productivity_notes(session_id)) == 1, timeout=3000)
    first = db.fetch_productivity_notes(session_id)[0]
    assert first["title"] == "Nota #1"
    widget.new_note_button.click()
    widget.note_body.setPlainText("Second thought")
    widget.save_note_button.click()
    assert db.fetch_productivity_notes(session_id)[1]["title"] == "Nota #2"
    widget.notes_list.setCurrentRow(0)
    assert widget.note_body.toPlainText() == "First thought"
    widget.note_title.setText("Decision")
    widget.note_body.setPlainText("Updated decision")
    widget.notes_list.setCurrentRow(1)
    assert db.fetch_productivity_note(first["id"])["body"] == "Updated decision"
    assert any(event["title_snapshot"] == "Decision" for event in db.fetch_timeline())
    assert db.search_activity_sources("Updated decision")
    assert service.state == "running"
    widget.cleanup()
    reopened = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "other.wav"), audio_dir=tmp_path / "audio")
    qtbot.addWidget(reopened)
    assert [reopened.notes_list.item(i).text() for i in range(reopened.notes_list.count())] == ["Decision", "Nota #2"]
    reopened.notes_list.setCurrentRow(0)
    assert reopened.note_body.toPlainText() == "Updated decision"
    reopened.cleanup()


def test_note_save_failure_keeps_draft_when_switching(qtbot, tmp_path, monkeypatch):
    from src.ui.main_window.tab_lifecycle import TabLifecycleCoordinator

    db = DBManager(str(tmp_path / "note-error.sqlite"))
    service = PomodoroService(db, clock=Clock())
    service.start("Focus", "", 60)
    db.create_productivity_note("text", "Existing", [], body="Saved", pomodoro_id=service.pomodoro_id)
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "capture.wav"), audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    widget.note_body.setPlainText("Unsaved thought")
    monkeypatch.setattr(db, "create_productivity_note", lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("disk full")))
    widget.notes_list.setCurrentRow(0)
    assert widget.note_body.toPlainText() == "Unsaved thought"
    assert "disk full" in widget.note_status.text()
    assert service.state == "running"
    tabs = QTabWidget()
    qtbot.addWidget(tabs)
    tabs.addTab(widget, "Focus")
    window = SimpleNamespace(central_tabs=tabs, _sync_chat_context_section=lambda: None)
    TabLifecycleCoordinator(window).close_tab(0)
    assert tabs.count() == 1
    assert widget.note_body.toPlainText() == "Unsaved thought"
    widget._note_dirty = False
    widget.cleanup()


def test_untitled_audio_note_is_named_without_changing_text_note(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "audio-default.sqlite"))
    service = PomodoroService(db, clock=Clock())
    service.start("Focus", "", 60)
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "voice.wav"), audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    widget.note_body.setPlainText("Written thought")
    widget.save_note_button.click()
    widget.audio_button.click()
    widget.audio_button.click()
    notes = db.fetch_productivity_notes(service.pomodoro_id)
    assert [(note["kind"], note["title"]) for note in notes] == [("text", "Nota #1"), ("audio", "Nota #2")]
    assert widget.note_body.toPlainText() == "Written thought"
    widget.notes_list.setCurrentRow(1)
    assert widget.note_body.isReadOnly()
    widget.note_title.setText("Voice idea")
    widget.save_note_button.click()
    assert db.fetch_productivity_note(notes[1]["id"])["title"] == "Voice idea"
    assert db.fetch_productivity_note(notes[1]["id"])["audio_ref"] == notes[1]["audio_ref"]
    assert any(event["title_snapshot"] == "Voice idea" for event in db.fetch_timeline())
    widget.new_note_button.click()
    assert not widget.note_body.isReadOnly()
    assert service.state == "running"
    widget.cleanup()


def test_timeline_week_and_note_tag_filters(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "week.sqlite"))
    db.create_productivity_note("text", "A", ["Ideas"], body="a",
                                captured_at="2026-09-22T10:00:00+00:00")
    db.create_productivity_note("text", "B", ["Other"], body="b",
                                captured_at="2026-09-30T10:00:00+00:00")
    timeline = TimelineWidget(db)
    qtbot.addWidget(timeline)
    timeline.set_global_filters(QDate(2026, 9, 21), None, "Ideas")
    assert timeline.list_widget.count() == 1
    assert "A" in timeline.list_widget.item(0).text()


def test_activity_timeline_composes_summary_references_with_pomodoros(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "activity.sqlite"))
    db.save_daily_summary("2026-09-25", "Daily content", "Work")
    weekly_id = db.save_weekly_summary("2026-09-27", "Weekly content", "Work")
    now = datetime(2026, 9, 25, 7, 0, tzinfo=timezone.utc)
    db.create_template({
        "title": "Planning meeting", "tags": ["Work"], "timezone": "Europe/Madrid",
        "local_start_time": "10:00", "expected_duration_seconds": 3600,
        "reminder_lead_seconds": 600, "recurrence_kind": "daily",
        "recurrence_payload": {"version": 1}, "starts_on": "2026-09-25", "occurrence_limit": 1,
    }, now=now)
    scheduler = MeetingScheduler(db.meetings, clock=lambda: now)
    occurrence_id = scheduler.materialize(now=now)[0]
    scheduler.start(occurrence_id, now=now)
    service = PomodoroService(db, clock=Clock())
    service.start("Focus item", "Work", 60)
    service.finish()
    timeline = TimelineWidget(db)
    qtbot.addWidget(timeline)
    timeline.set_global_filters(None, None, "Work")
    assert timeline.list_widget.count() == 4
    entries = [timeline.list_widget.item(i) for i in range(timeline.list_widget.count())]
    event_types = [entry.data(Qt.ItemDataRole.UserRole)[0] for entry in entries]
    assert event_types == ["weekly_summary", "daily_summary", "meeting_occurrence", "pomodoro"]
    selected = next(entry for entry in entries if entry.data(Qt.ItemDataRole.UserRole)[0] == "weekly_summary")
    source_id = selected.data(Qt.ItemDataRole.UserRole)[1]
    assert db.fetch_weekly_summary_by_id(source_id)["id"] == weekly_id
    db.save_weekly_summary("2026-09-27", "Updated weekly content", "Work")
    timeline.refresh()
    assert timeline.list_widget.count() == 4


def test_general_activity_search_finds_pomodoro_notes_and_summaries(tmp_path):
    db = DBManager(str(tmp_path / "search-activity.sqlite"))
    service = PomodoroService(db, clock=Clock())
    service.start("Design sprint", "Roadmap", 60)
    db.create_productivity_note("text", "Sprint notes", ["Roadmap"], body="Review milestones",
                                pomodoro_id=service.pomodoro_id, captured_at="2026-09-25T10:00:00+00:00")
    db.save_daily_summary("2026-09-25", "Roadmap delivery recap")
    found = db.search_activity_sources("Roadmap")
    assert {row["event_type"] for row in found} == {"pomodoro", "text_note", "daily_summary"}
    note = next(row for row in found if row["event_type"] == "text_note")
    assert "Review milestones" in note["text"]


def test_local_general_search_finds_existing_record_and_meeting_content(tmp_path):
    db = DBManager(str(tmp_path / "meeting-search.sqlite"))
    db.save("", "stakeholders approved scope", 0, title="Review", recording_notes="Budget confirmed")
    now = datetime(2026, 9, 25, 7, 0, tzinfo=timezone.utc)
    db.create_template({
        "title": "Planning meeting", "tags": ["Roadmap"], "timezone": "Europe/Madrid",
        "local_start_time": "10:00", "expected_duration_seconds": 3600,
        "reminder_lead_seconds": 600, "recurrence_kind": "daily",
        "recurrence_payload": {"version": 1}, "starts_on": "2026-09-25", "occurrence_limit": 1,
    }, now=now)
    MeetingScheduler(db.meetings, clock=lambda: now).materialize(now=now)
    assert any(row["event_type"] == "record" and "stakeholders" in row["text"]
               for row in db.search_activity_sources("stakeholders"))
    assert any(row["event_type"] == "meeting_occurrence"
               for row in db.search_activity_sources("Roadmap"))


def test_explicit_chat_picker_to_sqlite_pomodoro_context(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "chat-pomodoro.sqlite"))
    service = PomodoroService(db, clock=Clock())
    service.start("Design review", "Planning", 60)
    pomodoro_id = service.pomodoro_id
    db.create_productivity_note("text", "Decisions", ["Planning"], body="Approve milestones",
                                pomodoro_id=pomodoro_id, captured_at="2026-09-25T09:15:00+00:00")
    service.finish()
    notebook_db = NotebookDBManager(str(tmp_path / "chat-notebooks.sqlite"))
    dialog = AddContextDialog(db, notebook_db)
    qtbot.addWidget(dialog)
    dialog.tabs.setCurrentWidget(dialog.pomodoro_list)
    dialog.pomodoro_list.setCurrentRow(0)
    dialog.on_accept()
    selected_id = dialog.selected_context["value"]

    class Panel:
        current_week_monday = None
        current_date_filter = None
        def get_active_notebooks(self): return []
        def get_active_tags(self): return []

    class RagDouble:
        def search(self, *_args, **_kwargs): return []

    context = build_chat_context_text(db, notebook_db, RagDouble(), "question", Panel(), set(),
                                      forced_pomodoro_ids={selected_id})
    assert "Design review" in context
    assert "2026-09-25" in context
    assert "Planning" in context
    assert "Approve milestones" in context
    assert {"type": "pomodoro", "value": selected_id} in build_chat_session_contexts(Panel(), set(), {selected_id})


def test_window_coordinator_keeps_timer_after_tab_closes_and_reports_completion(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "window.sqlite"))
    window = QMainWindow()
    qtbot.addWidget(window)
    window.db = db
    window.central_tabs = QTabWidget(window)
    window.setCentralWidget(window.central_tabs)
    window.tag_filter_combo = QComboBox()
    window.tag_filter_combo.addItems(["All", "Work"])
    window.current_week_monday = None
    window.current_date_filter = None
    window.recorder = type("RecorderState", (), {"is_recording": False})()
    statuses = []
    window.handle_status_message = statuses.append
    window.system_tray_manager = None
    coordinator = ProductivityCoordinator(window)
    clock = Clock()
    coordinator.service.clock = clock
    widget = coordinator.open_pomodoro()
    widget.title_input.setText("Window work")
    widget.tags_input.setText("Work")
    widget.start_button.click()
    window.central_tabs.removeTab(window.central_tabs.indexOf(widget))
    widget.cleanup()
    widget.deleteLater()
    clock.elapsed = 1500
    coordinator._tick()

    assert db.fetch_pomodoro(coordinator.service.pomodoro_id)["state"] == "completed"
    assert statuses == ["Pomodoro complete: Window work"]
    window.tag_filter_combo.setCurrentText("Work")
    timeline = coordinator.open_timeline()
    assert timeline.list_widget.count() == 1
    coordinator.cleanup()


def test_interval_sounds_follow_real_timer_signals_and_settings(qtbot, tmp_path, monkeypatch):
    class Alerts:
        def __init__(self, _parent): self.played = []
        def play(self, kind): self.played.append(kind)

    monkeypatch.setattr("src.ui.main_window.productivity.PomodoroAlerts", Alerts)
    db = DBManager(str(tmp_path / "sounds.sqlite"))
    window = QMainWindow()
    qtbot.addWidget(window)
    window.db = db
    window.central_tabs = QTabWidget(window)
    window.setCentralWidget(window.central_tabs)
    window.tag_filter_combo = QComboBox()
    window.tag_filter_combo.addItem("All")
    window.current_week_monday = None
    window.current_date_filter = None
    window.recorder = SimpleNamespace(is_recording=False)
    window.handle_status_message = lambda _message: None
    window.system_tray_manager = None
    coordinator = ProductivityCoordinator(window)
    coordinator.timer.stop()
    coordinator.settings = QSettings(str(tmp_path / "sounds.ini"), QSettings.Format.IniFormat)
    clock = Clock()
    coordinator.service.clock = clock
    coordinator.break_service.clock = clock
    try:
        coordinator.service.start("Focus", [], 1)
        coordinator.service.pause()
        clock.elapsed += 2
        coordinator.timer.timeout.emit()
        assert coordinator.alerts.played == []
        coordinator.service.resume()
        clock.elapsed += 1
        coordinator.timer.timeout.emit()
        coordinator.timer.timeout.emit()
        assert coordinator.alerts.played == ["focus"]
        assert db.fetch_pomodoro(coordinator.service.pomodoro_id)["state"] == "completed"
        for kind in ("short", "long"):
            coordinator.break_service.start(kind, 1)
            clock.elapsed += 1
            coordinator.timer.timeout.emit()
            coordinator.timer.timeout.emit()
        assert coordinator.alerts.played == ["focus", "break", "break"]
        coordinator.settings.setValue("pomodoro/sound_enabled", False)
        coordinator.service.start("Silent", [], 1)
        clock.elapsed += 1
        coordinator.timer.timeout.emit()
        assert coordinator.alerts.played == ["focus", "break", "break"]
        coordinator.settings.setValue("pomodoro/sound_enabled", True)
        coordinator.service.start("Early", [], 60)
        coordinator.service.finish()
        coordinator.timer.timeout.emit()
        coordinator.break_service.start("short", 60)
        coordinator.break_service.finish()
        coordinator.timer.timeout.emit()
        coordinator.break_service.start("long", 60)
        coordinator.break_service.cancel()
        coordinator.timer.timeout.emit()
        assert coordinator.alerts.played == ["focus", "break", "break"]
    finally:
        coordinator.cleanup()


def test_sound_failure_does_not_interrupt_timer_completion(qtbot, tmp_path, monkeypatch):
    class BrokenAlerts:
        def __init__(self, _parent): pass
        def play(self, _kind): raise RuntimeError("no output device")

    monkeypatch.setattr("src.ui.main_window.productivity.PomodoroAlerts", BrokenAlerts)
    db = DBManager(str(tmp_path / "sound-error.sqlite"))
    window = QMainWindow()
    qtbot.addWidget(window)
    window.db = db
    window.central_tabs = QTabWidget(window)
    window.tag_filter_combo = QComboBox()
    window.tag_filter_combo.addItem("All")
    window.recorder = SimpleNamespace(is_recording=False)
    window.handle_status_message = lambda _message: None
    window.system_tray_manager = None
    coordinator = ProductivityCoordinator(window)
    coordinator.timer.stop()
    coordinator.settings = QSettings(str(tmp_path / "sound-error.ini"), QSettings.Format.IniFormat)
    clock = Clock()
    coordinator.service.clock = clock
    coordinator.break_service.clock = clock
    try:
        coordinator.service.start("Focus", [], 1)
        clock.elapsed += 1
        coordinator.timer.timeout.emit()
        assert db.fetch_pomodoro(coordinator.service.pomodoro_id)["state"] == "completed"
        coordinator.break_service.start("short", 1)
        clock.elapsed += 1
        coordinator.timer.timeout.emit()
        assert db.fetch_break(coordinator.break_service.break_id)["state"] == "completed"
    finally:
        coordinator.cleanup()


def test_cancelling_audio_note_does_not_cancel_focus(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "cancel-audio.sqlite"))
    service = PomodoroService(db, clock=Clock())
    widget = PomodoroWidget(service, db, recorder=Recorder(tmp_path / "discard.wav"),
                            audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    widget.secondary_group.setChecked(True)
    widget.title_input.setText("Focus")
    widget.start_button.click()
    widget.audio_button.click()
    assert widget.cancel_audio_button.isEnabled()
    widget.cancel_audio_button.click()

    assert service.state == "running"
    assert db.fetch_productivity_notes(service.pomodoro_id) == []
    assert not (tmp_path / "discard.wav").exists()
    widget.cleanup()


def test_sidebar_sync_updates_open_timeline_with_real_qt_and_sqlite(qtbot, tmp_path):
    db = DBManager(str(tmp_path / "filter-sync.sqlite"))
    db.create_productivity_note("text", "Workday", ["Work"], body="Done",
                                captured_at="2026-09-25T10:00:00+00:00")
    window = QMainWindow()
    qtbot.addWidget(window)
    window.central_tabs = QTabWidget(window)
    window.setCentralWidget(window.central_tabs)
    window.tag_filter_combo = QComboBox()
    window.tag_filter_combo.addItems(["All", "Work"])
    window.current_week_monday = None
    window.current_date_filter = "2026-09-24"
    window.floating_chat_hosts = []
    timeline = TimelineWidget(db)
    window.central_tabs.addTab(timeline, "Timeline")
    coordinator = SidebarSyncCoordinator(window)
    coordinator.sync_active_tabs()
    assert timeline.list_widget.count() == 0
    window.current_date_filter = "2026-09-25"
    window.tag_filter_combo.setCurrentText("Work")
    coordinator.sync_active_tabs()
    assert timeline.list_widget.count() == 1


def test_opt_in_audio_transcription_updates_saved_note(qtbot, tmp_path, monkeypatch):
    db = DBManager(str(tmp_path / "transcription.sqlite"))
    started_paths = []

    class TranscriptionDouble:
        def start(self, path, on_finished, _on_error):
            started_paths.append(path)
            QTimer.singleShot(0, lambda: on_finished({"text": "Spoken idea"}))
            return SimpleNamespace(preflight_error=None)

        def cleanup(self):
            pass

    monkeypatch.setattr("src.ui.notebooks.transcription_runtime.NotebookTranscriptionRuntime", TranscriptionDouble)
    widget = PomodoroWidget(PomodoroService(db, clock=Clock()), db,
                            recorder=Recorder(tmp_path / "voice.wav"), audio_dir=tmp_path / "audio")
    qtbot.addWidget(widget)
    widget.secondary_group.setChecked(True)
    widget.transcribe_audio.setChecked(True)
    widget.audio_button.click()
    widget.audio_button.click()
    event = db.fetch_timeline()[0]
    assert started_paths == [db.fetch_productivity_note(event["source_id"])["audio_ref"]]
    qtbot.waitUntil(lambda: db.fetch_productivity_note(event["source_id"])["transcription"] == "Spoken idea")
    widget.cleanup()


def test_selected_pomodoro_preserves_chat_tag_filters(qtbot, tmp_path):
    from src.ui.context_manager_panel import ContextManagerPanel

    db = DBManager(str(tmp_path / "tag-context.sqlite"))
    notebooks = NotebookDBManager(str(tmp_path / "tag-notebooks.sqlite"))
    selected = db.save_note("Selected operations", "Keep operations context")
    other = db.save_note("Other planning", "Exclude planning record")
    db.update_tags(selected, "Operations")
    db.update_tags(other, "Planning")
    service = PomodoroService(db, clock=Clock())
    service.start("Explicit focus", "Planning", 60)
    panel = ContextManagerPanel(db, notebooks)
    qtbot.addWidget(panel)
    panel.apply_state({"active_global_tags": ["Operations"]})
    context = build_chat_context_text(db, notebooks, None, "question", panel, set(),
                                      forced_pomodoro_ids={service.pomodoro_id})
    assert "Explicit focus" in context
    assert "Keep operations context" in context
    assert "Exclude planning record" not in context
