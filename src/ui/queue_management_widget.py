# Copyright (C) 2026 Héctor Álvarez López <hectoralvarez.me>
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 or later.
"""Accessible view of the active task, pending work and recent queue activity."""

import os

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton,
    QScrollArea, QSplitter, QVBoxLayout, QWidget,
)

from src.app.summary_queue.actions import QueueActionCoordinator
from src.app.summary_queue.presentation import (
    build_queue_management_snapshot, format_history_entry, format_task_display,
    map_progress_state, normalize_status_message,
)
from src.app.summary_queue.tasks import task_key
from src.ui.diarization_text import diarization_text
from src.ui.summary_queue.view_text import history_label, queue_text, task_label

_RESULT_EVENTS = {"finished", "failed", "skipped", "warning", "cancelled", "cleared"}
_PROBLEM_EVENTS = {"failed", "skipped", "warning"}


def _task_details(task):
    """Describe task metadata without exposing transcript or provider input."""
    lines = [task_label(task)]
    for key, label in (("model_size", "Model"), ("language", "Language"),
                       ("date", "Date"), ("tags_filter", "Filter"),
                       ("source", "Source"), ("reindex_scope", "Scope")):
        value = task.get(key)
        if value:
            lines.append(f"{queue_text(label)}: {queue_text(str(value).replace('_', ' '))}")
    if task.get("type") == "transcription":
        lines.append(queue_text("Speakers") + ": " + queue_text("requested" if task.get("diarization") else "not requested"))
        path = str(task.get("audio_path") or "").replace("\\", "/")
        if path:
            lines.append(f"{queue_text('Audio')}: {os.path.basename(path)}")
    return "\n".join(lines)


def _record_id(task):
    value = task.get("record_id")
    try:
        return int(value) if value is not None and int(value) > 0 else None
    except (TypeError, ValueError):
        return None


def _history_key(entry):
    return (entry.get("time"), entry.get("event"), task_key(entry.get("task") or {}), entry.get("message"))


class QueueManagementWidget(QWidget):
    """Render the queue manager's live state and provide focused task controls."""

    open_recording_requested = pyqtSignal(int)

    def __init__(self, task_queue, parent=None):
        super().__init__(parent)
        self.task_queue = task_queue
        self.actions = QueueActionCoordinator(task_queue)
        self.init_ui()
        self.refresh_queue()
        task_queue.queue_changed.connect(lambda *_: self.refresh_queue())
        task_queue.task_started.connect(self._on_task_started)
        task_queue.task_finished.connect(lambda *_: self.refresh_queue())
        task_queue.wait_state_changed.connect(lambda *_: self.refresh_queue())
        task_queue.task_status_update.connect(self._on_status_update)
        task_queue.task_progress.connect(self._on_progress_update)
        task_queue.task_failed.connect(lambda *_: self.refresh_queue())
        task_queue.task_skipped.connect(lambda *_: self.refresh_queue())
        if hasattr(task_queue, "history_changed"):
            task_queue.history_changed.connect(lambda *_: self.refresh_history())

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setWidgetResizable(True)
        page = QWidget()
        self.scroll_area.setWidget(page)
        outer.addWidget(self.scroll_area)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)
        header = QLabel(queue_text("Task queue"))
        header.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(header)

        current_group = QGroupBox(queue_text("Current task"))
        current_layout = QVBoxLayout(current_group)
        self.current_task_label = QLabel("None (Idle)")
        self.current_task_label.setWordWrap(True)
        self.current_task_label.setAccessibleName(queue_text("Current task"))
        current_layout.addWidget(self.current_task_label)
        self.current_details_label = QLabel()
        self.current_details_label.setWordWrap(True)
        self.current_details_label.setAccessibleName(queue_text("Current task details"))
        current_layout.addWidget(self.current_details_label)
        self.live_status_label = QLabel("Status: idle")
        self.live_status_label.setWordWrap(True)
        current_layout.addWidget(self.live_status_label)
        self.wait_label = QLabel("Wait: none")
        self.wait_label.setWordWrap(True)
        current_layout.addWidget(self.wait_label)
        self.live_progress = QProgressBar()
        self.live_progress.setAccessibleName(queue_text("Current task progress"))
        self.live_progress.setRange(0, 1)
        self.live_progress.setValue(0)
        self.live_progress.setFormat("Idle")
        current_layout.addWidget(self.live_progress)
        current_actions = QHBoxLayout()
        self.open_current_record_btn = QPushButton(queue_text("Open current recording"))
        self.open_current_record_btn.clicked.connect(self._open_current_record)
        self.stop_current_btn = QPushButton(queue_text("Stop current"))
        self.stop_current_btn.clicked.connect(self._stop_current)
        current_actions.addWidget(self.open_current_record_btn)
        current_actions.addWidget(self.stop_current_btn)
        current_layout.addLayout(current_actions)
        layout.addWidget(current_group)

        self.metrics_label = QLabel()
        self.metrics_label.setWordWrap(True)
        self.metrics_label.setAccessibleName(queue_text("Recent queue activity summary"))
        layout.addWidget(self.metrics_label)

        splitter = QSplitter(Qt.Orientation.Vertical)
        pending_group = QGroupBox(queue_text("Waiting tasks"))
        pending_layout = QVBoxLayout(pending_group)
        self.pending_hint = QLabel(queue_text("No tasks waiting."))
        self.pending_hint.setWordWrap(True)
        pending_layout.addWidget(self.pending_hint)
        self.queue_list = QListWidget()
        self.queue_list.setAccessibleName(queue_text("Waiting tasks"))
        self.queue_list.setMaximumHeight(110)
        self.queue_list.setProperty("class", "embedded-list")
        self.queue_list.currentRowChanged.connect(self._update_controls)
        pending_layout.addWidget(self.queue_list)
        self.pending_details = QLabel(queue_text("Select a waiting task for details."))
        self.pending_details.setWordWrap(True)
        self.pending_details.setAccessibleName(queue_text("Selected task details"))
        pending_layout.addWidget(self.pending_details)
        pending_controls = QHBoxLayout()
        self.move_up_btn = QPushButton(queue_text("Move up"))
        self.move_up_btn.clicked.connect(self._move_up)
        self.move_down_btn = QPushButton(queue_text("Move down"))
        self.move_down_btn.clicked.connect(self._move_down)
        self.remove_btn = QPushButton(queue_text("Remove selected"))
        self.remove_btn.clicked.connect(self._remove_selected)
        self.open_pending_record_btn = QPushButton(queue_text("Open recording"))
        self.open_pending_record_btn.clicked.connect(self._open_pending_record)
        for button in (self.move_up_btn, self.move_down_btn, self.remove_btn, self.open_pending_record_btn):
            pending_controls.addWidget(button)
        pending_layout.addLayout(pending_controls)
        splitter.addWidget(pending_group)

        history_group = QGroupBox(queue_text("Recent activity · this session"))
        history_layout = QVBoxLayout(history_group)
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel(queue_text("Show:")))
        self.history_filter = QComboBox()
        self.history_filter.setAccessibleName(queue_text("Filter queue activity"))
        self.history_filter.addItem(queue_text("Results"), "results")
        self.history_filter.addItem(queue_text("Problems and warnings"), "problems")
        self.history_filter.addItem(queue_text("All activity"), "all")
        self.history_filter.currentIndexChanged.connect(self.refresh_history)
        filter_row.addWidget(self.history_filter, 1)
        history_layout.addLayout(filter_row)
        self.history_empty_label = QLabel(queue_text("No activity matches this filter."))
        self.history_empty_label.setWordWrap(True)
        history_layout.addWidget(self.history_empty_label)
        self.history_list = QListWidget()
        self.history_list.setAccessibleName(queue_text("Recent queue activity"))
        self.history_list.setMaximumHeight(110)
        self.history_list.setProperty("class", "embedded-list")
        self.history_list.currentRowChanged.connect(self._update_history_details)
        history_layout.addWidget(self.history_list)
        self.history_details = QPlainTextEdit()
        self.history_details.setReadOnly(True)
        self.history_details.setMaximumHeight(95)
        self.history_details.setPlaceholderText(queue_text("Select an event to see its details."))
        self.history_details.setAccessibleName(queue_text("Selected activity details"))
        history_layout.addWidget(self.history_details)
        self.open_history_record_btn = QPushButton(queue_text("Open recording from activity"))
        self.open_history_record_btn.clicked.connect(self._open_history_record)
        history_layout.addWidget(self.open_history_record_btn)
        splitter.addWidget(history_group)
        splitter.setChildrenCollapsible(False)
        layout.addWidget(splitter, 1)

        self.scope_label = QLabel(
            queue_text("Waiting tasks are saved. The current task is not restored after a restart; "
                       "activity and counts cover up to the last 300 events in this session.")
        )
        self.scope_label.setWordWrap(True)
        layout.addWidget(self.scope_label)
        controls = QGridLayout()
        self.start_pending_btn = QPushButton(queue_text("Start waiting"))
        self.start_pending_btn.setToolTip(queue_text("Start waiting tasks when the queue is idle."))
        self.start_pending_btn.clicked.connect(self._start_pending)
        self.clear_all_btn = QPushButton(queue_text("Clear waiting"))
        self.clear_all_btn.clicked.connect(self._clear_all)
        self.stop_all_btn = QPushButton(queue_text("Stop all"))
        self.stop_all_btn.clicked.connect(self._stop_all)
        self.stop_current_btn.setToolTip(queue_text("Stop the current task and continue with waiting tasks."))
        self.clear_all_btn.setToolTip(queue_text("Remove only waiting tasks; the current task continues."))
        self.stop_all_btn.setToolTip(queue_text("Stop the current task and remove all waiting tasks."))
        for index, button in enumerate((self.start_pending_btn, self.clear_all_btn, self.stop_all_btn)):
            controls.addWidget(button, index // 2, index % 2)
        layout.addLayout(controls)

    def _format_task_display(self, task):
        return format_task_display(task)

    def _on_task_started(self, *_args):
        self.live_status_label.setText(f"{queue_text('Status')}: {queue_text('starting...')}")
        self._on_progress_update(-1)
        self.refresh_queue()

    def refresh_queue(self):
        current = self.task_queue.get_current_task()
        waiting, seconds, description = self.task_queue.get_wait_state()
        pending = self.task_queue.get_queue_list()
        history = self.task_queue.get_session_history() if hasattr(self.task_queue, "get_session_history") else []
        stats = self.task_queue.get_runtime_stats() if hasattr(self.task_queue, "get_runtime_stats") else None
        snapshot = build_queue_management_snapshot(
            current_task=current, pending_tasks=pending, is_waiting=waiting,
            seconds_left=seconds, wait_description=description, history_entries=history,
            runtime_stats=stats, fallback_running=1 if current else 0, fallback_pending=len(pending),
        )
        self.current_task_label.setText(task_label(current) if current else queue_text("None (Idle)"))
        details = "\n".join(_task_details(current).splitlines()[1:]) if current else ""
        self.current_details_label.setText(details)
        self.current_details_label.setVisible(bool(details))
        self.wait_label.setText(snapshot["wait_label"].replace("Wait:", queue_text("Wait:"), 1))
        self.wait_label.setVisible(bool(waiting))
        if current:
            if hasattr(self.task_queue, "get_live_state"):
                live = self.task_queue.get_live_state()
                self.live_status_label.setText(f"{queue_text('Status')}: {queue_text(diarization_text(live.get('status') or 'running...'))}")
                self._on_progress_update(live.get("progress", -1))
            elif self.live_status_label.text().strip().lower() == "status: idle":
                self.live_status_label.setText(f"{queue_text('Status')}: {queue_text('running...')}")
                self._on_progress_update(-1)
        else:
            self.live_status_label.setText(f"{queue_text('Status')}: {queue_text('idle')}")
            self._on_progress_update(-2)
        counts = stats or {}
        self.metrics_label.setText(
            f"{queue_text('Waiting')}: {len(pending)}  ·  {queue_text('Completed')}: {int(counts.get('finished', 0))}  ·  "
            f"{queue_text('Failed')}: {int(counts.get('failed', 0))}  ·  {queue_text('Skipped')}: {int(counts.get('skipped', 0))}"
        )
        self.pending_hint.setText(queue_text("{count} waiting · processed one at a time").format(count=len(pending)) if pending else queue_text("No tasks waiting."))
        current_item = self.queue_list.currentItem()
        selected_key = tuple(current_item.data(Qt.ItemDataRole.UserRole)) if current_item else None
        self.queue_list.blockSignals(True)
        self.queue_list.clear()
        selected_row = -1
        for index, task in enumerate(pending):
            item = QListWidgetItem(task_label(task))
            item.setData(Qt.ItemDataRole.UserRole, list(task_key(task)))
            item.setToolTip(_task_details(task))
            self.queue_list.addItem(item)
            if selected_key is not None and task_key(task) == selected_key:
                selected_row = index
        self.queue_list.setCurrentRow(selected_row)
        self.queue_list.blockSignals(False)
        self._update_controls()
        self._render_history(history)

    def refresh_history(self, *_args):
        history = self.task_queue.get_session_history() if hasattr(self.task_queue, "get_session_history") else []
        self._render_history(history)

    def _render_history(self, entries):
        choice = self.history_filter.currentData()
        selected_item = self.history_list.currentItem()
        previous = selected_item.data(Qt.ItemDataRole.UserRole) if selected_item else None
        previous_key = _history_key(previous) if previous else None
        self.history_list.blockSignals(True)
        self.history_list.clear()
        selected_row = -1
        for entry in entries:
            event = str(entry.get("event") or "").lower()
            if choice == "results" and event not in _RESULT_EVENTS:
                continue
            if choice == "problems" and event not in _PROBLEM_EVENTS:
                continue
            task = entry.get("task") or {}
            message = diarization_text(entry.get("message") or "")
            display = dict(entry, message=message)
            item = QListWidgetItem(history_label(display))
            item.setData(Qt.ItemDataRole.UserRole, entry)
            item.setToolTip(_task_details(task) + (f"\n{message}" if message else ""))
            self.history_list.addItem(item)
            if previous_key is not None and _history_key(entry) == previous_key:
                selected_row = self.history_list.count() - 1
        self.history_list.setCurrentRow(selected_row)
        self.history_list.blockSignals(False)
        self.history_empty_label.setVisible(self.history_list.count() == 0)
        self._update_history_details()

    def _update_history_details(self, *_args):
        item = self.history_list.currentItem()
        if not item:
            self.history_details.clear()
            self.open_history_record_btn.setEnabled(False)
            return
        entry = item.data(Qt.ItemDataRole.UserRole)
        message = diarization_text(entry.get("message") or "")
        self.open_history_record_btn.setEnabled(_record_id(entry.get("task") or {}) is not None)
        text = _task_details(entry.get("task") or {})
        if message:
            text += f"\n\n{message}"
        self.history_details.setPlainText(text)

    def _update_controls(self, *_args):
        row = self.queue_list.currentRow()
        pending = self.task_queue.get_queue_list()
        valid = 0 <= row < len(pending)
        running = bool(self.task_queue.get_current_task())
        self.move_up_btn.setEnabled(valid and row > 0)
        self.move_down_btn.setEnabled(valid and row < len(pending) - 1)
        self.remove_btn.setEnabled(valid)
        self.open_pending_record_btn.setEnabled(valid and _record_id(pending[row]) is not None)
        self.open_current_record_btn.setEnabled(_record_id(self.task_queue.get_current_task() or {}) is not None)
        self.start_pending_btn.setEnabled(bool(pending) and not running and not self.task_queue.is_running
                                          and hasattr(self.task_queue, "start_pending"))
        self.clear_all_btn.setEnabled(bool(pending))
        self.stop_current_btn.setEnabled(running)
        self.stop_all_btn.setEnabled(running or bool(pending))
        self.pending_details.setText(_task_details(pending[row]) if valid else queue_text("Select a waiting task for details."))

    def _emit_recording(self, task):
        record_id = _record_id(task or {})
        if record_id is not None:
            self.open_recording_requested.emit(record_id)

    def _open_current_record(self):
        self._emit_recording(self.task_queue.get_current_task())

    def _open_pending_record(self):
        row = self.queue_list.currentRow()
        pending = self.task_queue.get_queue_list()
        if 0 <= row < len(pending):
            self._emit_recording(pending[row])

    def _open_history_record(self):
        item = self.history_list.currentItem()
        if item:
            self._emit_recording(item.data(Qt.ItemDataRole.UserRole).get("task"))

    def _format_history_entry(self, entry):
        return format_history_entry(entry)

    def _on_status_update(self, message):
        message = str(message or "").strip()
        if message:
            self.live_status_label.setText(f"{queue_text('Status')}: {diarization_text(message)}")

    def _on_progress_update(self, value):
        mapped = map_progress_state(value)
        if mapped["mode"] == "ignore":
            return
        self.live_progress.setRange(int(mapped["min"]), int(mapped["max"]))
        self.live_progress.setValue(int(mapped["value"]))
        self.live_progress.setFormat(queue_text(str(mapped["format"])))

    def _move_up(self):
        row = self.queue_list.currentRow()
        new_row = self.actions.move_up(row)
        if new_row != row:
            self.queue_list.setCurrentRow(new_row)

    def _move_down(self):
        row = self.queue_list.currentRow()
        new_row = self.actions.move_down(row, self.queue_list.count())
        if new_row != row:
            self.queue_list.setCurrentRow(new_row)

    def _remove_selected(self):
        self.actions.remove_selected(self.queue_list.currentRow())

    def _start_pending(self):
        if hasattr(self.task_queue, "start_pending"):
            self.task_queue.start_pending()
        self.refresh_queue()

    def _clear_all(self):
        if QMessageBox.question(self, queue_text("Clear waiting tasks"), queue_text("Remove all waiting tasks? The current task will continue.")) == QMessageBox.StandardButton.Yes:
            self.actions.clear_pending()

    def _stop_current(self):
        self.actions.stop_current()
        self.refresh_queue()

    def _stop_all(self):
        if QMessageBox.question(self, queue_text("Stop all tasks"), queue_text("Stop the current task and remove all waiting tasks?")) == QMessageBox.StandardButton.Yes:
            self.actions.stop_all()
            self.refresh_queue()
