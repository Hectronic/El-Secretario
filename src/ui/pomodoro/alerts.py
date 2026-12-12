"""Non-blocking local sounds for completed Pomodoro intervals."""

import logging
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, QUrl
from PyQt6.QtMultimedia import QSoundEffect
from PyQt6.QtWidgets import QApplication


def alert_path(kind):
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[3]))
    filename = "pomodoro_focus.wav" if kind == "focus" else "pomodoro_break.wav"
    return root / "resources" / "sounds" / filename


class PomodoroAlerts(QObject):
    """Keep effects alive and play them when their short WAV files finish loading."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._effects = {}
        self._pending = set()

    def play(self, kind):
        kind = "focus" if kind == "focus" else "break"
        self._pending.add(kind)
        if kind not in self._effects:
            path = alert_path(kind)
            if not path.is_file():
                self._fallback(kind)
                return
            effect = QSoundEffect(self)
            self._effects[kind] = effect
            effect.statusChanged.connect(lambda: self._dispatch(kind))
            effect.setSource(QUrl.fromLocalFile(str(path)))
        self._dispatch(kind)

    def _dispatch(self, kind):
        if kind not in self._pending:
            return
        effect = self._effects[kind]
        if effect.status() == QSoundEffect.Status.Error:
            self._fallback(kind)
        elif effect.status() == QSoundEffect.Status.Ready:
            self._pending.discard(kind)
            try:
                effect.play()
            except Exception:
                logging.exception("Failed to play Pomodoro alert")
                self._beep()

    def _fallback(self, kind):
        self._pending.discard(kind)
        logging.warning("Pomodoro sound unavailable; using the system alert")
        self._beep()

    @staticmethod
    def _beep():
        try:
            QApplication.beep()
        except Exception:
            logging.exception("System alert unavailable")
