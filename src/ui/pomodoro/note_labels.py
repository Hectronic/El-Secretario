"""Short, localized labels for the focus-session notes editor."""

from PyQt6.QtCore import QLocale

_TEXT = {
    "es": {"Notes": "Notas", "Session notes": "Notas de la sesión", "Note actions": "Acciones de notas", "New note": "Nueva nota", "Audio note": "Nota de audio", "Setup and breaks": "Configuración y descansos",
           "Title (optional)": "Título (opcional)", "Tags (optional)": "Etiquetas (opcional)",
           "Write a thought… it saves automatically": "Escribe una idea… se guarda automáticamente",
           "Save note": "Guardar nota", "Start writing · Ctrl+Enter saves": "Empieza a escribir · Ctrl+Intro guarda",
           "Saving…": "Guardando…", "Saved": "Guardada", "Not saved: ": "No se ha guardado: ",
           "What are you focusing on?": "¿En qué te concentras?", "Session title": "Título de la sesión",
           "Record audio note": "Grabar nota de audio", "Stop and save audio note": "Detener y guardar audio",
           "Cancel audio note": "Cancelar audio", "Transcribe audio notes": "Transcribir notas de audio"},
    "ast": {"Notes": "Notes", "Session notes": "Notes de la sesión", "Note actions": "Aiciones de notes", "New note": "Nota nueva", "Audio note": "Nota d'audiu", "Setup and breaks": "Configuración y descansos",
            "Title (optional)": "Títulu (opcional)", "Tags (optional)": "Etiquetes (opcional)",
            "Write a thought… it saves automatically": "Escribe una idea… guárdase automáticamente",
            "Save note": "Guardar nota", "Start writing · Ctrl+Enter saves": "Entama a escribir · Ctrl+Intro guarda",
            "Saving…": "Guardando…", "Saved": "Guardada", "Not saved: ": "Nun se guardó: ",
            "What are you focusing on?": "¿En qué te concentres?", "Session title": "Títulu de la sesión",
            "Record audio note": "Grabar nota d'audiu", "Stop and save audio note": "Parar y guardar audiu",
            "Cancel audio note": "Encaboxar audiu", "Transcribe audio notes": "Trescribir notes d'audiu"},
}


def note_label(text):
    language = QLocale.system().name().split("_", 1)[0].lower()
    return _TEXT.get(language, {}).get(text, text)
