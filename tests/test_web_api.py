from fastapi.testclient import TestClient

import web.app as web_app
from config_manager import ConfigManager


def test_saved_exclusions_apply_to_folder_and_action_previews(tmp_path, monkeypatch):
    settings_directory = tmp_path / "config"
    monkeypatch.setattr(web_app, "config", ConfigManager(settings_directory))
    roms = tmp_path / "roms"
    cache = roms / "cache"
    cache.mkdir(parents=True)
    (cache / "cached.chd").touch()
    (roms / "backup.tmp").touch()
    (roms / "keep.iso").touch()
    client = TestClient(web_app.app)

    saved = client.put(
        "/api/settings",
        json={"language": "en", "exclude_patterns": ["cache", "*.tmp"]},
    )
    folder_preview = client.post("/api/folder/preview", json={"path": str(roms)})
    action_preview = client.post(
        "/api/action/zip_files/preview",
        json={"root": str(roms), "parameters": {"mode": "group"}},
    )

    assert saved.status_code == 200
    assert saved.json()["exclude_patterns"] == ["cache", "*.tmp"]
    assert [entry["name"] for entry in folder_preview.json()["entries"]] == ["keep.iso"]
    assert action_preview.json()["operations"][0]["source"] == "keep.iso"
