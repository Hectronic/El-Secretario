"""Focused-work controls; application service owns the timer."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QSettings, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontMetrics, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QCheckBox, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QListWidget, QListWidgetItem, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QTextEdit, QToolButton, QVBoxLayout, QWidget,
)

from src.app.pomodoro.audio_notes import AudioNoteCapture
from src.audio import Recorder
from src.ui.pomodoro.note_labels import note_label
from src.ui.pomodoro.note_styles import (
    AUDIO_NOTE_STYLE, AUDIO_RECORDING_STYLE, CANCEL_AUDIO_STYLE, NEW_NOTE_STYLE, SAVE_NOTE_STYLE,
)
from src.ui.welcome.pomodoro_labels import pomodoro_labels


class PomodoroWidget(QWidget):
    activity_changed = pyqtSignal()

    def __init__(self, service, persistence, *, break_service=None, settings=None, recorder=None,
                 audio_dir=None, capture_available=None, parent=None):
        super().__init__(parent)
        self.service = service
        self.break_service = break_service
        self.db = persistence
        self.settings = settings or QSettings("Hectronic", "Secretario")
        self.capture_available = capture_available or (lambda: True)
        self.audio = AudioNoteCapture(recorder or Recorder(), persistence,
                                      storage_dir=audio_dir or Path.cwd() / "productivity_audio")
        layout = QVBoxLayout(self)
        self.secondary_group = self._disclosure(note_label("Setup and breaks"))
        self.secondary_content = QWidget()
        secondary_layout = QVBoxLayout(self.secondary_content)
        self.secondary_content.setVisible(False)
        self.secondary_group.toggled.connect(self.secondary_content.setVisible)
        form = QFormLayout()
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText(note_label("What are you focusing on?"))
        self.title_input.setAccessibleName(note_label("Session title"))
        if self.service._session:
            self.title_input.setText(self.service._session["title"])
        else:
            self.title_input.setText(pomodoro_labels()["quick_focus"])
        self.tags_input = QLineEdit()
        self.tags_input.setPlaceholderText("Comma-separated tags")
        if self.service._session:
            self.tags_input.setText(", ".join(self.service._session["tags"]))
        form.addRow("Tags", self.tags_input)
        self.focus_minutes = self._duration(form, "Focus", "pomodoro/focus_minutes", 25)
        self.short_break_minutes = self._duration(form, "Short break", "pomodoro/short_break_minutes", 5)
        self.long_break_minutes = self._duration(form, "Long break", "pomodoro/long_break_minutes", 15)
        self.tray_notifications = QCheckBox("Notify from the system tray when focus ends")
        self.tray_notifications.setChecked(self.settings.value("pomodoro/tray_notifications", True, type=bool))
        self.tray_notifications.setEnabled(False)
        self.tray_notifications.setToolTip("Change this preference in Settings → Automation & notifications.")
        form.addRow("Notifications", self.tray_notifications)
        self.time_label = QLabel()
        self.time_label.setStyleSheet("font-size: 56px; font-weight: bold; padding: 18px;")
        self.time_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.time_label)
        layout.addWidget(self.title_input)
        self._title_dirty = False
        self._title_timer = QTimer(self)
        self._title_timer.setSingleShot(True)
        self._title_timer.setInterval(800)
        self._title_timer.timeout.connect(self._save_session_title)
        self.title_input.textEdited.connect(self._session_title_edited)
        self.title_input.editingFinished.connect(self._save_session_title)
        controls = QHBoxLayout()
        self.start_button = QPushButton("Start focus")
        self.start_button.clicked.connect(self.start_focus)
        controls.addWidget(self.start_button)
        self.pause_button = QPushButton("Pause")
        self.pause_button.clicked.connect(self.toggle_pause)
        controls.addWidget(self.pause_button)
        self.finish_button = QPushButton("Finish early")
        self.finish_button.clicked.connect(self.finish_focus)
        controls.addWidget(self.finish_button)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.cancel_focus)
        controls.addWidget(self.cancel_button)
        layout.addLayout(controls)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setMinimumSize(0, 0)
        self.scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll_content = QWidget()
        self.scroll_area.setWidget(scroll_content)
        scroll_layout = QVBoxLayout(scroll_content)
        layout.addWidget(self.scroll_area, 1)

        self.save_metadata_button = QPushButton("Save title/tags")
        self.save_metadata_button.clicked.connect(self.save_metadata)
        form.addRow("", self.save_metadata_button)
        secondary_layout.addLayout(form)
        scroll_layout.addWidget(self.secondary_group)
        scroll_layout.addWidget(self.secondary_content)

        breaks_row = QHBoxLayout()
        self.short_break_button = QPushButton("Start short break")
        self.short_break_button.clicked.connect(lambda: self.start_break("short"))
        breaks_row.addWidget(self.short_break_button)
        self.long_break_button = QPushButton("Start long break")
        self.long_break_button.clicked.connect(lambda: self.start_break("long"))
        breaks_row.addWidget(self.long_break_button)
        self.break_pause_button = QPushButton("Pause break")
        self.break_pause_button.clicked.connect(self.toggle_break_pause)
        breaks_row.addWidget(self.break_pause_button)
        self.break_finish_button = QPushButton("Finish break")
        self.break_finish_button.clicked.connect(self.finish_break)
        breaks_row.addWidget(self.break_finish_button)
        self.break_cancel_button = QPushButton("Cancel break")
        self.break_cancel_button.clicked.connect(self.cancel_break)
        breaks_row.addWidget(self.break_cancel_button)
        secondary_layout.addLayout(breaks_row)
        self.break_label = QLabel()
        secondary_layout.addWidget(self.break_label)

        notes_group = QGroupBox(note_label("Notes"))
        notes_layout = QVBoxLayout(notes_group)
        self.notes_list = QListWidget()
        self.notes_list.setAccessibleName(note_label("Session notes"))
        self.notes_list.setMaximumHeight(100)
        self.notes_list.currentItemChanged.connect(self._select_note)
        notes_layout.addWidget(self.notes_list)
        self.note_actions = QWidget()
        self.note_actions.setAccessibleName(note_label("Note actions"))
        actions_layout = QGridLayout(self.note_actions)
        actions_layout.setContentsMargins(0, 0, 0, 0)
        actions_layout.setSpacing(8)
        self.new_note_button = QPushButton(note_label("New note"))
        self.new_note_button.setStyleSheet(NEW_NOTE_STYLE)
        self.new_note_button.clicked.connect(self.new_text_note)
        actions_layout.addWidget(self.new_note_button, 0, 0)
        self.audio_button = QPushButton(note_label("Record audio note"))
        self.audio_button.setStyleSheet(AUDIO_NOTE_STYLE)
        self.audio_button.clicked.connect(self.toggle_audio_note)
        actions_layout.addWidget(self.audio_button, 0, 1)
        self.save_note_button = QPushButton(note_label("Save note"))
        self.save_note_button.setStyleSheet(SAVE_NOTE_STYLE)
        self.save_note_button.clicked.connect(self.save_text_note)
        actions_layout.addWidget(self.save_note_button, 0, 2)
        self.cancel_audio_button = QPushButton(note_label("Cancel audio note"))
        self.cancel_audio_button.setStyleSheet(CANCEL_AUDIO_STYLE)
        self.cancel_audio_button.clicked.connect(self.cancel_audio_note)
        self.cancel_audio_button.setEnabled(False)
        self.cancel_audio_button.setVisible(False)
        actions_layout.addWidget(self.cancel_audio_button, 1, 0, 1, 3)
        notes_layout.addWidget(self.note_actions)
        self.note_title = QLineEdit()
        self.note_title.setPlaceholderText(note_label("Title (optional)"))
        notes_layout.addWidget(self.note_title)
        self.note_tags = QLineEdit()
        self.note_tags.setPlaceholderText(note_label("Tags (optional)"))
        notes_layout.addWidget(self.note_tags)
        self.note_body = QTextEdit()
        self.note_body.setPlaceholderText(note_label("Write a thought… it saves automatically"))
        notes_layout.addWidget(self.note_body)
        self.note_status = QLabel(note_label("Start writing · Ctrl+Enter saves"))
        notes_layout.addWidget(self.note_status)
        self.transcribe_audio = QCheckBox(note_label("Transcribe audio notes"))
        secondary_layout.addWidget(self.transcribe_audio)
        scroll_layout.addWidget(notes_group)
        self._note_id = None
        self._note_kind = "text"
        self._note_scope = self.service.pomodoro_id
        self._note_loading = False
        self._note_dirty = False
        self._note_timer = QTimer(self)
        self._note_timer.setSingleShot(True)
        self._note_timer.setInterval(800)
        self._note_timer.timeout.connect(self._save_note_if_dirty)
        self.note_body.textChanged.connect(self._note_edited)
        self.note_title.textChanged.connect(self._note_edited)
        self.note_tags.textChanged.connect(self._note_edited)
        self._save_shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        self._save_shortcut.activated.connect(self.save_text_note)
        self._load_notes()
        self.status_label = QLabel()
        layout.addWidget(self.status_label)
        self._audio_transcription = None
        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self.refresh)
        self._clock_timer.start(250)
        self.refresh()

    @staticmethod
    def _disclosure(label):
        button = QToolButton()
        button.setText(label)
        button.setAccessibleName(label)
        button.setCheckable(True)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        button.setArrowType(Qt.ArrowType.RightArrow)
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        button.setStyleSheet("QToolButton { text-align: left; padding: 6px; }")
        button.toggled.connect(lambda expanded: button.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow))
        return button

    def _duration(self, form, label, key, default):
        spin = QSpinBox()
        spin.setRange(1, 240)
        try:
            value = int(self.settings.value(key, default))
        except (TypeError, ValueError):
            value = default
        spin.setValue(min(240, max(1, value)))
        spin.setEnabled(False)
        spin.setToolTip("Change this default in Settings → Automation & notifications.")
        form.addRow(f"{label} minutes", spin)
        return spin

    def _linked_id(self):
        return self.service.pomodoro_id if self.service.state in ("running", "paused") else None

    def _show_error(self, error):
        self.status_label.setText(str(error))

    def start_focus(self):
        try:
            if self.break_service and self.break_service.state in ("running", "paused"):
                raise RuntimeError("Finish or cancel the break before starting focus")
            if self.service.state in ("running", "paused"):
                box = QMessageBox(self)
                box.setWindowTitle("Active Pomodoro")
                box.setText("Finish or cancel the current interval before starting another?")
                finish = box.addButton("Finish early", QMessageBox.ButtonRole.AcceptRole)
                cancel = box.addButton("Cancel current", QMessageBox.ButtonRole.DestructiveRole)
                box.addButton("Keep current", QMessageBox.ButtonRole.RejectRole)
                box.exec()
                if box.clickedButton() is finish:
                    self.service.finish()
                elif box.clickedButton() is cancel:
                    self.service.cancel()
                else:
                    return
            focus_minutes = self._configured_minutes("pomodoro/focus_minutes", 25)
            self.focus_minutes.setValue(focus_minutes)
            title = self.title_input.text().strip() or pomodoro_labels()["quick_focus"]
            self.title_input.setText(title)
            self.service.start(title, self.tags_input.text(), focus_minutes * 60)
            self._title_dirty = False
            self._title_timer.stop()
            self.status_label.setText("Focus started")
            self.activity_changed.emit()
            self.refresh()
        except Exception as error:
            self._show_error(error)

    def save_metadata(self):
        try:
            self.service.update_metadata(self.title_input.text(), self.tags_input.text())
            self._title_dirty = False
            self._title_timer.stop()
            self.status_label.setText("Title and tags saved")
            self.activity_changed.emit()
        except Exception as error:
            self._show_error(error)

    def _session_title_edited(self, _text):
        self._title_dirty = True
        if self.service.state in ("running", "paused", "completed"):
            self._title_timer.start()

    def _save_session_title(self):
        if not self._title_dirty or self.service.state not in ("running", "paused", "completed"):
            return True
        try:
            title = self.title_input.text().strip() or pomodoro_labels()["quick_focus"]
            self.service.update_metadata(title, self.service._session["tags"])
            self.title_input.setText(title)
            self._title_dirty = False
            self._title_timer.stop()
            self.activity_changed.emit()
            return True
        except Exception as error:
            self._show_error(error)
            return False

    def start_break(self, kind):
        if not self.break_service:
            return
        try:
            key, default, display = (
                ("pomodoro/short_break_minutes", 5, self.short_break_minutes)
                if kind == "short"
                else ("pomodoro/long_break_minutes", 15, self.long_break_minutes)
            )
            duration = self._configured_minutes(key, default)
            display.setValue(duration)
            self.break_service.start(kind, duration * 60)
            self.status_label.setText(f"{kind.capitalize()} break started")
            self.refresh()
        except Exception as error:
            self._show_error(error)

    def toggle_break_pause(self):
        if not self.break_service:
            return
        if self.break_service.state == "running":
            self.break_service.pause()
        elif self.break_service.state == "paused":
            self.break_service.resume()
        self.refresh()

    def finish_break(self):
        if self.break_service and self.break_service.finish():
            self.status_label.setText("Break completed")
            self.activity_changed.emit()
        self.refresh()

    def cancel_break(self):
        if self.break_service and self.break_service.cancel():
            self.status_label.setText("Break cancelled")
        self.refresh()

    def toggle_pause(self):
        try:
            if self.service.state == "running":
                self.service.pause()
            elif self.service.state == "paused":
                self.service.resume()
            self.refresh()
        except Exception as error:
            self._show_error(error)

    def finish_focus(self):
        try:
            if not self._save_session_title():
                return
            if self.service.finish():
                self.status_label.setText("Pomodoro completed")
                self.activity_changed.emit()
            self.refresh()
        except Exception as error:
            self._show_error(error)

    def cancel_focus(self):
        if self.service.state not in ("running", "paused"):
            return
        answer = QMessageBox.question(self, "Cancel Pomodoro", "Discard this focus interval? Saved notes remain.",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self.service.cancel()
            self.status_label.setText("Pomodoro cancelled; saved notes remain")
            self.activity_changed.emit()
            self.refresh()

    def save_text_note(self):
        try:
            body = self.note_body.toPlainText()
            if self._note_kind == "text" and not body.strip():
                if self._note_id is not None and self._note_dirty:
                    raise ValueError("A text note requires a body")
                return True
            title = self.note_title.text().strip()
            if not title:
                existing = self.db.fetch_productivity_note(self._note_id) if self._note_id else None
                title = existing["title"] if existing else self.db.next_productivity_note_title(self._note_scope)
            if self._note_id is None:
                self._note_id = self.db.create_productivity_note("text", title, self.note_tags.text(),
                    body=body, pomodoro_id=self._note_scope)
            else:
                self.db.update_productivity_note(self._note_id, title, body, self.note_tags.text())
            self._note_loading = True
            self.note_title.setText(title)
            self._note_loading = False
            self._note_dirty = False
            self._note_timer.stop()
            self.note_status.setText(note_label("Saved"))
            self._load_notes()
            self.activity_changed.emit()
            return True
        except Exception as error:
            self.note_status.setText(f"{note_label('Not saved: ')}{error}")
            self._show_error(error)
            return False

    def _note_edited(self):
        if not self._note_loading:
            self._note_dirty = True
            self.note_status.setText(note_label("Saving…"))
            self._note_timer.start()

    def _save_note_if_dirty(self):
        if self._note_dirty:
            self.save_text_note()

    def _load_notes(self):
        self.notes_list.blockSignals(True)
        self.notes_list.clear()
        for note in self.db.fetch_productivity_notes(self._note_scope):
            item = QListWidgetItem(note["title"])
            item.setData(Qt.ItemDataRole.UserRole, note["id"])
            self.notes_list.addItem(item)
            if note["id"] == self._note_id:
                self.notes_list.setCurrentItem(item)
        self.notes_list.blockSignals(False)

    def _set_note_fields(self, note=None):
        self._note_loading = True
        self._note_kind = note["kind"] if note else "text"
        self.note_title.setText(note["title"] if note else "")
        self.note_tags.setText(", ".join(note["tags"]) if note else "")
        self.note_body.setReadOnly(self._note_kind == "audio")
        self.note_body.setPlainText((note["transcription"] or "") if note and self._note_kind == "audio"
                                    else (note["body"] or "") if note else "")
        self._note_loading = False
        self._note_dirty = False

    def _select_note(self, item, _previous):
        note_id = item.data(Qt.ItemDataRole.UserRole) if item else None
        if self._note_dirty and not self.save_text_note():
            self._load_notes()
            return
        if note_id is not None:
            self._note_id = note_id
            self._set_note_fields(self.db.fetch_productivity_note(self._note_id))
            self.note_status.setText(note_label("Saved"))
            self._load_notes()

    def new_text_note(self):
        if self._note_dirty and not self.save_text_note():
            return
        self._note_id = None
        self._set_note_fields()
        self._load_notes()
        self.note_status.setText(note_label("Start writing · Ctrl+Enter saves"))
        self.note_body.setFocus()

    def toggle_audio_note(self):
        try:
            if not self.audio.active:
                if not self.capture_available():
                    raise RuntimeError("Another recording is active. Finish it before recording an audio note")
                self._configure_audio_input()
                self.audio.start()
                self.audio_button.setText(note_label("Stop and save audio note"))
                self.audio_button.setStyleSheet(AUDIO_RECORDING_STYLE)
                self.cancel_audio_button.setEnabled(True)
                self.cancel_audio_button.setVisible(True)
                self.status_label.setText("Recording audio note")
                return
            title = self.db.next_productivity_note_title(self._linked_id())
            note_id = self.audio.stop_and_save(title, [], self._linked_id())
            self.audio_button.setText(note_label("Record audio note"))
            self.audio_button.setStyleSheet(AUDIO_NOTE_STYLE)
            self.cancel_audio_button.setEnabled(False)
            self.cancel_audio_button.setVisible(False)
            self.status_label.setText("Audio note saved")
            self._load_notes()
            self.activity_changed.emit()
            if self.transcribe_audio.isChecked():
                self._start_transcription(note_id)
        except Exception as error:
            self.audio_button.setText(note_label("Record audio note" if not self.audio.active else "Stop and save audio note"))
            self.audio_button.setStyleSheet(AUDIO_RECORDING_STYLE if self.audio.active else AUDIO_NOTE_STYLE)
            self.cancel_audio_button.setEnabled(self.audio.active)
            self.cancel_audio_button.setVisible(self.audio.active)
            self._show_error(error)

    def cancel_audio_note(self):
        try:
            self.audio.cancel()
            self.status_label.setText("Audio note discarded; Pomodoro continues")
        except Exception as error:
            self._show_error(error)
        finally:
            self.audio_button.setText(note_label("Record audio note"))
            self.audio_button.setStyleSheet(AUDIO_NOTE_STYLE)
            self.cancel_audio_button.setEnabled(False)
            self.cancel_audio_button.setVisible(False)

    def _configure_audio_input(self):
        recorder = self.audio.recorder
        if not hasattr(recorder, "set_device"):
            return
        index = self.settings.value("default_mic_index", None)
        name = self.settings.value("default_mic_name", "")
        prefer_index = self.settings.value("audio_prefer_device_index", False, type=bool)
        if not prefer_index and name and hasattr(recorder, "get_input_devices"):
            match = next((device_id for device_id, label in recorder.get_input_devices() if label == name), None)
            if match is not None:
                recorder.set_device(match)
                return
        if index is not None:
            try:
                recorder.set_device(int(index))
            except (TypeError, ValueError):
                pass

    def _start_transcription(self, note_id):
        from src.ui.notebooks.transcription_runtime import NotebookTranscriptionRuntime
        if self._audio_transcription is None:
            self._audio_transcription = NotebookTranscriptionRuntime()
        note = self.db.fetch_productivity_note(note_id)
        result = self._audio_transcription.start(
            note["audio_ref"],
            lambda response: self._on_transcribed(note_id, response),
            lambda error: self._on_transcription_error(note_id, error),
        )
        if result.preflight_error:
            self.status_label.setText(result.preflight_error)

    def _on_transcribed(self, note_id, result):
        self.db.update_productivity_note_transcription(note_id, result.get("text", ""))
        self.status_label.setText("Audio note transcribed")

    def _on_transcription_error(self, note_id, error):
        self.status_label.setText(f"Audio note transcription failed: {error}")

    def refresh(self):
        state = self.service.state
        scope = self.service.pomodoro_id if state != "cancelled" else None
        if scope != self._note_scope and (not self._note_dirty or self.save_text_note()):
            self._note_scope = scope
            self._note_id = None
            self._set_note_fields()
            self._load_notes()
        if state not in ("running", "paused"):
            self.focus_minutes.setValue(self._configured_minutes("pomodoro/focus_minutes", 25))
        if not self.break_service or self.break_service.state not in ("running", "paused"):
            self.short_break_minutes.setValue(self._configured_minutes("pomodoro/short_break_minutes", 5))
            self.long_break_minutes.setValue(self._configured_minutes("pomodoro/long_break_minutes", 15))
        self.tray_notifications.setChecked(
            self.settings.value("pomodoro/tray_notifications", True, type=bool)
        )
        remaining = int(self.service.remaining_seconds + 0.999)
        self.time_label.setText(f"{state.capitalize()} · {remaining // 60:02d}:{remaining % 60:02d} remaining")
        self._fit_clock_text()
        self.pause_button.setEnabled(state in ("running", "paused"))
        self.pause_button.setText("Resume" if state == "paused" else "Pause")
        self.finish_button.setEnabled(state in ("running", "paused"))
        self.cancel_button.setEnabled(state in ("running", "paused"))
        self.start_button.setText("Start new focus" if state in ("running", "paused") else "Start focus")
        self.save_metadata_button.setEnabled(state in ("running", "paused"))
        if self.break_service:
            break_state = self.break_service.state
            active = break_state in ("running", "paused")
            self.short_break_button.setEnabled(not active and state not in ("running", "paused"))
            self.long_break_button.setEnabled(not active and state not in ("running", "paused"))
            self.break_pause_button.setEnabled(active)
            self.break_pause_button.setText("Resume break" if break_state == "paused" else "Pause break")
            self.break_finish_button.setEnabled(active)
            self.break_cancel_button.setEnabled(active)
            rest = int(self.break_service.remaining_seconds + 0.999)
            self.break_label.setText(f"Break {break_state} · {rest // 60:02d}:{rest % 60:02d} remaining")
        else:
            for button in (self.short_break_button, self.long_break_button,
                           self.break_pause_button, self.break_finish_button, self.break_cancel_button):
                button.setEnabled(False)

    def _configured_minutes(self, key, default):
        try:
            return min(240, max(1, int(self.settings.value(key, default))))
        except (TypeError, ValueError):
            return default

    def _fit_clock_text(self):
        available = self.time_label.width() - 36
        if available <= 0:
            return
        font = QFont(self.time_label.font())
        size = 56
        font.setPixelSize(size)
        while size > 18 and QFontMetrics(font).horizontalAdvance(self.time_label.text()) > available:
            size -= 1
            font.setPixelSize(size)
        if self.time_label.font().pixelSize() != size:
            self.time_label.setStyleSheet(f"font-size: {size}px; font-weight: bold; padding: 18px;")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "time_label"):
            self._fit_clock_text()

    def prepare_to_close(self):
        """Keep the tab open when a draft cannot be saved."""
        return self._save_session_title() and (not self._note_dirty or self.save_text_note())

    def cleanup(self):
        self._title_timer.stop()
        self._save_session_title()
        self._note_timer.stop()
        if self._note_dirty:
            self.save_text_note()
        self._clock_timer.stop()
        self.audio.cancel()
        if self._audio_transcription:
            self._audio_transcription.cleanup()
