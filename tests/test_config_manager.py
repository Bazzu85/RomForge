import pytest

from config_manager import ConfigManager


def test_templates_update_and_restore_last_used(tmp_path):
    manager = ConfigManager(tmp_path)
    manager.save_template("unzip", "Named extraction", {"destination": "root"})
    state = manager.save_template("unzip", "Named extraction", {"destination": "subfolder"})

    assert len(state["templates"]) == 1
    assert state["last_used"] == "Named extraction"
    assert manager.templates("unzip")["templates"][0]["parameters"] == {
        "destination": "subfolder"
    }

    manager.use_template("unzip", "")
    assert manager.templates("unzip")["last_used"] == ""


def test_window_geometry_is_stored_per_window(tmp_path):
    manager = ConfigManager(tmp_path)

    manager.save_window("main", {"x": 20, "y": 30, "width": 1200, "height": 800})
    manager.save_window("unzip", {"x": 150, "y": 160, "width": 900, "height": 700})

    windows = manager.windows()
    assert windows["main"]["width"] == 1200
    assert windows["unzip"]["x"] == 150


def test_action_destination_settings_are_saved_per_macro(tmp_path):
    manager = ConfigManager(tmp_path)

    saved = manager.save_action_settings("zip_files", True, " H:\\ROM output ")

    assert saved == {
        "destination_enabled": True,
        "destination_folder": "H:\\ROM output",
    }
    assert manager.action_settings("zip_files") == saved
    assert manager.action_settings("unzip") == {
        "destination_enabled": False,
        "destination_folder": "",
    }
    assert (tmp_path / "action_settings.json").is_file()


def test_exclusion_patterns_are_persisted_and_reject_parent_paths(tmp_path):
    manager = ConfigManager(tmp_path)

    settings = manager.save_settings(
        {
            "language": "it",
            "recent_folders": [],
            "exclude_patterns": [" *.tmp ", "cache/**"],
            "log_level": "DEBUG",
        }
    )

    assert settings["exclude_patterns"] == ["*.tmp", "cache/**"]
    assert settings["log_level"] == "DEBUG"
    assert manager.settings()["exclude_patterns"] == ["*.tmp", "cache/**"]
    assert manager.settings()["log_level"] == "DEBUG"
    with pytest.raises(ValueError, match="relative"):
        manager.save_settings(
            {"language": "en", "recent_folders": [], "exclude_patterns": ["../outside"]}
        )


def test_log_level_defaults_to_info_and_rejects_unknown_values(tmp_path):
    manager = ConfigManager(tmp_path)

    assert manager.settings()["log_level"] == "INFO"
    with pytest.raises(ValueError, match="log level"):
        manager.save_settings(
            {
                "language": "en",
                "recent_folders": [],
                "exclude_patterns": [],
                "log_level": "VERBOSE",
            }
        )
