"""Sound loading and fallback without requiring an audio device."""

import wave
from enum import Enum

from PyQt6.QtCore import QObject, pyqtSignal

from src.ui.pomodoro import alerts


class FakeEffect(QObject):
    statusChanged = pyqtSignal()

    class Status(Enum):
        Loading = 0
        Ready = 1
        Error = 2

    def __init__(self, parent):
        super().__init__(parent)
        self.current = self.Status.Loading
        self.plays = 0
        self.source = None

    def setSource(self, source): self.source = source
    def status(self): return self.current
    def play(self): self.plays += 1


def test_sounds_are_bundled_play_after_loading_and_fallback(qtbot, monkeypatch):
    for kind in ("focus", "break"):
        with wave.open(str(alerts.alert_path(kind)), "rb") as sound:
            assert sound.getnframes() > 0 and sound.getnchannels() == 1
    monkeypatch.setattr(alerts, "QSoundEffect", FakeEffect)
    beeps = []
    monkeypatch.setattr(alerts.QApplication, "beep", lambda: beeps.append(True))
    player = alerts.PomodoroAlerts()
    player.play("focus")
    focus = player._effects["focus"]
    assert focus.plays == 0
    focus.current = FakeEffect.Status.Ready
    focus.statusChanged.emit()
    focus.statusChanged.emit()
    assert focus.plays == 1
    player.play("break")
    rest = player._effects["break"]
    assert focus.source != rest.source
    rest.current = FakeEffect.Status.Error
    rest.statusChanged.emit()
    rest.statusChanged.emit()
    assert beeps == [True]


def test_missing_sound_and_failing_system_alert_do_not_raise(qtbot, monkeypatch, tmp_path):
    monkeypatch.setattr(alerts, "alert_path", lambda _kind: tmp_path / "missing.wav")
    monkeypatch.setattr(alerts.QApplication, "beep", lambda: (_ for _ in ()).throw(RuntimeError("no audio")))
    player = alerts.PomodoroAlerts()
    player.play("focus")
    assert not player._pending
