"""High-contrast action colors shared by Pomodoro note controls."""


def note_button_style(background, hover, pressed):
    return f"""
        QPushButton {{
            background-color: {background}; color: white; border: 2px solid transparent;
            border-radius: 9px; padding: 7px 12px; font-weight: bold;
        }}
        QPushButton:hover {{ background-color: {hover}; }}
        QPushButton:pressed {{ background-color: {pressed}; }}
        QPushButton:focus {{ border: 2px solid #ffffff; }}
        QPushButton:disabled {{ background-color: #68717b; color: #ffffff; }}
    """


NEW_NOTE_STYLE = note_button_style("#1565c0", "#1976d2", "#0d47a1")
SAVE_NOTE_STYLE = note_button_style("#2e7d32", "#388e3c", "#1b5e20")
AUDIO_NOTE_STYLE = note_button_style("#6a1b9a", "#7b1fa2", "#4a148c")
AUDIO_RECORDING_STYLE = note_button_style("#b71c1c", "#c62828", "#8e1010")
CANCEL_AUDIO_STYLE = note_button_style("#6d3131", "#824040", "#542424")
