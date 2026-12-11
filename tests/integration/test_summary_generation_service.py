"""SQLite contract for the non-Qt summary-generation workflow."""

from src.app.summaries import SummaryGenerationOptions, SummaryGenerationService
from src.database import DBManager


class _Settings:
    def value(self, _key, default=None):
        return default


def test_summary_generation_service_persists_recording_and_daily_summaries(tmp_path):
    db = DBManager(str(tmp_path / "summaries.sqlite"))
    record_id = db.save("planning.wav", "Decide the launch date", 5.0, "Planning")
    with db.get_connection() as conn:
        conn.execute(
            "UPDATE records SET created_at = ? WHERE id = ?",
            ("2026-09-09 10:00:00", record_id),
        )
        conn.commit()

    calls = []
    events = []
    service = SummaryGenerationService(
        db,
        _Settings(),
        provider=object(),
        generate_content=lambda **kwargs: calls.append(kwargs["operation_name"]) or f"{kwargs['operation_name']} result",
    )

    counts = service.generate(
        SummaryGenerationOptions(
            generate_weekly=False,
            specific_dates=["2026-09-09"],
            exclude_today=False,
        ),
        is_cancelled=lambda: False,
        on_progress=lambda *_args: None,
        on_item_completed=lambda *event: events.append(event),
        on_recording_summary_completed=lambda *_args: None,
        on_retry=lambda *_args: None,
    )

    assert counts == (1, 1, 0)
    assert calls == [
        f"SummaryGenerator.recording_summary[{record_id}]",
        "SummaryGenerator.daily_summary[2026-09-09]",
    ]
    assert db.fetch_record(record_id)["summary"].endswith("result")
    assert db.get_daily_summary("2026-09-09", None).endswith("result")
    assert [event[0] for event in events] == ["recording", "daily"]


def test_daily_summary_includes_completed_pomodoro_notes_and_discovers_focus_only_days(tmp_path):
    db = DBManager(str(tmp_path / "focus-summary.sqlite"))
    focus = db.create_pomodoro("Design focus", ["Work"], 1500, "2026-09-09T10:00:00+00:00")
    db.create_productivity_note("text", "Decision", [], body="Ship the prototype", pomodoro_id=focus)
    audio = db.create_productivity_note("audio", "Voice", [], audio_ref=str(tmp_path / "voice.wav"),
                                        duration_seconds=10, pomodoro_id=focus)
    db.update_productivity_note_transcription(audio, "Call the team")
    db.create_productivity_note("audio", "No transcript", [], audio_ref=str(tmp_path / "other.wav"),
                                duration_seconds=10, pomodoro_id=focus)
    db.complete_pomodoro(focus, "2026-09-09T10:25:00+00:00", 1500, "completed")
    other = db.create_pomodoro("Private", ["Personal"], 60, "2026-09-09T11:00:00+00:00")
    db.complete_pomodoro(other, "2026-09-09T11:01:00+00:00", 60, "completed")
    active = db.create_pomodoro("Unfinished", ["Work"], 60, "2026-09-09T12:00:00+00:00")
    assert active
    assert "2026-09-09" in db.get_dates_without_summary("Work")
    assert "2026-09-09" not in db.get_dates_without_summary("Unmatched")
    calls = []
    service = SummaryGenerationService(db, _Settings(), object(),
        lambda **kwargs: calls.append(kwargs["prompt"]) or "Generated daily summary")
    counts = service.generate(SummaryGenerationOptions(generate_weekly=False, generate_recordings=False,
        tags_filter="Work", exclude_today=False), is_cancelled=lambda: False,
        on_progress=lambda *_: None, on_item_completed=lambda *_: None,
        on_recording_summary_completed=lambda *_: None, on_retry=lambda *_: None)
    assert counts == (0, 1, 0)
    assert "Design focus" in calls[0] and "Ship the prototype" in calls[0] and "Call the team" in calls[0]
    assert "No transcript (not transcribed)" in calls[0]
    assert "Private" not in calls[0] and "Unfinished" not in calls[0]
    assert db.get_daily_summary("2026-09-09", "Work") == "Generated daily summary"


def test_batch_can_queue_daily_summary_for_pomodoro_only_day(tmp_path):
    from src.ui.summary_batch.actions import SummaryBatchOptions, enqueue_missing_summaries

    db = DBManager(str(tmp_path / "focus-batch.sqlite"))
    focus = db.create_pomodoro("Focus", [], 60, "2026-09-09T10:00:00+00:00")
    db.complete_pomodoro(focus, "2026-09-09T10:01:00+00:00", 60, "completed")
    submitted = []
    class Queue:
        def enqueue_daily_summary(self, task):
            submitted.append(task)
            return True
    options = SummaryBatchOptions(False, True, False, False, False)
    assert enqueue_missing_summaries(db, Queue(), options) == 1
    assert submitted[0]["date"] == "2026-09-09"


def test_daily_summary_combines_recording_summary_and_focus(tmp_path):
    db = DBManager(str(tmp_path / "mixed-summary.sqlite"))
    record = db.save("meeting.wav", "Meeting transcript", 4, "Team meeting")
    db.update_ai_content(record, summary="Meeting decision")
    with db.get_connection() as conn:
        conn.execute("UPDATE records SET created_at=? WHERE id=?", ("2026-09-09 09:00:00", record))
        conn.commit()
    focus = db.create_pomodoro("Implementation", [], 60, "2026-09-09T10:00:00+00:00")
    db.complete_pomodoro(focus, "2026-09-09T10:01:00+00:00", 60, "completed")
    prompts = []
    service = SummaryGenerationService(db, _Settings(), object(),
        lambda **kwargs: prompts.append(kwargs["prompt"]) or "Combined")
    counts = service.generate(SummaryGenerationOptions(generate_weekly=False, generate_recordings=False,
        specific_dates=["2026-09-09"], exclude_today=False), is_cancelled=lambda: False,
        on_progress=lambda *_: None, on_item_completed=lambda *_: None,
        on_recording_summary_completed=lambda *_: None, on_retry=lambda *_: None)
    assert counts == (0, 1, 0)
    assert "Meeting decision" in prompts[0] and "Implementation" in prompts[0]
    assert db.get_daily_summary("2026-09-09", None) == "Combined"


def test_real_queue_generates_daily_summary_from_pomodoro_and_emits_finished(qtbot, tmp_path, monkeypatch):
    from src.ui.summary_queue.manager import SummaryTaskQueueManager

    db = DBManager(str(tmp_path / "focus-queue.sqlite"))
    focus = db.create_pomodoro("Deep work", [], 60, "2026-09-09T10:00:00+00:00")
    db.create_productivity_note("text", "Idea", [], body="Finish the plan", pomodoro_id=focus)
    db.complete_pomodoro(focus, "2026-09-09T10:01:00+00:00", 60, "completed")
    prompts = []
    monkeypatch.setattr("src.summary_generator.validate_ai_provider_config", lambda _: (True, ""))
    monkeypatch.setattr("src.summary_generator.get_ai_provider", lambda _: object())
    monkeypatch.setattr("src.summary_generator.generate_content_with_retry",
                        lambda **kwargs: prompts.append(kwargs["prompt"]) or "Focus summary")
    queue = SummaryTaskQueueManager(persistence=db)
    finished = []
    queue.task_finished.connect(finished.append)
    assert queue.enqueue_daily_summary({"date": "2026-09-09"})
    qtbot.waitUntil(lambda: bool(finished) and not queue.is_running, timeout=10000)
    assert finished[0]["type"] == "daily_summary"
    assert "Deep work" in prompts[0] and "Finish the plan" in prompts[0]
    assert db.get_daily_summary("2026-09-09", None) == "Focus summary"
