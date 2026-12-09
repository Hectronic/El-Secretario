"""Labels for the queue view; worker messages remain in their original language."""
from PyQt6.QtCore import QLocale

_LABELS = {
    "Task queue": ("Cola de tareas", "Cola de xeres"),
    "Current task": ("Tarea actual", "Xera actual"),
    "Waiting tasks": ("Tareas en espera", "Xeres n'espera"),
    "Recent activity · this session": ("Actividad reciente · esta sesión", "Activida recién · esta sesión"),
    "No activity matches this filter.": ("No hay actividad para este filtro.", "Nun hai activida pa esti filtru."),
    "Current task details": ("Detalles de la tarea actual", "Detalles de la xera actual"),
    "Recent queue activity": ("Actividad reciente de la cola", "Activida recién de la cola"),
    "Recent queue activity summary": ("Resumen de actividad reciente", "Resume d'activida recién"),
    "Show:": ("Mostrar:", "Amosar:"),
    "Filter queue activity": ("Filtrar actividad de la cola", "Peñerar activida de la cola"),
    "Results": ("Resultados", "Resultaos"),
    "Problems and warnings": ("Problemas y avisos", "Problemes y avisos"),
    "All activity": ("Toda la actividad", "Tola activida"),
    "Waiting": ("En espera", "N'espera"),
    "Completed": ("Finalizadas", "Finalizaes"),
    "Failed": ("Fallidas", "Fallíes"),
    "Skipped": ("Omitidas", "Omitíes"),
    "Status": ("Estado", "Estáu"),
    "Wait: none": ("Sin espera", "Ensin espera"),
    "Wait:": ("Espera:", "Espera:"),
    "None (Idle)": ("Ninguna (sin actividad)", "Denguna (ensin activida)"),
    "idle": ("sin actividad", "ensin activida"),
    "running...": ("en curso...", "en cursu..."),
    "starting...": ("iniciando...", "entamando..."),
    "Starting...": ("Iniciando...", "Entamando..."),
    "Idle": ("Sin actividad", "Ensin activida"),
    "Working...": ("Procesando...", "Procesando..."),
    "Current task progress": ("Progreso de la tarea actual", "Progresu de la xera actual"),
    "No tasks waiting.": ("No hay tareas en espera.", "Nun hai xeres n'espera."),
    "{count} waiting · processed one at a time": ("{count} en espera · se procesan una a una", "{count} n'espera · procésense una a una"),
    "Select a waiting task for details.": ("Selecciona una tarea en espera para ver sus detalles.", "Seleiciona una xera n'espera pa ver los detalles."),
    "Selected task details": ("Detalles de la tarea seleccionada", "Detalles de la xera seleicionada"),
    "Select an event to see its details.": ("Selecciona un evento para ver sus detalles.", "Seleiciona un eventu pa ver los detalles."),
    "Selected activity details": ("Detalles de la actividad seleccionada", "Detalles de l'activida seleicionada"),
    "Move up": ("Subir", "Xubir"),
    "Move down": ("Bajar", "Baxar"),
    "Remove selected": ("Quitar seleccionada", "Quitar seleicionada"),
    "Open recording": ("Abrir grabación", "Abrir grabación"),
    "Open current recording": ("Abrir grabación actual", "Abrir grabación actual"),
    "Open recording from activity": ("Abrir grabación de la actividad", "Abrir grabación de l'activida"),
    "Start waiting": ("Iniciar tareas en espera", "Entamar xeres n'espera"),
    "Start waiting tasks when the queue is idle.": ("Inicia las tareas en espera cuando la cola está inactiva.", "Entama les xeres n'espera cuando la cola ta parada."),
    "Stop current": ("Detener actual", "Parar actual"),
    "Clear waiting": ("Vaciar espera", "Balerar espera"),
    "Stop all": ("Detener todo", "Parar too"),
    "Stop the current task and continue with waiting tasks.": ("Detiene la tarea actual y continúa con las tareas en espera.", "Para la xera actual y sigue coles xeres n'espera."),
    "Remove only waiting tasks; the current task continues.": ("Quita solo las tareas en espera; la tarea actual continúa.", "Quita namás les xeres n'espera; la xera actual sigue."),
    "Stop the current task and remove all waiting tasks.": ("Detiene la tarea actual y quita todas las tareas en espera.", "Para la xera actual y quita toles xeres n'espera."),
    "Clear waiting tasks": ("Vaciar tareas en espera", "Balerar xeres n'espera"),
    "Remove all waiting tasks? The current task will continue.": ("¿Quitar todas las tareas en espera? La tarea actual continuará.", "¿Quitar toles xeres n'espera? La xera actual va siguir."),
    "Stop all tasks": ("Detener todas las tareas", "Parar toles xeres"),
    "Stop the current task and remove all waiting tasks?": ("¿Detener la tarea actual y quitar todas las tareas en espera?", "¿Parar la xera actual y quitar toles xeres n'espera?"),
    "Waiting tasks are saved. The current task is not restored after a restart; activity and counts cover up to the last 300 events in this session.": (
        "Las tareas en espera se guardan. La tarea actual no se recupera al reiniciar; la actividad y los contadores abarcan hasta los últimos 300 eventos de esta sesión.",
        "Les xeres n'espera guárdense. La xera actual nun se recupera al reaniciar; l'activida y los contadores inclúin hasta los últimos 300 eventos d'esta sesión."),
    "Model": ("Modelo", "Modelu"), "Language": ("Idioma", "Llingua"),
    "Date": ("Fecha", "Data"), "Filter": ("Filtro", "Filtru"),
    "Source": ("Origen", "Orixe"), "Scope": ("Alcance", "Alcance"),
    "Speakers": ("Hablantes", "Falantes"), "requested": ("solicitados", "solicitaos"),
    "not requested": ("no solicitados", "non solicitaos"), "Audio": ("Audio", "Audiu"),
    "Summary": ("Resumen", "Resume"), "Task extraction": ("Extracción de tareas", "Estracción de xeres"),
    "Transcription": ("Transcripción", "Trescripción"), "Daily summary": ("Resumen diario", "Resume diariu"),
    "Weekly summary": ("Resumen semanal", "Resume selmanal"), "RAG reindex": ("Reindexación RAG", "Reindexación RAG"),
    "Queue": ("Cola", "Cola"), "Unknown": ("Desconocida", "Desconocida"),
    "manual": ("manual", "manual"), "batch process": ("lote", "llote"),
    "all": ("todo", "too"), "missing": ("faltantes", "faltantes"),
    "Finished": ("Finalizada", "Finalizada"), "Failed event": ("Fallida", "Fallida"),
    "Skipped event": ("Omitida", "Omitida"), "Warning": ("Aviso", "Avisu"),
    "Cancelled": ("Cancelada", "Encaboxada"), "Cleared": ("Vaciada", "Balerada"),
    "Queued": ("En espera", "N'espera"), "Started": ("Iniciada", "Entamada"),
    "Trace": ("Detalle", "Detalle"), "Cancel requested": ("Cancelación solicitada", "Parada solicitada"),
}


def queue_text(text, locale_name=None):
    language = (locale_name or QLocale.system().name()).split("_", 1)[0].lower()
    index = {"es": 0, "ast": 1}.get(language)
    return _LABELS.get(text, (text, text))[index] if index is not None else text


def task_label(task, locale_name=None):
    kind = str(task.get("type") or "unknown").replace("_", " ").capitalize()
    label = queue_text(kind, locale_name)
    if task.get("type") == "rag_reindex":
        detail = queue_text(str(task.get("reindex_scope") or "all"), locale_name)
    else:
        detail = task.get("title") or task.get("date") or ""
    if detail:
        label += f" · {detail}"
    tags = task.get("tags_filter") or task.get("tags")
    if tags:
        label += f" ({tags})"
    source = str(task.get("source") or "").replace("_", " ")
    if source:
        label += f" · {queue_text(source, locale_name)}"
    return label


def history_label(entry, locale_name=None):
    event = str(entry.get("event") or "info").replace("_", " ").capitalize()
    translation_key = {"Failed": "Failed event", "Skipped": "Skipped event"}.get(event, event)
    translated = queue_text(translation_key, locale_name)
    if locale_name is None and QLocale.system().name().split("_", 1)[0].lower() not in {"es", "ast"}:
        translated = event
    elif locale_name and locale_name.split("_", 1)[0].lower() not in {"es", "ast"}:
        translated = event
    label = f"[{entry.get('time') or '--:--:--'}] {translated}: {task_label(entry.get('task') or {}, locale_name)}"
    if entry.get("message"):
        label += f" - {entry['message']}"
    return label
