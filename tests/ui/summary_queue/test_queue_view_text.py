from src.ui.summary_queue.view_text import queue_text, task_label, history_label


def test_queue_labels_and_task_details_follow_system_language():
    assert queue_text("Waiting tasks", "es_ES") == "Tareas en espera"
    assert queue_text("Waiting tasks", "ast_ES") == "Xeres n'espera"
    label = task_label({"type": "transcription", "title": "Reunión", "source": "batch_process"}, "es_ES")
    assert "Transcripción" in label and "Reunión" in label
    assert "lote" in label
    event = {"time": "11:30", "event": "failed", "task": {"type": "summary", "title": "Reunión"}, "message": "timeout"}
    assert "Fallida" in history_label(event, "es_ES")
    assert "timeout" in history_label(event, "es_ES")
