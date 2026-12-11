<p align="center">
  <img src="logo.png" alt="El Secretario Logo" width="200"/>
</p>

# El Secretario

El Secretario is an intelligent audio transcription and organization tool designed to help you manage your recordings and notes efficiently. It leverages advanced AI models for transcription, diarization, and semantic search, allowing you to easily find and interact with your audio content.

Read this in [Español](README_ES.md) | [Asturianu](README_AST.md)

## Features

- **Drag-and-drop audio import**: Drop a supported local audio file anywhere on the main window to copy it, persist it, and start transcription immediately.
- **Live amplitude history**: The recording screen shows a scrolling waveform of recent audio levels, follows the current palette, and fades to silence when paused.
- **Audio Recording & Import**: Record audio directly within the app or import existing files.
- **Recording Safety Guardian**: See the branded active-recording indicator in the system tray where supported; pause, resume, stop/save, or cancel it safely; configure duration/silence reminders and optionally opt in to stopping after a silence warning.
- **System tray quick actions**: Start or control recordings, create text/audio notes, check the next meeting, manage Pomodoro sessions, and open Timeline, Tasks, or Settings. The menu follows live app state; recording setup and in-app controls remain available when the desktop has no usable tray.
- **Recording Editing**: Open a recording in a second editor tab, trim audio segments, and automatically retranscribe the edited clip. The first trim keeps a `.orig` backup of the original file.
- **Transcription & Diarization**: Automatically transcribe audio, copy the full transcription with one click, and identify different speakers (diarization) using local Whisper backends, `sherpa-onnx`, and pyannote.audio.
- Long-audio diarization reduces redundant analysis windows and indexes speaker turns once; pyannote uses adaptive CUDA batches when CUDA is available and `force_cpu` is off, then retries on CPU only after a CUDA runtime failure.
- **Intelligent Search (RAG)**: Use Retrieval-Augmented Generation (RAG) to chat with your recordings and find specific information. Supports Google Gemini and **Ollama** for local execution.
- **Flexible Chat Windows**: Chats can stay as regular tabs, move to the floating bar, and be minimized into compact chips for quick restore.
- **Active Chat Context Sidebar**: When a chat tab is active, manage its selected records, dates, tags, and notebooks in the app's right sidebar. The context summary's Edit action opens that section; switching chats loads that chat's own context. Floating chats open a temporary context editor.
- **Notebooks & Collections**: Organize your recordings into notebooks and collections. Access them directly from the sidebar.
- **Calendar View**: Browse your recordings by date.
- **Pomodoro & Timeline**: Use the sidebar buttons to time focused work, pause or finish early, take titled text or audio notes, and review activity by date and tag. Focus defaults to 25 minutes; short and long breaks default to 5 and 15 minutes and can be changed in the Pomodoro tab. Audio-note transcription is opt-in and uses the configured transcription backend.

Welcome also offers a localized **Start Pomodoro** action for a one-click focus session using the saved duration; when a focus or break is already active, it opens that same timer and shows its current state. Notes are available beside the timer: start typing to save automatically, use **New note** to capture another thought, and select a note to edit it. Titles are optional and default to `Nota #1`, `Nota #2`, and so on within the session; Ctrl+Enter saves immediately. Setup and breaks remain expandable, and the central area scrolls while the timer stays visible. The general Timeline includes Pomodoros, meetings, notes, and references to saved daily and weekly summaries. General search also matches Pomodoro titles, tags, saved note content, and summary text, and chat can explicitly add a Pomodoro with its notes as context.
- **Recurring Meetings**: Save local-only daily, weekly, or monthly meeting templates with time-zone-aware reminders, title/tags, duration, and a date view. Reminders can start a prepared recording, snooze, dismiss, or open details; recording starts only after you choose Start. No external calendar sync or background-daemon reminders are provided while the app is closed.
- **Unified Tools**: Storage cleanup, batch processing, and data export/import in one convenient tab.
- **Customizable Theme**: Support for Light, Dark, and System themes.

- **Task queue**: See current progress and waiting work, filter recent results or detailed activity, and open related recordings. Pending work is saved and can be started after a restart; activity history is limited to the current session.

## Architecture And Specs

- Architecture notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Architecture guide: [docs/ARCHITECTURE_GUIDE.md](docs/ARCHITECTURE_GUIDE.md)
- Spec Kit feature registry: [specs/README.md](specs/README.md)
- Ordered requests and current functionality: [REQUESTS](specs/REQUESTS.md) · [CURRENT](specs/CURRENT.md)

The session title stays visible and saves when edited. The notes area groups the new, audio and save actions together; recording receives an editable automatic name and has a visible active state. Pomodoro sessions also appear in the sidebar history, open in reusable tabs, and can be marked as favorites or deleted after confirmation. Deleting a completed session keeps its notes. When a daily summary is generated, completed sessions and their notes are included alongside recording summaries, including on days without recordings. Existing summaries can be regenerated to include newer sessions.

When a focus interval or short or long break reaches zero, Pomodoro plays a short sound; disable it in Settings → Automation & notifications if preferred. Pomodoro completion remains available in-app if system tray notifications are unavailable. If the app closes during a focus interval, it offers an explicit complete, resume, or discard choice on the next launch. The timeline hides breaks until **Show breaks** is enabled.

## Installation

### Automated Installation (Recommended)

**Linux / macOS:**
```bash
curl -sSfL https://raw.githubusercontent.com/Hectronic/El-Secretario/main/install.sh | bash
```

**Windows (PowerShell):**
```powershell
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/Hectronic/El-Secretario/main/install.bat" -OutFile "install.bat"; .\install.bat
```

> **Note on OS Integration:** The automated scripts will create a shortcut for El Secretario in your applications menu (Start Menu, Launchpad, or App Drawer) and taskbar. If you ever accidentally delete the shortcut, simply re-run the automated installation script to rebuild it.

### Manual Installation (from source)

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/Hectronic/El-Secretario.git
    cd El-Secretario
    ```

2.  **Create a virtual environment:**
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Install system dependencies (Linux):**
    You may need to install `ffmpeg` and `portaudio` libraries.
    ```bash
    sudo apt-get install ffmpeg portaudio19-dev
    ```

    > **Windows Users:** Please refer to the [Windows Installation Guide](docs/INSTALL_WINDOWS.md).
    > Use Python `3.12` (recommended) or `3.11`. Python `3.14` is currently not compatible with pinned ML dependencies such as `torch==2.5.1`.

## Configuration

Settings groups controls at the top, uses spaced category navigation and adapts help text contrast to light and dark themes. Resizing keeps related controls and actions together. Narrow windows use a category selector so controls keep the available width. Descriptions wrap to accommodate larger system fonts.

To fully utilize the features of El Secretario, you will need to configure the API tokens. You can do this easily via the **🔧 Settings** button on the Welcome screen, or manually in the application settings.

Settings are grouped into **Appearance & language**, **Recording & devices**,
**Transcription & speakers**, **AI & chat**, **Search & knowledge**,
**Automation & notifications**, and **Integrations**. Search by a label or a
term such as “microphone” or “GPU”; use **Advanced settings** to reveal backend,
compute, RAG, prompt, and integration details. Changes stay staged until you
choose **Save settings** or **Discard changes**. The screen identifies settings
that apply immediately, on the next job, or after a restart; RAG initialize,
reload, and reindex remain explicit actions.

1.  **Hugging Face Token**: Required for speaker diarization (identifying who is speaking).
    -   Create a token at: [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
    -   Ensure you have accepted the user conditions for both [`pyannote/speaker-diarization-3.1`](https://huggingface.co/pyannote/speaker-diarization-3.1) and [`pyannote/segmentation-3.0`](https://huggingface.co/pyannote/segmentation-3.0).
    - In Settings → Transcription & speakers, use **Check diarization** to check the entered token and model access. Save token changes before transcribing. If diarization fails, the recording retains its transcript and shows a warning with a link to settings. The check does not run inference or verify GPU availability.

2.  **Gemini API Key**: Required for the AI Assistant (chat) features by default.
    -   Get your API key at: [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

3.  **Ollama**: (Optional) Alternative for AI Assistant features if you prefer to run models locally.
    -   Install [Ollama](https://ollama.com/) on your system.
    -   Ensure the Ollama server is running before starting the app.
    -   You can select your preferred local model (e.g., `llama3`, `mistral`) in **Settings -> AI & chat**.

4.  **Sherpa-ONNX**: (Optional) Alternative local transcription backend.
    -   Install dependencies from `requirements.txt` so the `sherpa-onnx` Python package is available.
    -   Download a compatible offline model to a local directory, for example `models/sherpa-onnx`.
    -   Configure the model directory and model type in **Settings -> Transcription & speakers** if you select `sherpa-onnx` as your transcription option.
    - If the configured local model is missing, El Secretario can automatically download the default official `sherpa-onnx-whisper-tiny` archive on first use.

    ### Auto-Updater

    El Secretario features a transparent, cross-platform auto-update system that checks for updates on startup.

    - **How it works:** When launched, the application fetches the latest commits from `origin/main` on a 3-second connection timeout. If updates are found, it pulls them down and installs any dependency changes from `requirements.txt` before starting the main interface.
    - **Background Checks:** You can manually check for updates in **Settings -> Automation & notifications**.
    - **Disabling Auto-Updates:** If you are a developer working on local changes, you can disable the auto-updater by:
    - Unchecking **Check for updates on startup** in **Settings -> Automation & notifications**.
    - Setting the environment variable `DISABLE_AUTO_UPDATE=1` or `DISABLE_AUTO_UPDATE=true` in your terminal environment.

    ## Usage

1.  **Run the application:**
    ```bash
    ./run.sh
    ```

2.  **Start Recording**: Click the microphone icon to start recording.
3.  **Import Audio**: Use the import button to add existing audio files.
4.  **Chat**: Open a recording or a collection to start chatting with your data.
    The chat shows selected context before sending. Use **Enter** to send and
    **Shift+Enter** to add a line; starter suggestions only fill the composer.
    Pending requests can be cancelled, failed requests can be retried or edited,
    and completed answers include copy/follow-up actions. Sources are grouped
    with their answer and stay collapsed until you open them.
    Search saved chats locally by title or message from the chat-history sidebar.
5.  **Edit Recordings**: Right-click a recording in the history list or on an open recording tab and choose the duplicate editor option. Use the **Audio Edit** controls to mark a start and end time, trim the clip, and let the app retranscribe the result.
6.  **Active Chat Context Sidebar**: When a chat tab is active, edit its context in the app's right sidebar. The chat's Edit context action opens the section; switching tabs shows the selected chat's context. Floating chats open a temporary editor.

**Note:** the current editor is time-marker based (`start`/`end` plus playhead buttons). It does not yet provide a waveform or drag-selection timeline.

## Running Tests

Run tests with the project virtual environment to avoid global Python mismatches:

```bash
./venv/bin/pip install -r requirements.txt
./venv/bin/python -m pytest -q
```

You can also use:

```bash
./run_with_test.sh
```

GitHub Actions runs this full test suite automatically on Ubuntu, Windows, and macOS for every pull request.

## Windows Transcription Stability

- On Windows, transcription now retries automatically with safer backend profiles when the isolated Whisper subprocess crashes (for example exit code `3221225477`).
- If a CUDA profile fails, El Secretario falls back to CPU profiles automatically before reporting an error.
- If native crashes persist, El Secretario retries automatically with smaller Whisper models (`large-v3` -> `medium` -> `base`).
- Dependencies pin `ctranslate2<4.7` on Windows to avoid known native crashes in newer builds.
- If all faster-whisper attempts crash on Windows, El Secretario uses an `openai-whisper` compatibility fallback.
- Transcription backend is configurable in Settings (`auto`, `faster-whisper`, `openai-whisper`).
- The shared transcription model selector is available across the application and now also supports `sherpa-onnx` for fully local inference.
- Sherpa-ONNX settings also support automatic first-run model download and a configurable archive URL.
- When a fallback path succeeds, El Secretario stores the working transcription configuration in Settings automatically.
- faster-whisper uses voice activity detection to skip long silent regions and a beam size of 3 for faster inference; long jobs continue to run in isolated, cancellable subprocesses.
- RAG auto-indexing is configurable in Settings (`auto_index_rag`) and enabled by default (`true`).
- On Windows, RAG indexing/search operations are isolated in subprocesses by default to reduce native Chroma crashes.
- The Welcome tab now adapts better to low-height Windows screens with an automatic compact layout and vertical scrolling when needed.
- The Recording in Progress tab now also adapts to low-height screens with vertical scrolling and an automatic compact mode.

## Data Export/Import

El Secretario allows you to export all your data (recordings, transcriptions, notebooks, chat sessions) to a JSON file and import it back on another installation.

### Exporting Data
1. Click **⚙️ Tools** from the Welcome screen
2. Go to the **📦 Data** tab
3. Click **Export All Data** and choose a location

**Note:** Audio files are NOT exported, only transcriptions and metadata.

### Importing Data
1. Go to **⚙️ Tools** → **📦 Data** tab
2. Click **Import Data** and select an exported JSON file
3. The system will automatically detect and skip duplicates

## License

This project is licensed under the GNU General Public License v3.0 - see the [LICENSE](LICENSE) file for details.

## Copyright

Copyright (C) 2026 Héctor Álvarez López <hectoralvarez.me>
