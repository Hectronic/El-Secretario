# SPEC-011: Summaries And Background Queue

Status: Implemented
Owner: TBD
Last updated: 2026-09-10

## Problem

Users need long-running AI and transcription work to run sequentially, visibly, and safely without blocking the desktop UI. Summary generation, task extraction, transcription retries, and RAG reindexing must share a consistent queue contract.

## Scope

- In scope: recording summaries, daily summaries, weekly summaries, task extraction, queued transcription, RAG reindexing, deduplication, cancellation, progress/status updates, retry wait state, and session history.
- Out of scope: provider-specific AI prompting, STT model internals, UI rendering of queue rows, and database schema redesign.

## User Stories

- As a user, I want queued AI work to run one item at a time so that heavy jobs do not compete unpredictably.
- As a user, I want duplicate jobs skipped so that repeated clicks do not create redundant work.
- As a user, I want progress, status, and history so that I can understand what the app is doing.
- As a user, I want queued transcription to respect my configured backend/device/runtime settings.
- As a user, I want recording summaries to chain task extraction when appropriate so that action items appear automatically.

## Acceptance Criteria

- Given a recording summary is queued, when it completes, then the recording summary is persisted and task extraction is queued for that record.
- Given task extraction returns a JSON list, when it completes, then generated tasks are persisted as AI-generated tasks for the source record.
- Given task extraction is requested for a record with existing AI tasks, when force is false, then the request is skipped.
- Given a queued transcription completes outside batch processing, when text is persisted, then a recording summary is queued.
- Given a queued transcription completes from batch processing, when text is persisted, then no summary is chained automatically.
- Given a queued transcription fails with a fatal subprocess timeout or crash, when the queue handles the error, then the task is marked skipped and the next queued task starts.
- Given batch processing encounters a fatal transcription timeout or crash, when the item is reloaded or updated in the UI, then it is shown as skipped and the batch continues with later items.
- Given RAG reindexing runs, when eligible records are found, then each record's AI text is indexed with title/date/tags/type metadata.
- Given a duplicate task is queued or already running, when the same dedupe key is requested, then the duplicate request is skipped.
- Given a worker emits retry wait state, when the queue receives it, then wait state and status signals are emitted.
- Given Gemini returns a quota or rate-limit error, when queued AI work handles the failure, then it stops retrying immediately so the exhausted API key is not consumed further.

## Architecture Notes

- Qt adapter: `src/ui/summary_task_queue.py` owns Qt signals, `QThread` wiring, worker lifecycle, cancellation, and UI-facing queue state.
- Application helpers: `src/app/summary_queue/helpers.py` owns non-Qt helper logic for task extraction parsing and audio duration probing.
- Task factories: `src/app/summary_queue/tasks.py` owns queue task payload construction, source normalization, and dedupe key calculation.
- Task admission: `src/app/summary_queue/admission.py` owns task validation, extraction-title resolution, and submission policy without depending on Qt.
- Queue history: `src/app/summary_queue/history.py` owns session history storage, newest-first projection, and consecutive status-trace deduplication.
- Queue execution state: `src/app/summary_queue/state.py` owns pending ordering, deduplication, and active-task transitions without depending on Qt.
- RAG reindexing: `src/app/summary_queue/rag_reindex.py` owns candidate selection, existing-index checks, metadata building, and the indexing loop.
- Runtime/thread helpers: `src/app/summary_queue/runtime.py` owns worker stop/cleanup utilities, retry-wait message shaping, and runtime stats aggregation.
- Retry wait state: `src/app/summary_queue/wait_state.py` owns retry countdown transitions while the Qt adapter owns timer scheduling and signals.
- Qt thread wrappers: `src/app/summary_queue/threads.py` owns `RAGReindexThread` so `src/ui/summary_task_queue.py` stays focused on adapter orchestration.
- Completion handling: `src/app/summary_queue/completion.py` owns post-worker persistence and returns actions for the Qt adapter to apply.
- Completion-action policy: `src/app/summary_queue/completion_actions.py` dispatches normalized follow-ups and the recording-summary-to-task-extraction chain without depending on Qt.
- Worker config: `src/app/summary_queue/workers.py` owns transcription worker kwargs preparation from settings and queued task data.
- Worker creation: `src/app/summary_queue/worker_factory.py` owns per-task worker construction and task-type specific signal hookups.
- Worker signal wiring: `src/app/summary_queue/worker_signals.py` owns common worker signal wiring (`error`, `finished`, optional status/retry).
- Worker start lifecycle: `src/app/summary_queue/worker_lifecycle.py` owns the queue-start lifecycle for current-worker set, started events, history append, queue-state emit, and start.
- Worker outcomes: `src/app/summary_queue/execution.py` owns worker completion,
  fatal-error skip policy, status traces, retry-wait state, completion cleanup, and
  sequential continuation. `SummaryTaskQueueManager` remains the Qt-signal façade.
- Queue widget presentation/actions: `src/app/summary_queue/presentation.py` and `src/app/summary_queue/actions.py` own UI-facing formatting/snapshots and queue action orchestration extracted from `QueueManagementWidget`.
- Main-window queue presentation: `src/ui/main_window/summary_queue_status.py` owns the status bar, queue-tab opening, queue-signal subscriptions, progress/status rendering, and refresh of affected open views. `MainWindow` keeps compatibility delegates for existing callers.
- Summary view: `src/ui/summary_viewer.py` remains the compatible Qt shell, while
  `src/ui/summaries/views.py` owns daily/weekly composition,
  `src/ui/summaries/widgets.py` owns reusable summary rows/markdown rendering,
  `context.py` owns date/tag and chat-context construction, and `refresh.py` owns
  daily/weekly task and recording refresh policy.
- Startup scheduling: `src/ui/main_window/runtime_startup.py` owns opt-in scheduling of the prior weekly or latest missing daily summary. `MainWindow` keeps compatibility delegates used by bootstrap.
- Daily summary shortcut: `src/ui/main_window/runtime_startup.py` also owns the current-day summary queue request emitted by the welcome screen.
- Persistence: summary workflows accept an injected aggregate persistence port; `src/database.py` remains the compatible default facade while repositories under `src/persistence/` own the aggregate implementations.
- Batch UI: `BatchProcessWidget`, `SummaryBatchWidget`, and `TaskBatchWidget` accept the same injected persistence port. `src/ui/batch_process/` owns transcription-batch queue state and request construction while `BatchProcessWidget` remains its Qt façade.
- Summary batch policy: `src/ui/summary_batch/actions.py` owns pending-count queries, weekly date expansion, recording-text composition, and central-queue submission while `SummaryBatchWidget` remains the UI/generator façade.
- Summary generation: `src/summary_generator.py` is the compatible Qt `QThread`
  adapter for signals, validation, retries, and cancellation.
  `src/app/summaries/generation.py` owns date/week planning, prompt composition,
  provider invocation, and persistence through an injected port.
- Workers/integrations: `src/ai_assistant.py`, `src/ai_provider.py`,
  `src/worker_components/transcriber_thread.py`, and RAG engine integrations
  provide the remaining long-running work.
- AI provider retry policy: `src/ai_provider.py` retries cloud-provider transient failures conservatively and treats Gemini quota/rate-limit errors as terminal for the current operation.
- Platform constraints: queued transcription must preserve backend, device, compute type, `force_cpu`, diarization, and CUDA cleanup policy.

## Test Plan

- Unit: helper parsing, audio-duration fallback, dedupe keys, queue history, skip behavior, AI provider retry policy.
- Integration: summary-to-task chaining, queued transcription persistence, queue widget updates, RAG reindex worker.
- Integration contracts: `tests/test_summary_task_queue_integration.py` covers queued transcription and summary/task chaining with real SQLite and fake worker boundaries; `tests/test_recording_flow.py` covers capture-tab handoff; `tests/integration/test_persistence_ports.py` covers injected persistence across batch widgets; `tests/integration/test_batch_process_queue_lifecycle.py` covers a real SQLite transcription batch through Qt queue signals; `tests/integration/test_calendar_selection_sync.py` covers calendar admission through the queue to a persisted daily summary; and `tests/integration/test_summary_viewer_persistence.py` covers persisted weekly recordings/tasks through the viewer into emitted chat context.
- The summary-viewer integration also covers daily task-snapshot refresh after a
  viewer content update. GitHub PR CI runs `tests/integration/` as an explicit
  gate on Windows, Ubuntu, and macOS before the full suite.
- UI: queue management widget reflects current/pending/history state.
- Manual: run a real queued summary, task extraction, transcription, and RAG reindex on Ubuntu and Windows before release.

## Documentation

- Feature registry: `specs/README.md`.
- Architecture: `docs/ARCHITECTURE.md`.

## Refactor Notes

- 2026-05-10: extracted pure helper functions from `src/ui/summary_task_queue.py` to `src/app/summary_queue/helpers.py` while preserving compatibility aliases in the Qt adapter.
- 2026-05-11: extracted queue task factories and dedupe key logic from `src/ui/summary_task_queue.py` to `src/app/summary_queue/tasks.py`.
- 2026-05-11: extracted queue session history and status-trace deduplication from `src/ui/summary_task_queue.py` to `src/app/summary_queue/history.py`.
- 2026-05-11: extracted RAG reindex candidate selection and indexing loop from `RAGReindexThread` to `src/app/summary_queue/rag_reindex.py`.
- 2026-05-11: extracted post-worker persistence and completion actions from `_on_worker_completed` to `src/app/summary_queue/completion.py`.
- 2026-05-11: extracted transcription worker kwargs preparation from `_start_next_if_idle` to `src/app/summary_queue/workers.py`.
- 2026-05-11: fatal transcription subprocess timeouts and crashes are now marked as skipped in the central queue so later tasks continue immediately.
- 2026-05-11: batch processing now renders fatal transcription errors as skipped in the UI and continues to later items.
- 2026-05-12: batch processing progress now advances on terminal success, failure, or skip so the UI reflects finished work instead of only successful completions.
- 2026-05-12: batch processing now requires the central queue; the legacy direct transcription path was removed so all heavy work goes through the unified queue.
- 2026-05-12: queue observability now includes runtime metrics (`running`, `pending`, `queued`, `finished`, `failed`, `skipped`) exposed by the queue manager and rendered in the queue management widget.
- 2026-05-13: extracted queue runtime helpers (`stop_worker`, cleanup, retry-wait state shaping, runtime stats aggregation) to `src/app/summary_queue/runtime.py`.
- 2026-05-13: moved `RAGReindexThread` from `src/ui/summary_task_queue.py` to `src/app/summary_queue/threads.py` to reduce Qt thread wiring in the UI adapter.
- 2026-05-14: extracted queue action/presentation logic from `src/ui/queue_management_widget.py` to `src/app/summary_queue/actions.py` and `src/app/summary_queue/presentation.py`, including consolidated queue snapshots.
- 2026-05-14: extracted worker creation from `SummaryTaskQueueManager._start_next_if_idle` to `src/app/summary_queue/worker_factory.py`.
- 2026-05-14: extracted common worker signal wiring from `SummaryTaskQueueManager._start_next_if_idle` to `src/app/summary_queue/worker_signals.py`.
- 2026-05-14: extracted queue worker start lifecycle from `SummaryTaskQueueManager._start_next_if_idle` to `src/app/summary_queue/worker_lifecycle.py`.
- 2026-05-27: reduced cloud AI retry attempts and made Gemini quota/rate-limit errors terminal so exhausted API keys fail fast instead of retrying repeatedly.
- 2026-08-29: moved summary queue status and completion-view synchronization from `src/ui/main_window/__init__.py` to `src/ui/main_window/summary_queue_status.py`, preserving the `MainWindow` API used by startup and existing UI integrations.
- 2026-08-30: moved startup summary scheduling from `src/ui/main_window/__init__.py` to `src/ui/main_window/runtime_startup.py`, preserving its opt-in settings and bootstrap order.
- 2026-08-31: moved the welcome-screen current-day summary request to `src/ui/main_window/runtime_startup.py` while preserving its queue payload.
- 2026-09-05: moved completion follow-up dispatch and the recording-summary task-extraction chain out of `SummaryTaskQueueManager` into `src/app/summary_queue/completion_actions.py`.
- 2026-09-05: moved sequential queue state and deduplication out of `SummaryTaskQueueManager` into `src/app/summary_queue/state.py`, retaining compatible private views for existing integrations.
- 2026-09-05: moved retry-wait countdown transitions out of `SummaryTaskQueueManager` into `src/app/summary_queue/wait_state.py`.
- 2026-09-05: moved queue task admission and validation out of `SummaryTaskQueueManager` into `src/app/summary_queue/admission.py`.
- 2026-09-06: made `SummaryGenerator` accept injected persistence so summary workflows can migrate incrementally away from direct `DBManager` construction.
- 2026-09-07: moved worker outcome orchestration from `SummaryTaskQueueManager` to
  `src/app/summary_queue/execution.py`, retaining the manager's public signals and
  compatible private hooks.
- 2026-09-08: moved summary-viewer query refresh and weekly chat-context policy to
  `src/ui/summaries/`, retaining `SummaryViewerWidget` as the visual façade.
- 2026-09-09: moved active daily/weekly composition and reusable summary widgets
  into `src/ui/summaries/`, retaining compatible viewer methods for extensions.
- 2026-09-08: moved transcription-batch queue lifecycle state and request creation
  to `src/ui/batch_process/`, retaining `BatchProcessWidget` as the Qt façade.
- 2026-09-08: moved summary-batch counts, weekly payload construction, and queue
  submission to `src/ui/summary_batch/`, retaining `SummaryBatchWidget` as the UI
  and legacy-generator façade.
- 2026-09-10: moved the Qt queue manager from `src/ui/summary_task_queue.py` to
  `src/ui/summary_queue/manager.py` and extracted worker construction/startup to
  `src/ui/summary_queue/worker_runtime.py`. The former module is now the stable
  compatibility import for `SummaryTaskQueueManager` and its historic helpers.
- 2026-09-10: moved recording/daily/weekly planning, prompt construction,
  provider invocation, and persistence from `SummaryGenerator` into
  `src/app/summaries/generation.py`. `src/summary_generator.py` retains the
  compatible Qt thread, signals, validation, retry forwarding, and cancellation.

## Open Questions

- Follow-up candidate: define a dedicated queue-task contract (`SPEC-015` or the
  next available spec) to migrate worker-facing task dictionaries to dataclasses.
  This must be an explicit compatibility migration covering queue admission,
  workers, completion handling, persistence actions, and external integrations;
  do not fold it into maintenance changes to the Qt adapter.
- Should RAG reindexing eventually move from `src/app/summary_queue/rag_reindex.py` to a broader RAG service package if non-queue callers need it?

## Living implementation reference

Reviewed: 2026-10-22. Generación y cola de resúmenes diarios/semanales con persistencia y recuperación.

- Owner: [src/app/summary_queue](../../src/app/summary_queue).
- Existing coverage: [tests/integration/test_summary_generation_service.py](../../tests/integration/test_summary_generation_service.py); execution results and remaining validation belong in `plan.md`.
- Request: [REQ-011](../REQUESTS.md); current feature map: [CURRENT.md](../CURRENT.md).
- Requirements and acceptance examples above describe the contract; proposed timings or resource targets require measured evidence before being treated as guarantees.

## Experiencia de cola de tareas (REQ-011.1)

El resumen diario incorpora las sesiones Pomodoro completadas en la fecha elegida, su duración y sus notas de texto y transcripciones disponibles. Las notas de audio sin transcripción se identifican como tales. Se respetan las etiquetas de la sesión y se pueden generar resúmenes para días con Pomodoros aunque no haya grabaciones. Los resúmenes existentes se regeneran mediante las acciones ya disponibles (REQ-034.4).

La vista prioriza el trabajo actual, su último estado y progreso conocidos, las tareas en espera y los resultados recientes. Al abrirla durante una tarea activa se recupera el último progreso comunicado por el gestor, con progreso indeterminado cuando aún no se conoce. Los detalles muestran metadatos del trabajo sin incluir el texto completo enviado al proveedor.

La actividad muestra por defecto resultados, errores, avisos, omisiones y cancelaciones. Los filtros permiten ver solo problemas o toda la actividad, incluidas las trazas; al seleccionar un evento se muestran sus detalles. Los contadores y el historial describen hasta los últimos 300 eventos de la sesión, no un registro histórico permanente. Las tareas en espera se guardan en SQLite y pueden iniciarse explícitamente desde la vista si la cola está inactiva; el trabajo en curso y la actividad de sesión no se recuperan al reiniciar.

La selección de una tarea en espera se conserva por identidad al cambiar el orden de la cola. Los controles se habilitan según el estado y distinguen iniciar, detener el trabajo actual, quitar tareas en espera y detener todo. Desde una tarea actual, pendiente o un evento que tenga `record_id` válido se puede abrir la grabación mediante la acción existente de ventana. La vista se desplaza en ventanas compactas y sus etiquetas admiten español, asturiano e inglés según el idioma del sistema; los mensajes procedentes de workers o proveedores conservan su idioma original.

La presentación pertenece a `src/ui/queue_management_widget.py` y `src/ui/summary_queue/view_text.py`; el último estado visible y la reanudación explícita de pendientes pertenecen a `src/ui/summary_queue/manager.py`. `src/app/summary_queue/execution.py` notifica nuevas trazas incluso cuando el historial circular está lleno. La cola secuencial y sus señales, persistencia y contratos de cancelación se mantienen. La integración Qt/SQLite está cubierta por [test_queue_management_experience.py](../../tests/integration/test_queue_management_experience.py); los resultados y límites de validación están en [plan.md](plan.md).

Si falla la creación o el arranque de un worker, se informa del fallo, se libera el estado de la tarea y la cola continúa con las tareas pendientes sin recursión. Una cancelación anterior a la limpieza diferida no debe afectar a otra tarea.
