import pytest

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QMessageBox, QPushButton, QLineEdit

from src.ui.settings.catalog import CATEGORIES
from src.ui.settings.store import clear_pending_restart_status
from src.ui.settings.widget import SettingsWidget


def _widget(monkeypatch, tmp_path, name="settings.ini"):
    monkeypatch.setenv("EL_SECRETARIO_SKIP_AUDIO_ENUM", "1")
    monkeypatch.setattr(
        "src.ui.settings.general_panel.QTimer.singleShot",
        lambda *_args, **_kwargs: None,
    )
    settings = QSettings(str(tmp_path / name), QSettings.Format.IniFormat)
    monkeypatch.setattr("src.ui.settings.widget.QSettings", lambda *_args: settings)
    return SettingsWidget(), settings


def _search(widget, text):
    widget.search_input.setText(text)
    assert widget.search_results.count() > 0
    for index in range(widget.search_results.count()):
        item = widget.search_results.item(index)
        if item.data(256):  # Qt.UserRole
            return item
    raise AssertionError(f"No search result for {text!r}")


def test_search_opens_category_focuses_control_and_restores_unsaved_state(qtbot, monkeypatch, tmp_path):
    widget, settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.show()
    widget.general_panel.theme_combo.setCurrentText("Dark")
    assert widget.has_unsaved_changes()

    microphone = _search(widget, "microphone")
    widget._open_search_result(microphone)
    assert widget._search_override == "Recording & devices"
    assert widget.category_list.currentItem().text() == "Recording & devices"
    assert widget.audio_panel.mic_combo.isVisible()
    assert widget.focusWidget() is widget.audio_panel.mic_combo
    assert settings.value("app_theme", "System") == "System"

    widget.search_input.clear()
    assert widget._category == "Appearance & language"
    assert widget.general_panel.theme_combo.currentText() == "Dark"
    assert widget.has_unsaved_changes()


def test_basic_advanced_disclosure_and_search_can_reveal_advanced_control(qtbot, monkeypatch, tmp_path):
    widget, settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.show()
    widget.category_list.setCurrentRow(CATEGORIES.index("Transcription & speakers"))
    force_cpu = next(field for field in widget.catalog if field.key == "force_cpu")
    assert force_cpu.wrapper.isHidden()
    assert widget.advanced_toggle.isChecked() is False

    result = _search(widget, "CUDA")
    widget._open_search_result(result)
    assert widget.advanced_toggle.isChecked() is True
    assert force_cpu.wrapper.isVisible()
    assert settings.value("settings/advanced_mode", False, type=bool) is True

    widget.advanced_toggle.setChecked(False)
    assert force_cpu.wrapper.isHidden()


def test_invalid_setting_does_not_block_valid_setting_or_overwrite_saved_value(qtbot, monkeypatch, tmp_path):
    widget, settings = _widget(monkeypatch, tmp_path)
    settings.setValue("ollama_host", "http://localhost:11434")
    settings.setValue("app_theme", "System")
    qtbot.addWidget(widget)

    widget.general_panel.ollama_host_input.setText("not-a-url")
    widget.general_panel.theme_combo.setCurrentText("Light")
    assert widget.save_settings() is False

    assert settings.value("app_theme") == "Light"
    assert settings.value("ollama_host") == "http://localhost:11434"
    assert "Interface theme" in widget.status_label.text()
    assert "Ollama server" in widget.status_label.text()
    assert widget.has_unsaved_changes()


def test_invalid_ollama_model_does_not_save_provider_but_saves_theme(qtbot, monkeypatch, tmp_path):
    widget, settings = _widget(monkeypatch, tmp_path)
    settings.setValue("ai_provider", "gemini")
    settings.setValue("ollama_model", "llama3")
    settings.setValue("app_theme", "System")
    widget.discard_settings()
    qtbot.addWidget(widget)

    widget.general_panel.provider_combo.setCurrentIndex(1)
    ollama = next(field for field in widget.catalog if field.key == "ollama_model")
    ollama.reset()
    widget.general_panel.theme_combo.setCurrentText("Light")
    assert widget.save_settings() is False

    assert settings.value("app_theme") == "Light"
    assert settings.value("ai_provider") == "gemini"
    assert settings.value("ollama_model") == "llama3"
    assert "Ollama model" in widget.status_label.text()


def test_discard_and_scoped_category_reset_preserve_other_categories(qtbot, monkeypatch, tmp_path):
    widget, settings = _widget(monkeypatch, tmp_path)
    settings.setValue("app_theme", "Dark")
    settings.setValue("gemini_key", "keep-this-secret")
    settings.setValue("capture_system_audio", True)
    widget.discard_settings()
    qtbot.addWidget(widget)
    widget.show()

    assert not widget.has_unsaved_changes(), widget._changes()
    widget.category_list.setCurrentRow(CATEGORIES.index("Recording & devices"))
    monkeypatch.setattr(
        "src.ui.settings.widget.QMessageBox.question",
        lambda *_args, **_kwargs: QMessageBox.StandardButton.Yes,
    )
    widget._reset_category()
    assert widget.audio_panel.sys_audio_check.isChecked() is False
    assert settings.value("capture_system_audio", False, type=bool) is True
    assert widget.save_settings() is True
    assert settings.value("capture_system_audio", True, type=bool) is False
    assert settings.value("app_theme") == "Dark"
    assert settings.value("gemini_key") == "keep-this-secret"

    widget.audio_panel.sys_audio_check.setChecked(True)
    widget.general_panel.theme_combo.setCurrentText("Light")
    widget.discard_settings()
    assert widget.audio_panel.sys_audio_check.isChecked() is False
    assert widget.general_panel.theme_combo.currentText() == "Dark"
    assert settings.value("capture_system_audio", True, type=bool) is False
    assert settings.value("app_theme") == "Dark"


def test_per_setting_reset_is_staged_and_dirty_navigation_can_stay(qtbot, monkeypatch, tmp_path):
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    settings.setValue("ollama_host", "https://custom.example:11434")
    monkeypatch.setenv("EL_SECRETARIO_SKIP_AUDIO_ENUM", "1")
    monkeypatch.setattr("src.ui.settings.general_panel.QTimer.singleShot", lambda *_args, **_kwargs: None)
    monkeypatch.setattr("src.ui.settings.widget.QSettings", lambda *_args: settings)
    widget = SettingsWidget()
    qtbot.addWidget(widget)
    widget.show()

    result = _search(widget, "Ollama server")
    widget._open_search_result(result)
    field = next(item for item in widget.catalog if item.key == "ollama_host")
    reset = field.wrapper.findChild(QPushButton, "resetSetting_ollama_host")
    assert reset is not None
    reset.click()
    assert widget.general_panel.ollama_host_input.text() == "http://localhost:11434"
    assert settings.value("ollama_host") == "https://custom.example:11434"
    assert widget.has_unsaved_changes()

    widget.search_input.clear()
    widget._leave_decision = "stay"
    widget.category_list.setCurrentRow(CATEGORIES.index("Recording & devices"))
    assert widget._category == "Appearance & language"
    assert widget.general_panel.ollama_host_input.text() == "http://localhost:11434"


def test_restart_required_status_persists_until_a_new_process_opens_settings(qtbot, monkeypatch, tmp_path):
    widget, settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.general_panel.enable_update_check.setChecked(False)
    widget.save_settings()
    assert settings.value("enable_auto_update", True, type=bool) is False
    assert "saved False" in widget.restart_status_label.text()
    assert "active until restart True" in widget.restart_status_label.text()

    reopened = SettingsWidget()
    qtbot.addWidget(reopened)
    assert "Check for updates on startup" in reopened.restart_status_label.text()

    import os

    settings.setValue("settings/pending_restart_pid", os.getpid() + 1)
    after_restart = SettingsWidget()
    qtbot.addWidget(after_restart)
    assert after_restart.restart_status_label.text() == ""
    assert settings.value("settings/pending_restart_keys") is None


def test_startup_clears_pending_restart_status_after_settings_become_active(qtbot, monkeypatch, tmp_path):
    widget, settings = _widget(monkeypatch, tmp_path)
    widget.general_panel.enable_update_check.setChecked(False)
    widget.save_settings()
    assert widget.restart_status_label.text()

    clear_pending_restart_status(settings)
    reopened = SettingsWidget()
    qtbot.addWidget(reopened)
    assert reopened.restart_status_label.text() == ""
    assert settings.value("enable_auto_update", True, type=bool) is False


def test_catalog_maps_every_existing_settings_key_once(qtbot, monkeypatch, tmp_path):
    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    expected = {
        "app_theme", "system_language", "default_mic_name", "default_mic_index",
        "capture_system_audio", "recording_guardian/duration_reminder_seconds",
        "recording_guardian/duration_reminders_enabled", "recording_guardian/silence_warning_seconds",
        "recording_guardian/silence_warnings_enabled", "recording_guardian/tray_notifications_enabled",
        "recording_guardian/auto_stop_after_silence", "audio_rescan_before_capture",
        "audio_prefer_device_index", "whisper_model", "sherpa_onnx_model_dir",
        "sherpa_onnx_model_type", "sherpa_onnx_auto_download", "sherpa_onnx_model_url",
        "hf_token", "force_cpu", "compute_type", "transcription_backend", "ai_provider",
        "gemini_key", "gemini_model", "ollama_host", "ollama_model", "prompt_summary",
        "prompt_clean", "prompt_daily_summary", "prompt_weekly_summary", "prompt_task_extraction",
        "auto_index_rag", "rag_enabled", "rag_persist_directory", "rag_safe_delete_mode",
        "rag_subprocess_upsert_mode", "rag_subprocess_query_mode",
        "startup_enqueue_last_weekly_summary", "startup_enqueue_previous_daily_summary",
        "enable_auto_update", "pomodoro/focus_minutes", "pomodoro/short_break_minutes",
        "pomodoro/long_break_minutes", "pomodoro/tray_notifications", "pomodoro/sound_enabled", "enable_local_api",
        "enable_mcp_server",
    }
    keys = [key for field in widget.catalog for key in field.keys]
    assert len(keys) == len(set(keys))
    assert set(keys) == expected


def test_contextual_deep_link_opens_advanced_control_and_secret_never_enters_search(qtbot, monkeypatch, tmp_path):
    widget, settings = _widget(monkeypatch, tmp_path)
    settings.setValue("hf_token", "TOP-SECRET-VALUE")
    widget.discard_settings()
    qtbot.addWidget(widget)
    widget.show()

    assert widget.open_setting("force_cpu") is True
    force_cpu = next(field for field in widget.catalog if field.key == "force_cpu")
    assert widget._category == "Transcription & speakers"
    assert widget.advanced_toggle.isChecked()
    assert force_cpu.wrapper.isVisible()

    widget.search_input.setText("TOP-SECRET-VALUE")
    assert widget.search_results.count() == 1
    assert widget.search_results.item(0).data(256) is None
    assert "TOP-SECRET-VALUE" not in widget.status_label.text()


def test_narrow_settings_view_keeps_controls_in_vertical_scroll_area(qtbot, monkeypatch, tmp_path):
    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.resize(620, 480)
    widget.show()
    widget.category_list.setCurrentRow(CATEGORIES.index("Transcription & speakers"))
    qtbot.wait(20)

    assert widget.surface_scroll.horizontalScrollBarPolicy().name == "ScrollBarAlwaysOff"
    assert widget.surface_scroll.viewport().width() > 0


def test_secret_controls_are_masked_responsive_and_accessible(qtbot, monkeypatch, tmp_path):
    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.show()

    secret = widget.general_panel.gemini_key_input
    secret_widget = widget.general_panel.gemini_container
    show_button = secret_widget.show_button
    copy_button = secret_widget.copy_button
    assert secret.echoMode() == QLineEdit.EchoMode.Password
    assert secret.minimumWidth() == 0
    assert show_button.accessibleName() == "Show or hide token"
    assert copy_button.accessibleName() == "Copy token to clipboard"
    assert show_button.text() == "Show"
    show_button.click()
    assert secret.echoMode() == QLineEdit.EchoMode.Normal
    assert show_button.text() == "Hide"


def test_search_settings_content_stays_grouped_at_top_when_window_grows(qtbot, monkeypatch, tmp_path):
    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.resize(1100, 700)
    widget.show()
    widget.category_list.setCurrentRow(CATEGORIES.index("Search & knowledge"))
    qtbot.wait(20)
    small_y = widget.rag_actions_widget.mapTo(widget.surface, widget.rag_actions_widget.rect().topLeft()).y()
    widget.resize(1100, 1000)
    qtbot.wait(20)
    large_y = widget.rag_actions_widget.mapTo(widget.surface, widget.rag_actions_widget.rect().topLeft()).y()

    assert abs(large_y - small_y) <= 5
    assert widget.audio_panel.height() < 200
    assert widget.category_list.sizeHintForRow(0) >= 36
    assert widget.category_heading.text() == "Search & knowledge"


def test_settings_follow_live_theme_changes_without_rebuilding_controls(qtbot, qapp, monkeypatch, tmp_path):
    from src.ui.theme_styles import DARK_STYLESHEET, LIGHT_STYLESHEET

    previous = qapp.styleSheet()
    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.show()
    theme_control = widget.general_panel.theme_combo
    try:
        for sheet, help_color in ((DARK_STYLESHEET, "#b5c1d0"), (LIGHT_STYLESHEET, "#526174")):
            qapp.setStyleSheet(sheet)
            qapp.processEvents()
            assert help_color in widget.styleSheet()
            assert widget.general_panel.theme_combo is theme_control
            first = widget.category_list.visualItemRect(widget.category_list.item(0))
            second = widget.category_list.visualItemRect(widget.category_list.item(1))
            assert first.height() >= 40
            assert first.bottom() < second.top()
    finally:
        qapp.setStyleSheet(previous)


@pytest.fixture(params=[None, 14])
def settings_system_font(qapp, request):
    from PyQt6.QtGui import QFont

    previous = qapp.font()
    if request.param is not None:
        qapp.setFont(QFont("Segoe UI", request.param))
    try:
        yield
    finally:
        qapp.setFont(previous)


def test_narrow_settings_navigation_leaves_room_for_controls(qtbot, monkeypatch, tmp_path, settings_system_font):
    from PyQt6.QtCore import QPoint

    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.resize(680, 540)
    widget.show()
    widget.category_picker.setCurrentIndex(CATEGORIES.index("Automation & notifications"))
    qtbot.wait(20)

    assert widget.category_list.isHidden()
    assert widget.category_picker.isVisible()
    assert widget._category == "Automation & notifications"
    control = widget.productivity_panel.focus_minutes
    right = control.mapTo(widget.surface, QPoint(control.width(), 0)).x()
    assert right <= widget.surface_scroll.viewport().width()
    assert widget.surface.width() <= widget.surface_scroll.viewport().width()
    for category in CATEGORIES:
        widget.category_picker.setCurrentIndex(CATEGORIES.index(category))
        qtbot.wait(20)
        assert widget.surface.width() <= widget.surface_scroll.viewport().width(), category
    widget.category_picker.setCurrentIndex(CATEGORIES.index("Automation & notifications"))
    widget.resize(1100, 700)
    qtbot.wait(20)
    assert widget.category_list.isVisible()
    assert widget.category_picker.isHidden()
    assert widget.category_list.currentItem().text() == "Automation & notifications"


def test_narrow_settings_actions_do_not_force_the_window_wider(qtbot, monkeypatch, tmp_path):
    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    actions = (widget.reset_category_btn, widget.discard_btn, widget.save_btn)
    # Native fonts or translated action labels can each need this much width;
    # one action fits comfortably, while their old horizontal row does not.
    for action in actions:
        action.setMinimumWidth(310)
    widget.resize(680, 540)
    widget.show()
    qtbot.wait(20)
    assert widget.width() == 680
    assert widget.category_picker.isVisible()
    assert widget.category_list.isHidden()
    for action in actions:
        right = action.mapTo(widget, action.rect().topRight()).x()
        assert right < widget.width()


def test_compact_device_row_fits_long_native_device_names(qtbot, monkeypatch, tmp_path):
    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.category_picker.setCurrentIndex(CATEGORIES.index("Recording & devices"))
    device_name = "USB conference microphone with a long operating-system device name " * 5
    widget.audio_panel.mic_combo.addItem(device_name, 77)
    widget.audio_panel.mic_combo.setCurrentIndex(widget.audio_panel.mic_combo.count() - 1)
    widget.resize(680, 540)
    widget.show()
    qtbot.wait(20)
    assert widget.surface.width() <= widget.surface_scroll.viewport().width()
    assert widget.audio_panel.mic_combo.currentText() == device_name


def test_compact_integration_actions_stack_with_their_status(qtbot, monkeypatch, tmp_path):
    widget, _settings = _widget(monkeypatch, tmp_path)
    qtbot.addWidget(widget)
    widget.general_panel.copy_mcp_config_btn.setMinimumWidth(340)
    widget.general_panel.mcp_status_label.setMinimumWidth(340)
    widget.resize(680, 540)
    widget.show()
    widget.category_picker.setCurrentIndex(CATEGORIES.index("Integrations"))
    qtbot.wait(20)
    assert widget.surface.width() <= widget.surface_scroll.viewport().width()
