from concurrent.futures import ThreadPoolExecutor
import threading
import uuid

from fastapi.testclient import TestClient

import web.app as web_app
from config_manager import ConfigManager
from core.operations import OperationCancelled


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


def test_cancel_endpoint_stops_an_active_folder_scan(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "config", ConfigManager(tmp_path / "config"))
    scan_started = threading.Event()

    def wait_for_cancellation(folder, excluded_patterns, cancellation_event):
        scan_started.set()
        if not cancellation_event.wait(timeout=5):
            raise AssertionError("Cancellation was not requested")
        raise OperationCancelled()

    monkeypatch.setattr(web_app, "preview_folder", wait_for_cancellation)
    client = TestClient(web_app.app)
    operation_id = str(uuid.uuid4())

    with ThreadPoolExecutor(max_workers=1) as executor:
        scan = executor.submit(
            client.post,
            "/api/folder/preview",
            json={"path": str(tmp_path), "operation_id": operation_id},
        )
        assert scan_started.wait(timeout=2)
        cancelled = client.post(f"/api/operations/{operation_id}/cancel")
        response = scan.result(timeout=3)

    assert cancelled.status_code == 200
    assert cancelled.json() == {"cancelling": True}
    assert response.status_code == 200
    assert response.json() == {
        "cancelled": True,
        "completed": [],
        "deleted_archives": [],
    }
