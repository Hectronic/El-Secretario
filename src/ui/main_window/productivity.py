"""Main-window ownership of the focus timer and activity navigation."""

from __future__ import annotations

import logging
from pathlib import Path

from PyQt6.QtCore import QSettings, QTimer, QUrl
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QTextEdit, QVBoxLayout

from src.app.pomodoro.service import PomodoroService
from src.app.pomodoro.breaks import BreakService
from src.app.scheduling.scheduler import MeetingScheduler
from src.ui.meetings.reminder_dialog import MeetingReminderDialog
from src.ui.meetings.scheduler_runtime import MeetingSchedulerRuntime
from src.ui.meetings.widget import RecurringMeetingsWidget
from src.ui.pomodoro.widget import PomodoroWidget
from src.ui.pomodoro.detail import PomodoroDetailWidget
from src.ui.pomodoro.alerts import PomodoroAlerts
from src.ui.timeline.widget import TimelineWidget
from src.ui.recording_in_progress_widget import RecordingInProgressWidget
from src.ui.welcome.pomodoro_labels import pomodoro_labels


class ProductivityCoordinator:
    def __init__(self, window):
        self.window = window
        self.settings = QSettings("Hectronic", "Secretario")
        self.alerts = PomodoroAlerts(window)
        self.service = PomodoroService(window.db, notify=self._notify)
        self.break_service = BreakService(window.db)
        self.meeting_scheduler = MeetingScheduler(window.db.meetings)
        self._meeting_reminder_dialogs = {}
        self.timer = QTimer(window)
        self.timer.timeout.connect(self._tick)
        self.timer.start(250)
        self.refresh_welcome_pomodoro()
        self.meeting_runtime = MeetingSchedulerRuntime(self.meeting_scheduler, window)
        self.meeting_runtime.reminder_due.connect(self._show_meeting_reminder)
        self.meeting_runtime.catch_up_available.connect(
            lambda item: self._show_meeting_reminder(item, missed_count=item.get("missed_count", 1))
        )
        self.meeting_runtime.scheduler_error.connect(
            lambda message: logging.error("Recurring meeting scheduler tick failed: %s", message)
        )
        self.meeting_runtime.start()
        if self.service.recovery_required:
            QTimer.singleShot(0, self._offer_recovery)
        if self.break_service.recovery_required:
            QTimer.singleShot(0, self._offer_break_recovery)

    def _notify(self, title, message):
        self.window.handle_status_message(f"{title}: {message}")
        if self.settings.value("pomodoro/tray_notifications", True, type=bool):
            manager = getattr(self.window, "system_tray_manager", None)
            if manager:
                manager.show_message(title, message)

    def _offer_recovery(self):
        if not self.service.recovery_required:
            return
        box = QMessageBox(self.window)
        box.setWindowTitle("Interrupted Pomodoro")
        box.setText(f"'{self.service.title}' was active when El Secretario last closed. What would you like to do?")
        complete = box.addButton("Complete", QMessageBox.ButtonRole.AcceptRole)
        resume = box.addButton("Resume paused", QMessageBox.ButtonRole.ActionRole)
        discard = box.addButton("Discard", QMessageBox.ButtonRole.DestructiveRole)
        box.exec()
        choice = "complete" if box.clickedButton() is complete else "resume" if box.clickedButton() is resume else "discard"
        self.service.confirm_recovery(choice)
        self.refresh_views()

    def _tick(self):
        focus_finished = False
        if not self.service.recovery_required and self.service.tick():
            focus_finished = True
            self._play_interval_sound("focus")
            self.refresh_views()
        if not self.break_service.recovery_required and self.break_service.tick():
            self._play_interval_sound("break")
            self._notify("Break complete", "Time to return to focus")
            self.refresh_views()
        for index in range(self.window.central_tabs.count()):
            widget = self.window.central_tabs.widget(index)
            if isinstance(widget, PomodoroWidget):
                widget.refresh()
        manager = getattr(self.window, "system_tray_manager", None)
        if manager is not None:
            if self.service.state in ("running", "paused") and not self.service.recovery_required:
                manager.set_focus_status(
                    self.service.title,
                    self.service.remaining_seconds,
                    paused=self.service.state == "paused",
                )
            elif focus_finished:
                manager.refresh_menu()

        self.refresh_welcome_pomodoro()

    def _play_interval_sound(self, kind):
        if not self.settings.value("pomodoro/sound_enabled", True, type=bool):
            return
        try:
            self.alerts.play(kind)
        except Exception:
            logging.exception("Pomodoro completion sound failed")

    def refresh_welcome_pomodoro(self):
        welcome = getattr(self.window, "welcome_widget", None)
        if welcome is None:
            return
        active_break = self.break_service.state in ("running", "paused")
        if active_break:
            welcome.set_pomodoro_state(self.break_service.state, self.break_service.remaining_seconds, "Break")
        else:
            welcome.set_pomodoro_state(self.service.state, self.service.remaining_seconds, self.service.title)

    def open_pomodoro_from_welcome(self):
        widget = self.open_pomodoro()
        break_active = self.break_service.state in ("running", "paused")
        if break_active:
            widget.secondary_group.setChecked(True)
        if self.service.state not in ("running", "paused") and not break_active:
            try:
                minutes = int(self.settings.value("pomodoro/focus_minutes", 25))
                if not 1 <= minutes <= 240:
                    raise ValueError("Focus duration must be between 1 and 240 minutes")
                title = pomodoro_labels()["quick_focus"]
                widget.title_input.setText(title)
                widget.tags_input.clear()
                self.service.start(title, "", minutes * 60)
                widget.status_label.setText("Focus started")
                widget.activity_changed.emit()
                widget.refresh()
            except Exception as error:
                self.window.handle_status_message(f"Pomodoro start failed: {error}")
                widget.status_label.setText(f"Start failed: {error}")
        self.refresh_views()
        self.refresh_welcome_pomodoro()
        return widget

    def refresh_views(self):
        self.refresh_welcome_pomodoro()
        reload_sidebar = getattr(self.window, "request_sidebar_reload", None)
        if callable(reload_sidebar):
            reload_sidebar(include_history=True)
        refresh_tags = getattr(self.window, "refresh_tag_filter", None)
        if callable(refresh_tags):
            refresh_tags()
        for index in range(self.window.central_tabs.count()):
            widget = self.window.central_tabs.widget(index)
            if isinstance(widget, TimelineWidget):
                widget.refresh()
            elif isinstance(widget, PomodoroWidget):
                widget.refresh()
            elif isinstance(widget, PomodoroDetailWidget):
                widget.refresh()
            elif isinstance(widget, RecurringMeetingsWidget):
                widget.refresh()
        manager = getattr(self.window, "system_tray_manager", None)
        if manager:
            manager.refresh_menu()

    def _tick_meetings(self):
        self.meeting_runtime.poll()

    def _show_meeting_reminder(self, occurrence, *, missed_count=0):
        occurrence_id = int(occurrence["id"])
        existing = self._meeting_reminder_dialogs.get(occurrence_id)
        if existing is not None:
            existing.raise_()
            existing.activateWindow()
            return
        dialog = MeetingReminderDialog(occurrence, missed_count=missed_count, parent=self.window)
        dialog.start_requested.connect(self.start_meeting_occurrence)
        dialog.snooze_requested.connect(self._snooze_meeting_occurrence)
        dialog.dismiss_requested.connect(self._dismiss_meeting_occurrence)
        dialog.details_requested.connect(self.open_meeting_details)
        dialog.finished.connect(lambda _result, oid=occurrence_id: self._meeting_reminder_dialogs.pop(oid, None))
        self._meeting_reminder_dialogs[occurrence_id] = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        if missed_count:
            self.window.handle_status_message(f"{missed_count} recurring meeting(s) were missed.")
        else:
            self.window.handle_status_message(f"Meeting reminder: {occurrence['title']}")
            manager = getattr(self.window, "system_tray_manager", None)
            if manager:
                manager.show_message("Meeting reminder", occurrence["title"])
        manager = getattr(self.window, "system_tray_manager", None)
        if manager:
            manager.refresh_menu()

    def open_meetings(self):
        for index in range(self.window.central_tabs.count()):
            widget = self.window.central_tabs.widget(index)
            if isinstance(widget, RecurringMeetingsWidget):
                self.window.central_tabs.setCurrentIndex(index)
                widget.refresh()
                return widget
        widget = RecurringMeetingsWidget(self.window.db.meetings, self.meeting_scheduler, parent=self.window)
        widget.start_requested.connect(self.start_meeting_occurrence)
        widget.details_requested.connect(self.open_meeting_details)
        index = self.window.central_tabs.addTab(widget, "Recurring Meetings")
        self.window.central_tabs.setCurrentIndex(index)
        return widget

    def open_meeting_details(self, occurrence_id):
        occurrence = self.window.db.meetings.get_occurrence(int(occurrence_id))
        if not occurrence:
            return
        widget = self.open_meetings()
        widget.select_occurrence(int(occurrence_id))

    def start_meeting_occurrence(self, occurrence_id):
        occurrence = self.window.db.meetings.get_occurrence(int(occurrence_id))
        if not occurrence:
            return None
        if occurrence["recording_id"]:
            widget = self.window.open_recording_tab(int(occurrence["recording_id"]))
            self._close_meeting_reminder(int(occurrence_id))
            return widget
        from src.ui.recording_in_progress_widget import RecordingInProgressWidget
        for index in range(self.window.central_tabs.count()):
            active = self.window.central_tabs.widget(index)
            if isinstance(active, RecordingInProgressWidget):
                if active.config.get("meeting_occurrence_id") == int(occurrence_id):
                    self.window.central_tabs.setCurrentIndex(index)
                    return active
                self.window.handle_status_message("Finish the active recording before starting this meeting.")
                return None
        started = self.meeting_scheduler.start(int(occurrence_id))
        config = {
            "device_index": getattr(self.window.recorder, "device_index", None),
            "capture_system_audio": bool(getattr(self.window.recorder, "capture_machine_audio", False)),
            "title": started["title"],
            "tags": ", ".join(started.get("tags", [])),
            "meeting_occurrence_id": int(occurrence_id),
            "model": self.settings.value("rec_config/model", "base"),
            "diarization": self.settings.value("rec_config/diarization", False, type=bool),
            "language": self.settings.value("rec_config/language", None),
        }
        widget = self.window.recording_tabs.start_new_recording(config)
        self._close_meeting_reminder(int(occurrence_id))
        manager = getattr(self.window, "system_tray_manager", None)
        if manager:
            manager.refresh_menu()
        return widget

    def _snooze_meeting_occurrence(self, occurrence_id, minutes):
        self.meeting_scheduler.snooze(int(occurrence_id), int(minutes))
        self._close_meeting_reminder(int(occurrence_id))
        self.refresh_views()

    def _dismiss_meeting_occurrence(self, occurrence_id):
        self.meeting_scheduler.dismiss(int(occurrence_id))
        self._close_meeting_reminder(int(occurrence_id))
        self.refresh_views()

    def _close_meeting_reminder(self, occurrence_id):
        dialog = self._meeting_reminder_dialogs.pop(int(occurrence_id), None)
        if dialog is not None:
            dialog.close()

    def open_pomodoro(self):
        for index in range(self.window.central_tabs.count()):
            widget = self.window.central_tabs.widget(index)
            if isinstance(widget, PomodoroWidget):
                self.window.central_tabs.setCurrentIndex(index)
                return widget
        widget = PomodoroWidget(self.service, self.window.db, break_service=self.break_service,
                                capture_available=self._capture_available, parent=self.window)
        widget.activity_changed.connect(self.refresh_views)
        index = self.window.central_tabs.addTab(widget, "Pomodoro")
        self.window.central_tabs.setCurrentIndex(index)
        return widget

    def open_timeline(self):
        for index in range(self.window.central_tabs.count()):
            widget = self.window.central_tabs.widget(index)
            if isinstance(widget, TimelineWidget):
                self.window.central_tabs.setCurrentIndex(index)
                widget.refresh()
                return widget
        widget = TimelineWidget(self.window.db, parent=self.window)
        widget.source_requested.connect(self.open_source)
        tag = self.window.tag_filter_combo.currentText()
        widget.set_global_filters(self.window.current_week_monday, self.window.current_date_filter, tag)
        index = self.window.central_tabs.addTab(widget, "Timeline")
        self.window.central_tabs.setCurrentIndex(index)
        return widget

    def open_source(self, event_type, source_id):
        if event_type in ("daily_summary", "weekly_summary"):
            summary = (self.window.db.fetch_daily_summary_by_id(source_id) if event_type == "daily_summary"
                       else self.window.db.fetch_weekly_summary_by_id(source_id))
            if summary:
                summary["type"] = "daily" if event_type == "daily_summary" else "weekly"
                self.window.open_summary_tab(summary)
            return
        if event_type == "record":
            self.window.open_item_tab(int(source_id))
            return
        if event_type == "meeting_occurrence":
            self.open_meeting_details(int(source_id))
            return
        if event_type == "break":
            rest = self.window.db.fetch_break(source_id)
            if rest:
                QMessageBox.information(self.window, "Break", f"{rest['kind'].capitalize()} break · {int(rest['elapsed_seconds'])} seconds")
            return
        if event_type == "pomodoro":
            pomodoro = self.window.db.fetch_pomodoro(source_id)
            if not pomodoro:
                return
            if pomodoro["state"] in ("running", "paused"):
                self.open_pomodoro()
                return
            tabs = self.window.central_tabs
            for index in range(tabs.count()):
                existing = tabs.widget(index)
                if isinstance(existing, PomodoroDetailWidget) and existing.pomodoro_id == int(source_id):
                    existing.refresh()
                    tabs.setCurrentIndex(index)
                    return
            detail = PomodoroDetailWidget(self.window.db, source_id, self.window)
            detail.note_requested.connect(self.open_source)
            detail.delete_requested.connect(self.delete_pomodoro)
            tabs.setCurrentIndex(tabs.addTab(detail, f"⏱ {pomodoro['title']}"))
            return
        if event_type not in ("text_note", "audio_note"):
            return
        note = self.window.db.fetch_productivity_note(source_id)
        if not note:
            return
        dialog = QDialog(self.window)
        dialog.setWindowTitle(note["title"])
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(note["captured_at"]))
        if note["kind"] == "text":
            body = QTextEdit(note["body"] or "")
            body.setReadOnly(True)
            layout.addWidget(body)
        else:
            if note["transcription"]:
                transcript = QTextEdit(note["transcription"])
                transcript.setReadOnly(True)
                layout.addWidget(transcript)
            output = QAudioOutput(dialog)
            player = QMediaPlayer(dialog)
            player.setAudioOutput(output)
            player.setSource(QUrl.fromLocalFile(note["audio_ref"]))
            buttons = QHBoxLayout()
            play = QPushButton("Play")
            stop = QPushButton("Stop")
            play.clicked.connect(player.play)
            stop.clicked.connect(player.stop)
            buttons.addWidget(play)
            buttons.addWidget(stop)
            layout.addLayout(buttons)
        delete_button = QPushButton("Delete note")
        delete_button.clicked.connect(lambda: self._delete_note(note, dialog))
        layout.addWidget(delete_button)
        dialog.exec()

    def _delete_note(self, note, dialog):
        answer = QMessageBox.question(dialog, "Delete note", f"Delete '{note['title']}'?",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        audio_path = self.window.db.delete_productivity_note(note["id"])
        if audio_path:
            path = Path(audio_path)
            owned_dir = (Path.cwd() / "productivity_audio").resolve()
            if path.parent.resolve() == owned_dir:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    logging.exception("Failed deleting productivity audio file")
        dialog.accept()
        self.refresh_views()

    def delete_pomodoro(self, pomodoro_id):
        pomodoro = self.window.db.fetch_pomodoro(pomodoro_id)
        if not pomodoro:
            return False
        if pomodoro["state"] in ("running", "paused"):
            self.window.handle_status_message("Finish or cancel the active Pomodoro before deleting it.")
            return False
        answer = QMessageBox.question(self.window, "Delete Pomodoro", f"Delete '{pomodoro['title']}'? Saved notes remain.",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return False
        if self.service.pomodoro_id == int(pomodoro_id):
            for index in range(self.window.central_tabs.count()):
                widget = self.window.central_tabs.widget(index)
                if isinstance(widget, PomodoroWidget) and not widget.prepare_to_close():
                    return False
        self.window.db.delete_pomodoro(pomodoro["id"])
        self.service.forget_deleted(int(pomodoro_id))
        for index in reversed(range(self.window.central_tabs.count())):
            detail = self.window.central_tabs.widget(index)
            if isinstance(detail, PomodoroDetailWidget) and detail.pomodoro_id == int(pomodoro_id):
                close_tab = getattr(self.window, "close_tab", None)
                if callable(close_tab):
                    close_tab(index)
                else:
                    self.window.central_tabs.removeTab(index)
                    detail.deleteLater()
        self.refresh_views()
        return True

    def cleanup(self):
        self.timer.stop()
        self.meeting_runtime.stop()
        for dialog in list(self._meeting_reminder_dialogs.values()):
            dialog.close()
        self._meeting_reminder_dialogs.clear()
        self.service.checkpoint()
        self.break_service.checkpoint()

    def _capture_available(self):
        if getattr(self.window.recorder, "is_recording", False):
            return False
        for index in range(self.window.central_tabs.count()):
            widget = self.window.central_tabs.widget(index)
            if isinstance(widget, RecordingInProgressWidget) and widget.recording_started:
                return False
        return True

    def _offer_break_recovery(self):
        if not self.break_service.recovery_required:
            return
        answer = QMessageBox.question(self.window, "Interrupted break", "Resume the paused break?",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        self.break_service.confirm_recovery("resume" if answer == QMessageBox.StandardButton.Yes else "discard")
        self.refresh_views()
