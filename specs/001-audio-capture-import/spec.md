# SPEC-001: Audio Capture And Import

Status: Implemented
Owner: TBD
Last updated: 2026-09-10

La CI de Ubuntu instala las dependencias nativas de Qt Multimedia, incluida `libva-drm2`, y comprueba su importación antes de ejecutar las pruebas de integración.

## Problem

Users need a fast landing surface to start a recording, import audio, search, and jump into the day-to-day navigation paths of the app. The welcome screen also persists the recording configuration that powers capture and import flows.

## Scope

- In scope: welcome screen layout, recording/import entry points, microphone selection, capture settings persistence, mic test controls, quick search, favorites, today view, and launch shortcuts for notes, chat, tools, and settings.
- Out of scope: transcription internals, recording editing, chat session state, search result rendering, and database schema redesign.

## User Stories

- As a user, I want to start a recording from the landing screen so that capture is immediate.
- As a user, I want to import audio with the same capture settings so that imported recordings behave consistently.
- As a user, I want to pick the microphone and related capture options once so that the app remembers my preferences.
- As a user, I want to test the microphone from the landing screen so that I can verify input before recording.
- As a user, I want to reach search, favorites, today content, notes, chat, tools, and settings from one place so that the app stays quick to navigate.

## Acceptance Criteria

- Given the welcome screen is opened, when it initializes, then it restores saved microphone, model, language, diarization, system-audio, and auto-summary settings.
- Given the user changes a capture option, when the control changes, then the new configuration is persisted to `QSettings`.
- Given the user clicks the record or import actions, when capture is about to start, then the current recording configuration is emitted with the action signal.
- Given the user starts the microphone test, when the test is running, then the UI shows live level feedback and the test can be stopped cleanly.
- Given the user clicks search, when text is present, then the welcome screen emits the search request with the entered query.
- Given the user clicks shortcuts for notes, chat, tools, settings, favorites, or today, when the action is available, then the corresponding navigation or signal is triggered.

## Architecture Notes

- UI: `src/ui/welcome_widget.py` owns the landing widget façade and user-facing signals; `src/ui/welcome/layout.py` owns its visual composition and responsive sizing. `src/ui/recording_in_progress_widget.py` is the compatible active-capture import; `src/ui/recording_in_progress/widget.py` owns the Qt façade, while its sibling modules own recorder lifecycle, completion payload/configuration, quick-task workspace, and responsive composition. The widget receives the caller's persistence port for tag lookup.
- UI helpers: `src/ui/welcome/button_factory.py` owns the reusable button constructors used by the welcome screen.
- Capture helpers: `src/ui/welcome/capture_state.py` owns capture-setting persistence, microphone list hydration, and recording config mapping.
- Capture runtime: `src/ui/welcome/capture_runtime.py` owns welcome-widget preference wiring and recording/import capture requests.
- Mic test helpers: `src/ui/welcome/mic_test.py` owns stream startup/cleanup, RMS calculation, and VU meter state updates; `src/ui/welcome/mic_runtime.py` owns the welcome-widget microphone discovery and test-session orchestration.
- Landing data helpers: `src/ui/welcome/landing_data.py` owns search-result, favorites, and today-list query formatting for the welcome screen.
- Landing actions: `src/ui/welcome/landing_actions.py` owns welcome search, favorites pagination, today-list population, and record navigation signals.
- Main window: `src/ui/main_window/shell_actions.py` wires welcome-screen signals; `src/ui/main_window/recording_tabs.py` owns the capture-tab lifecycle from that signal through completed-capture persistence and transcription handoff. `MainWindow` keeps compatibility delegates.
- Persistence: `QSettings` stores capture preferences and the welcome widget reads them back on startup.
- Workers/integrations: recorder startup, import flow, and search all route into downstream capture/search services rather than implementing heavy logic inside the widget.
- Platform constraints: preserve Windows, Ubuntu, and macOS behavior, including resource-path lookup and mic/test handling.

## Test Plan

- Unit: button constructors, signal wiring, persisted capture-setting round trips, active-capture runtime, completion payload, and quick-task workspace.
- Integration: welcome-screen actions emit the correct signals and the main window receives them; active capture emits completion/cancellation signals with a deterministic recorder and cleans its amplitude subscription.
- UI: verify layout density, clock/header balance, and launch buttons.
- Manual: exercise recording, import, mic test, favorites, today, and search from the landing screen on Ubuntu and Windows.

## Documentation

- Feature registry: `specs/README.md`.

## Refactor Notes

- 2026-06-10: created a dedicated spec for the welcome screen and its capture/import responsibilities.
- 2026-06-10: extracted the welcome screen button constructors into `src/ui/welcome/button_factory.py` and kept `WelcomeWidget` as the signal/layout owner.
- 2026-06-10: extracted capture-setting state helpers into `src/ui/welcome/capture_state.py`.
- 2026-06-10: extracted microphone-test lifecycle helpers into `src/ui/welcome/mic_test.py`.
- 2026-06-27: extracted welcome search-result, favorites, and today-list data formatting into `src/ui/welcome/landing_data.py`.
- 2026-08-30: consolidated the in-progress recording tab, completed-capture persistence, and transcription handoff in `src/ui/main_window/recording_tabs.py`.
- 2026-08-31: moved welcome-screen signal wiring from `MainWindow` to `src/ui/main_window/shell_actions.py`.
- 2026-09-05: moved welcome-screen visual composition and responsive density rules into `src/ui/welcome/layout.py`.
- 2026-09-08: split active recording runtime, completion-session state, quick-task workspace, and platform-responsive layout into `src/ui/recording_in_progress/`, retaining `RecordingInProgressWidget` as the signal-compatible façade.
- 2026-09-10: moved the active-capture Qt façade into
  `src/ui/recording_in_progress/widget.py`. The old module is now a compatible
  import, and `MainWindow` injects its persistence port so tag lookup stays in the
  same SQLite boundary as the rest of the recording workflow.

## Open Questions

- Should microphone scanning move from the widget wrapper into a fuller device-discovery helper once audio-device behavior has broader tests?
- None for the current WelcomeWidget boundary.

## Living implementation reference

Reviewed: 2026-10-22. Grabación e importación con persistencia y ciclo de captura Qt.

- Owner: [src/audio.py](../../src/audio.py).
- Existing coverage: [tests/integration/test_recording_in_progress_lifecycle.py](../../tests/integration/test_recording_in_progress_lifecycle.py); execution results and remaining validation belong in `plan.md`.
- Request: [REQ-001](../REQUESTS.md); current feature map: [CURRENT.md](../CURRENT.md).
- Requirements and acceptance examples above describe the contract; proposed timings or resource targets require measured evidence before being treated as guarantees.

## Aislamiento de audio en pruebas sin hardware

Si PortAudio no puede inicializarse durante las pruebas ordinarias, el entorno de pytest sustituye exclusivamente la arista `sounddevice` por una implementación que informa de ausencia de dispositivos y rechaza la captura. La aplicación y las ejecuciones con PortAudio disponible siguen usando el módulo real. Si se solicita `--run-audio-hw`, un fallo de inicialización se comunica como error y no se sustituye el dispositivo. Otros errores de importación no se ocultan. Contratos en [tests/test_audio_test_environment.py](../../tests/test_audio_test_environment.py) y [tests/integration/test_recording_in_progress_lifecycle.py](../../tests/integration/test_recording_in_progress_lifecycle.py); resultados en [plan.md](plan.md).
