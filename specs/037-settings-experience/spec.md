# SPEC-037: Intuitive Settings With Full Control

La categoría Automation & notifications incluye `pomodoro/sound_enabled`, activada por defecto y aplicada al siguiente aviso de finalización, independientemente de las notificaciones de bandeja (REQ-034.9).

Status: Implemented
Owner: Settings experience
Last updated: 2026-10-22

## Problem

Settings currently span General, Audio, RAG, and Prompts tabs. General mixes AI
providers, appearance, automation, and external integrations; Audio mixes device
selection, recording safety, and transcription runtime. The long forms make a
specific option hard to find and make it unclear which changes are saved, applied
immediately, or require a restart. Users need clearer grouping without losing
access to advanced controls.

## Scope

- In scope: information architecture, searchable settings, clear descriptions and
  defaults, Basic/Advanced disclosure, validation and save feedback, reset per
  setting/section, status for restart-required changes, keyboard accessibility,
  and navigation from relevant workflows to a setting.
- Out of scope: changing provider, STT, RAG, recording, or API runtime policy;
  removing existing options; changing credential storage; automatic tuning of
  hardware settings; and broad redesign of the application outside Settings.

## User Stories

### US1 - Find an option quickly

As a user, I can browse settings by familiar task or search by a setting name,
keyword, or description, so I do not need to know which old tab contains it.

### US2 - Change a preference confidently

As a user, I can see the current value, default, consequence, and whether a
change needs a restart. I can save or discard edits without accidentally changing
unrelated preferences.

### US3 - Keep expert control

As an advanced user, I can reveal backend, model, device, compute, indexing, and
integration options and reach the same controls available before the redesign.

## Proposed Navigation

The default view uses a persistent category list and a compact summary of each
category. Search results point to the original setting in its category rather
than creating a second editable copy.

| Category | Example controls | Source today |
| --- | --- | --- |
| Appearance & language | Theme, summary language | General |
| Recording & devices | Microphone, system audio, recording safety | Audio |
| Transcription & speakers | Backend/model, device/compute policy, diarization token | Audio, General |
| AI & chat | Provider, model, credentials, prompts | General, Prompts |
| Search & knowledge | RAG runtime, indexing and reindex actions | RAG, Audio |
| Automation & notifications | Startup summaries, recording reminders; later Pomodoro/meeting reminders | General, Audio |
| Integrations | Local API, MCP | General |

Basic mode presents the common controls and a concise summary of active advanced
choices. Advanced mode reveals all supported parameters in place; it does not
change values by itself. Category and disclosure state are remembered locally.

## Functional Requirements

- **FR-001**: Every existing editable setting and Settings action has one
  canonical location in the new navigation. Before implementation, an inventory
  maps each existing QSettings key, default, validator, consumer, and old UI
  control to that location. No setting silently disappears or changes meaning.
- **FR-002**: Search matches visible labels, descriptions, and relevant synonyms
  (for example “micrófono”/“microphone” and “GPU”/“CUDA”). Results identify the
  category and open the control with focus; clearing search restores the prior
  category and unsaved edits.
- **FR-003**: Every setting shows a readable label, short help text, current
  value, and reset-to-default action. Advanced controls remain keyboard and
  screen-reader accessible while collapsed controls are not focusable.
- **FR-004**: Settings distinguish immediate application, next-job application,
  and restart-required application. Saved-but-not-yet-active settings show a
  persistent status until they take effect; a requested restart uses the existing
  safe restart flow.
- **FR-005**: Edits are staged where possible. Save validates the changed fields,
  writes only valid values, reports which settings were saved, and preserves
  unrelated stored keys. Discard restores persisted values, including across
  categories. Navigating away with edits offers Save, Discard, or Stay.
- **FR-006**: Validation is inline, specific, and non-destructive. An invalid
  value does not overwrite the previous saved value; a failed apply operation
  reports the saved/active difference and offers a safe retry where supported.
- **FR-007**: Reset is available per setting and per category with an explicit
  preview/confirmation for the latter. Resetting one category leaves all other
  values, tokens, and custom prompts unchanged.
- **FR-008**: Secret fields remain masked by default; reveal and copy require an
  explicit action. Search and status messages never expose secret values.
- **FR-009**: Contextual entry points may open a category and focus a specific
  setting, such as a microphone error opening Recording & devices. Returning to
  Settings later restores the last manually visited category.
- **FR-010**: On narrow windows, navigation and fields remain usable without
  clipped controls or horizontal scrolling. Labels and status do not rely on
  icons or color alone; light/dark and Windows, Ubuntu, and macOS are supported.
- **FR-011**: New settings from SPEC-034/035/038 are placed in the relevant
  category when those features land, using the same search and status metadata.

## Compatibility And Ownership

- `src/ui/settings/` owns the Settings shell, navigation, descriptors, and
  category views. The existing `SettingsWidget` public signals and QSettings
  store remain compatible during incremental migration.
- Feature owners still define runtime defaults, allowed values, and apply timing:
  SPEC-013 for provider/theme/RAG configuration, SPEC-002 for STT, SPEC-015 for
  recording safety, SPEC-034/035 for productivity reminders, and SPEC-024/025 for
  external integrations.
- RAG initialize/reload/reindex actions remain explicit commands, clearly
  separated from saving preferences; opening or searching Settings cannot run
  them.
- Existing stored values must round-trip unchanged unless a targeted migration
  is documented and tested. Credential values never appear in diagnostics.

## Acceptance Criteria

1. Given a user searches for “microphone”, when a result is selected, then the
   Recording & devices control is focused with its saved value intact.
2. Given Advanced mode is hidden, when it is revealed, then all existing backend,
   device, compute, RAG, prompt, and integration controls remain reachable and
   retain their stored values.
3. Given an invalid model/device value and a valid theme change, when Save is
   selected, then the invalid value is not persisted and the UI clearly states
   what was saved and what still needs correction.
4. Given edits in two categories, when the user attempts to leave Settings, then
   Save, Discard, and Stay preserve or revert the complete staged edit set as
   chosen.
5. Given a restart-required value is saved, when Settings is reopened before a
   restart, then the pending status remains visible and the active runtime value
   is distinguishable from the saved value.
6. Given a category reset is confirmed, when Settings is saved, then only that
   category’s defaults are applied; secrets and other categories remain intact.
7. Given an existing QSettings store from the current release, when the new
   Settings opens and saves an unrelated option, then all legacy settings and
   feature consumers retain their values and behavior.

## Test Plan

- Characterization: inventory current keys and cover their load/save round trips
  before moving controls.
- Unit/UI: category mapping and search, Basic/Advanced disclosure, reset scope,
  validation, dirty state, focus, secret masking, and apply status.
- Integration: a temporary real QSettings store plus real Qt signals in offscreen
  mode verifies old-value migration-free round trips and Settings save → active
  runtime consumer; external provider/network edges use deterministic doubles.
- Full suite: required because this crosses shared UI, settings persistence,
  provider/STT/RAG consumers, and restart behavior.

## Documentation

- Update README and README_ES with the new navigation and the distinction between
  saving, applying, and restarting when implementation begins.
- Register implementation status in `specs/README.md`.

## Implementation Notes

- Delivered the seven canonical categories, bilingual search synonyms, Basic and
  Advanced disclosure, deep links, scoped resets, staged saves, partial field
  validation, and saved-versus-active restart status in `src/ui/settings/`.
- Added `inventory.md` and characterization/UI/integration coverage. Integration
  checks use real temporary QSettings, Qt signals, downstream transcription
  configuration, and a temporary SQLite Pomodoro service.
- Moved global Pomodoro preferences into Settings while keeping the timer
  display-only. RAG operations remain explicit actions and only save their own
  settings.
- Updated README.md, README_ES.md, and README_AST.md for category navigation and
  save/apply timing.
- Secret controls remain masked until explicitly shown and expose named Show,
  Hide, and Copy actions; their inputs can shrink in narrow layouts.
- Full-suite validation: 1003 passed, 1 skipped (system tray unavailable), 11
  subtests passed on 2026-10-03.

## Living implementation reference

Reviewed: 2026-10-22. Categorías buscables, cambios pendientes y restablecimiento por ámbito.

- Owner: [src/ui/settings](../../src/ui/settings).
- Existing coverage: [tests/integration/test_settings_experience.py](../../tests/integration/test_settings_experience.py); execution results and remaining validation belong in `plan.md`.
- Request: [REQ-037](../REQUESTS.md); current feature map: [CURRENT.md](../CURRENT.md).
- Requirements and acceptance examples above describe the contract; proposed timings or resource targets require measured evidence before being treated as guarantees.

## Compact presentation (REQ-037.1, 2026-10-22)

Settings categories have clearly spaced navigation items and a current-category heading. Existing control panels are grouped into bordered sections at their natural height, aligned to the top; growing the window leaves unused space below the controls instead of spreading it between sections. Hidden form rows do not reserve space. Help/default text and the primary save action use contrast appropriate to the active light/dark theme; live theme changes preserve the existing controls and staged state. Advanced-mode hints describe only the current category. Below 860 px, an accessible category selector replaces the sidebar, leaving the content its full width; selection and search stay synchronized.

The presentation helper belongs to `src/ui/settings/presentation.py`; the shell keeps category/search navigation, validation, staged saves and existing RAG signals. No setting keys or runtime/provider policy change. Coverage includes a resize regression, live-theme category geometry and a real QSettings/Qt integration path through Save, Reload RAG and category navigation.

## Windows font metrics (REQ-037.2)

Informational labels and checkbox captions wrap to the available width rather than imposing a sentence-wide minimum. The existing QCheckBox remains the state/signal owner and retains an accessible name; clicking its wrapping caption toggles the same control. Both ordinary and larger system fonts must fit the complete settings surface inside a narrow viewport across all seven categories, with no hidden horizontal overflow.

Compact mode also stacks footer actions. The available page width governs responsive navigation; action-row minimum hints must not widen the containing window or force it back into sidebar mode.

In compact mode, form labels, controls and their reset actions use separate lines; RAG maintenance actions also stack. Drop-down minimum widths depend on a bounded content length rather than the longest device/model name; selected values remain complete and unchanged. Wide layouts restore inline rows.

Auxiliary MCP/update buttons and their status text also stack in compact mode. The integration actions use concise captions, “Copy MCP config” and “Repair shortcuts”; tooltip detail and actions are preserved.
