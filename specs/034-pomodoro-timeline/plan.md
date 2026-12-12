# Implementation Plan: Pomodoro Sessions And Activity Timeline

## Desplazamiento en CI (REQ-034.10, 2026-12-11)

El [run 48754105983](https://github.com/Hectronic/El-Secretario/actions/runs/48754105983) falló en macOS y Ubuntu porque una prueba suponía que `ensureWidgetVisible` desplazaría la barra aunque el campo ya pudiera estar visible. La integración usa ahora la barra real para desplazar hasta el final y comprueba la posición del contenido en el viewport, el tamaño de la ventana y el temporizador. Esa primera corrección solo modificó la prueba. En Linux, `.venv`, Qt offscreen, `QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/integration/test_pomodoro_timeline_flow.py tests/integration/test_pomodoro_main_window.py tests/app/pomodoro` terminó con 32 passed en 10.92 s.

El mismo run falló en Windows porque el reloj ampliaba el ancho mínimo de la ventana al pasar de inactivo a activo. Se reprodujo localmente con fuente grande comprobando el ancho mínimo y se ajustó el tamaño del texto al espacio disponible en `src/ui/pomodoro/widget.py`. La integración verifica también que el texto cabe al reducir el ancho. En Linux, `.venv`, Qt offscreen, el comando focalizado anterior terminó con 33 passed en 10.27 s. `QT_SCALE_FACTOR=2 QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/integration/test_pomodoro_timeline_flow.py::test_expanded_pomodoro_options_scroll_without_resizing_window tests/integration/test_pomodoro_timeline_flow.py::test_pomodoro_timer_text_does_not_widen_window_with_large_font` terminó con 2 passed en 1.61 s. La suite completa `QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q` terminó con 1094 passed, 1 skipped y 11 subtests passed en 147.16 s.

El [run 48756654984](https://github.com/Hectronic/El-Secretario/actions/runs/48756654984) validó el commit `4393036`: macOS y Ubuntu terminaron con éxito, y la integración de Windows pasó; la suite completa de Windows seguía ejecutándose al registrar esta evidencia. Sigue pendiente revisar visualmente el reloj en escritorios nativos.

## Avisos sonoros por fase (REQ-034.9, 2026-12-11)

`src/ui/main_window/productivity.py` solicita un sonido solo cuando la señal periódica detecta el agotamiento de una fase; `src/ui/pomodoro/alerts.py` reproduce tonos WAV locales de concentración y descanso de forma asíncrona y usa el aviso del sistema como alternativa. `src/ui/settings/productivity_panel.py` y `src/ui/settings/catalog.py` gestionan `pomodoro/sound_enabled`, activado por defecto e independiente de la bandeja. Los recursos están en `resources/sounds/` y se incluyen en `scripts/build/ElSecretario.spec`. No se movieron archivos existentes.

La integración `tests/integration/test_pomodoro_timeline_flow.py` comprueba con señales Qt, SQLite temporal y reloj determinista concentración, pausa, ambos descansos, cancelación, finalización anticipada, preferencia desactivada y fallo del dispositivo; el reproductor de audio externo se sustituye por dobles. `tests/ui/pomodoro/test_alerts.py` comprueba carga asíncrona, WAV y alternativa sin dispositivo. Linux, `.venv`, Qt offscreen: 57 passed en 13.20 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/ui/pomodoro/test_alerts.py tests/ui/settings/test_productivity_panel.py tests/ui/settings/test_settings_experience.py tests/integration/test_settings_experience.py tests/app/pomodoro tests/integration/test_pomodoro_timeline_flow.py tests/integration/test_pomodoro_main_window.py
```

Suite completa: 1093 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 142.25 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q
```

Pendiente: comprobar audibilidad y empaquetado con dispositivos y escritorios reales de Windows, Ubuntu y macOS. El aviso del sistema depende de la configuración de sonido del equipo.

## Acciones visuales de notas (REQ-034.8, 2026-12-10)

`src/ui/pomodoro/widget.py` agrupa nueva nota, grabación y guardado en una barra compacta; `src/ui/pomodoro/note_styles.py` define colores y estados de interacción. Al grabar, el control cambia a rojo y ofrece cancelar. No se movieron archivos existentes. Las capturas Qt offscreen de los temas claro y oscuro se inspeccionaron a 800 × 700; sigue pendiente la revisión en escritorios nativos, fuentes grandes y dispositivos reales.

En Linux, `.venv`, Qt offscreen, la integración `tests/integration/test_pomodoro_timeline_flow.py` comprueba la agrupación, los estados de grabación, señales Qt, persistencia SQLite y continuidad del temporizador usando un doble de audio. Pruebas focalizadas: 35 passed y 3 subtests passed.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/integration/test_pomodoro_timeline_flow.py tests/integration/test_pomodoro_main_window.py tests/test_theme.py tests/app/pomodoro
```

Suite completa: 1089 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 143.54 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q
```

## Favoritos y borrado en la barra lateral (REQ-034.7, 2026-12-10)

La migración aditiva de `src/persistence/schema.py` incorpora `is_favorite` con valor predeterminado cero sin perder sesiones existentes; `src/persistence/productivity.py` guarda y filtra favoritos. `src/ui/main_window/sidebar_history.py` y `src/ui/component_widgets/rows.py` presentan estrella y papelera, y `src/ui/main_window/layout.py` conecta correctamente el filtro de favoritos. El borrado confirmado se centraliza en `src/ui/main_window/productivity.py`; conserva notas y borradores, cierra el detalle y `src/app/pomodoro/service.py` limpia una sesión completada borrada. Las sesiones activas no se pueden borrar. No se movieron archivos.

La integración `tests/integration/test_pomodoro_main_window.py` verifica con señales Qt y SQLite real la estrella, filtro, confirmación, borrado, notas, borrador y recuperación ante error. `tests/persistence/test_productivity_repository.py` verifica una base antigua, migración repetida y persistencia de favoritos. Linux, `.venv`, Qt offscreen: 46 pruebas focalizadas aprobadas con:

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/persistence/test_productivity_repository.py tests/integration/test_pomodoro_main_window.py tests/integration/test_sidebar_content_persistence.py tests/integration/test_pomodoro_timeline_flow.py tests/ui/main_window/test_sidebar_content.py tests/app/pomodoro
```

Suite completa: 1089 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 132.74 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q
```

Pendiente: revisión visual y accesibilidad en escritorios nativos.

## Acciones directas de notas y pestañas (REQ-034.5 y REQ-034.6, 2026-12-10)

En `src/ui/pomodoro/widget.py`, el título de la sesión permanece visible y se guarda al editarlo; la grabación de audio se inicia desde el área de notas y recibe un nombre automático editable después. `src/app/pomodoro/service.py` y `src/persistence/productivity.py` conservan la edición del título si la sesión termina durante ella y sincronizan el evento de cronología. `src/ui/pomodoro/detail.py` presenta sesiones completadas en pestañas reutilizables; `src/ui/main_window/productivity.py` conecta la navegación y el borrado. No se movieron archivos existentes.

En Linux, `.venv`, Qt offscreen, las integraciones `tests/integration/test_pomodoro_timeline_flow.py` y `test_pomodoro_main_window.py` usan SQLite temporal y señales Qt reales para comprobar visibilidad, grabación directa con doble de audio, guardado del título tras terminar, coherencia de cronología y apertura/reutilización de la pestaña desde la barra. Focalizadas: 75 passed en 13.05 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/integration/test_pomodoro_timeline_flow.py tests/integration/test_pomodoro_main_window.py tests/integration/test_sidebar_content_persistence.py tests/integration/test_summary_generation_service.py tests/app/pomodoro tests/persistence tests/ui/main_window/test_sidebar_content.py
```

Suite completa: 1087 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 139.39 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q
```

Pendiente: comprobar la experiencia visual, navegación y grabación con dispositivos reales en escritorios nativos.

## Historial lateral y resumen diario (REQ-034.4, 2026-12-09)

Linux, `.venv`, Qt offscreen. `src/ui/main_window/sidebar_history.py`, `history_navigation_actions.py`, `history_tags_actions.py` y `productivity.py` integran sesiones activas y completadas con sus filtros, navegación y refresco; `src/persistence/productivity.py` consulta las sesiones y `src/ui/component_widgets/rows.py` las representa. `src/app/summaries/generation.py`, `src/persistence/summaries.py` y `src/ui/summary_batch/actions.py` incluyen sesiones completadas y sus notas en resúmenes diarios y detectan días sin grabaciones. No se movieron archivos.

Las integraciones `tests/integration/test_sidebar_content_persistence.py`, `test_pomodoro_main_window.py` y `test_summary_generation_service.py` comprueban orden, filtros y señales Qt, persistencia SQLite, resúmenes mixtos, solo Pomodoro y ejecución de la cola real; el proveedor IA es un doble determinista. Focalizadas: 54 passed.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/integration/test_summary_generation_service.py tests/integration/test_sidebar_content_persistence.py tests/integration/test_pomodoro_main_window.py tests/integration/test_pomodoro_timeline_flow.py tests/app/summaries tests/ui/main_window/test_sidebar_content.py tests/ui/main_window/test_sidebar_actions.py tests/ui/summary_batch/test_actions.py tests/persistence/test_summaries_repository.py tests/test_summary_generator_logic.py
```

Suite completa: 1086 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 140.15 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q
```

Pendiente: revisión visual nativa de la barra y validación con proveedor IA real. Los resúmenes ya guardados se regeneran mediante las acciones existentes, no automáticamente.

## Notas durante la sesión (REQ-034.1, 2026-12-09)

Linux, `.venv`, Qt `offscreen`, rama `043-pomodoro-focus-notes`. El editor visible de `src/ui/pomodoro/widget.py` guarda texto automáticamente, permite seleccionar y editar notas y conserva el borrador si fallan el cambio de nota o el cierre de pestaña. `src/persistence/productivity.py` asigna nombres por sesión y actualiza la nota y su cronología en una transacción; `src/ui/pomodoro/note_labels.py` localiza los nuevos textos. `src/ui/main_window/tab_lifecycle.py` consulta si puede cerrarse la pestaña. No se movieron archivos existentes.

La integración `tests/integration/test_pomodoro_timeline_flow.py` ejercita señales Qt y SQLite reales para guardado, numeración, cambio y edición de nota, reapertura, búsqueda, edición del título de una nota de audio y fallo de persistencia sin detener el temporizador. Solo se sustituyen los bordes de audio. Validación focalizada: 64 passed en 9.81 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/integration/test_pomodoro_timeline_flow.py tests/integration/test_pomodoro_main_window.py tests/app/pomodoro tests/persistence tests/test_spec_registry.py
```

Suite completa: 1078 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 127.05 s.

```bash
QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q
```

Pendiente: comprobar disposición, accesibilidad y atajos en escritorios nativos, especialmente con fuentes grandes. Las notas de audio mantienen su reproducción existente desde la cronología.

## Desplegables de Pomodoro (REQ-034.2, 2026-12-09)

Los controles de configuración y audio usan botones Qt con flecha que cambia al abrir o cerrar; el contenido permanece oculto mientras están plegados. La integración usa Qt y SQLite reales para comprobar visibilidad y activación mediante espacio, y mantiene la cobertura del inicio desde Bienvenida. No se movieron archivos.

En Linux, `.venv`, Qt offscreen, `QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/integration/test_pomodoro_timeline_flow.py tests/integration/test_pomodoro_main_window.py tests/app/pomodoro` terminó con 27 passed. `QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q` terminó con 1079 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 125.01 s. Sigue pendiente verificar la presentación y el foco en escritorios nativos.

## Desplazamiento central (REQ-034.3, 2026-12-09)

La vista Pomodoro mantiene el temporizador y los controles principales fijos y desplaza configuración y notas en `src/ui/pomodoro/widget.py`. La integración `tests/integration/test_pomodoro_timeline_flow.py::test_expanded_pomodoro_options_scroll_without_resizing_window` usa una ventana Qt real y SQLite temporal para comprobar tamaño, desplazamiento y continuidad del temporizador. No se movieron archivos. En Linux, `.venv`, Qt offscreen, `QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q tests/integration/test_pomodoro_timeline_flow.py tests/integration/test_pomodoro_main_window.py tests/app/pomodoro` dio 28 passed; `QT_QPA_PLATFORM=offscreen PYTHONUNBUFFERED=1 ./.venv/bin/python -m pytest -q` dio 1080 passed, 1 skipped (bandeja no disponible), 11 subtests passed en 127.52 s. Sigue pendiente comprobar la presentación en escritorios nativos y con fuentes grandes.

**Branch**: `034-pomodoro-timeline` | **Status**: Implemented

## Delivery Outline

1. Add repository contracts and migration-safe persistence for Pomodoros, notes,
   and idempotent timeline events.
2. Build a timer service with injected monotonic clock, recovery state, and
   notification port; cover it before connecting Qt.
3. Add Pomodoro and note-capture UI, reusing approved audio capture/playback
   boundaries and respecting configured STT policy for opt-in transcription.
4. Add the timeline read model, global filter synchronization, and source
   navigation.
5. Add real-SQLite/real-Qt integration coverage, run focused tests then the full
   suite, and update English and Spanish documentation.

## Integration Boundary Decision

This feature crosses UI/signals, persistence, timer lifecycle, audio capture,
and notifications. It requires integration tests; mock-only tests are not
sufficient.

## Delivered Ownership

- `src/app/pomodoro/`: focus, breaks, recovery, and audio-note capture.
- `src/persistence/productivity.py`: source aggregates and timeline read model.
- `src/ui/pomodoro/`, `src/ui/timeline/`: focused views.
- `src/ui/main_window/productivity.py`: window-level timer, completion feedback,
  recovery dialogs, and source navigation.
- No existing source file was moved; the existing recording, notebook STT,
  and tray contracts were reused through their public interfaces.
