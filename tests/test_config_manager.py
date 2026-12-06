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
