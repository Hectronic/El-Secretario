# Implementation Plan: Summaries and Queueing

## Pomodoros en resúmenes diarios (REQ-034.4, 2026-12-09)

El generador incorpora sesiones completadas, duración y notas de la fecha y etiquetas seleccionadas; también descubre días sin grabaciones. El detalle de propiedad, pruebas focalizadas e integración Qt/SQLite y suite completa se registra en [el plan de SPEC-034](../034-pomodoro-timeline/plan.md). El contenido de un resumen existente solo cambia al regenerarlo.

**Branch**: `011-summaries-queue` | **Status**: Implemented

Summary generation lives in `src/app/summaries/`; queue lifecycle in `src/app/summary_queue/`; Qt adapters remain compatible façades.

## Experiencia de cola (REQ-011.1, 2026-11-13)

Rama `042-task-queue-experience`, Linux, `.venv`, Qt `offscreen`. Se conserva el gestor secuencial y se reorganiza la vista en trabajo actual, espera y actividad; filtros, selección por identidad y acciones accesibles evitan confundir trazas con resultados. El gestor conserva en memoria el último estado/progreso del trabajo activo, ofrece el arranque explícito de pendientes restaurados y emite cambios al rotar el historial de 300 entradas. La navegación delega en la acción existente de ventana. La interfaz presenta su ámbito de sesión y se desplaza en tamaños compactos; etiquetas en español, asturiano e inglés según `QLocale.system()`. Los mensajes de proveedores no se traducen automáticamente.

Propietarios: `src/ui/queue_management_widget.py`, `src/ui/summary_queue/view_text.py`, `src/ui/summary_queue/manager.py`, `src/app/summary_queue/execution.py` y `src/ui/main_window/summary_queue_status.py`. No se han movido archivos existentes ni se cambia el contrato de persistencia, cancelación o políticas de STT.

Pruebas focalizadas: 115 passed.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest tests/test_queue_management_widget.py tests/ui/summary_queue tests/app/summary_queue tests/test_summary_queue.py tests/ui/main_window/test_summary_queue_status.py -q
```

Integración: 14 passed.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest tests/integration/test_queue_management_experience.py tests/test_summary_task_queue_integration.py tests/integration/test_batch_process_queue_lifecycle.py tests/integration/test_calendar_selection_sync.py -q
```

`tests/integration/test_queue_management_experience.py` ejerce cola y señales Qt reales con SQLite temporal: progreso al abrir la vista, selección por identidad, orden y eliminación persistidos, arranque de pendientes restaurados, actualización al rotar historial y navegación mediante la ventana. Los workers STT son dobles deterministas; las pruebas existentes ejercitan persistencia de resultados y continuación. El tamaño 680 × 540 se verificó en Qt offscreen; falta comprobar apariencia, navegación y lector de pantalla en escritorios nativos.

Suite completa: 1074 passed, 1 skipped (bandeja no disponible), 11 subtests passed, 126.58 segundos:

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q
```

Límites: el historial es de sesión y está acotado; las tareas activas no se recuperan automáticamente tras reiniciar. El modo oscuro y el uso con fuente grande siguen pendientes de verificación manual nativa.

Después de la colección de la suite se ajustaron las aserciones de la vista para que no dependan del idioma del sistema; `QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest tests/test_queue_management_widget.py -q` pasó con 10 tests. Los archivos de producción no cambiaron después de iniciar la suite completa.

## Recuperación tras fallo de arranque (REQ-011.2, 2026-12-09)

Linux, `.venv`, Qt `offscreen`. `src/ui/summary_queue/worker_runtime.py` programa la finalización de la tarea fallida en el bucle Qt, conservando la protección frente a cancelaciones y evitando recursión. La integración en `tests/integration/test_queue_management_experience.py` comprueba el fallo notificado y la continuación hasta persistir la siguiente transcripción en SQLite. Las pruebas de RAG utilizan directorios temporales para no dejar la caché SQLite en el repositorio. No se han movido archivos.

Pruebas focalizadas: 130 passed.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/ui/summary_queue tests/app/summary_queue tests/test_queue_management_widget.py tests/test_summary_queue.py tests/ui/main_window/test_summary_queue_status.py tests/integration/test_queue_management_experience.py tests/test_summary_task_queue_integration.py tests/integration/test_batch_process_queue_lifecycle.py tests/integration/test_rag_engine_contract.py
```

Suite completa: 1075 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 125.75 segundos.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q
```

Siguen pendientes las comprobaciones manuales de apariencia, fuentes grandes y lector de pantalla en escritorios nativos.
