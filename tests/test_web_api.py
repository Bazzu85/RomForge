from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import logging
import threading
import uuid

from fastapi.testclient import TestClient

import web.app as web_app
from config_manager import ConfigManager
from core.operations import OperationCancelled
from log_manager import LogManager


def test_debug_level_records_api_request_details(tmp_path, monkeypatch):
    logger = logging.getLogger(f"romforge.test.web.{uuid.uuid4()}")
    manager = LogManager(tmp_path, "DEBUG", logger)
    monkeypatch.setattr(web_app, "logger", logger)
    monkeypatch.setattr(web_app, "config", ConfigManager(tmp_path / "config"))

    try:
        response = TestClient(web_app.app).get("/api/settings")
    finally:
        manager.close()

    log_path = tmp_path / f"romforge-{datetime.now():%Y-%m-%d}.log"
    contents = log_path.read_text(encoding="utf-8")
    assert response.status_code == 200
    assert "DEBUG romforge.test.web." in contents
    assert "Received GET /api/settings" in contents


def test_log_level_setting_updates_config_and_active_logger(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "config", ConfigManager(tmp_path / "config"))
    previous_level = logging.getLevelName(web_app.log_manager.logger.level)
    client = TestClient(web_app.app)

    try:
        response = client.put(
            "/api/settings",
            json={"language": "en", "log_level": "DEBUG"},
        )
        assert response.status_code == 200
        assert response.json()["log_level"] == "DEBUG"
        assert web_app.log_manager.logger.level == logging.DEBUG

        invalid = client.put(
            "/api/settings",
            json={"language": "en", "log_level": "VERBOSE"},
        )
        assert invalid.status_code == 400
        assert web_app.log_manager.logger.level == logging.DEBUG
    finally:
        web_app.log_manager.set_level(previous_level)


def test_action_destination_settings_api_persists_per_macro(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "config", ConfigManager(tmp_path / "config"))
    client = TestClient(web_app.app)

    saved = client.put(
        "/api/action-settings/zip_files",
        json={
            "destination_enabled": True,
            "destination_folder": "H:\\ROM output",
        },
    )
    loaded = client.get("/api/action-settings/zip_files")
    other_macro = client.get("/api/action-settings/unzip")

    assert saved.status_code == 200
    assert loaded.json() == {
        "destination_enabled": True,
        "destination_folder": "H:\\ROM output",
    }
    assert other_macro.json() == {
        "destination_enabled": False,
        "destination_folder": "",
    }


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


def test_action_progress_endpoint_reports_the_current_item(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "config", ConfigManager(tmp_path / "config"))
    progress_reported = threading.Event()
    finish_operation = threading.Event()

    def wait_for_finish(
        root,
        action,
        parameters,
        conflict_policy,
        excluded_patterns,
        cancellation_event,
        progress_callback,
    ):
        progress_callback("Selected/game.iso → Selected/game.zip")
        progress_reported.set()
        if not finish_operation.wait(timeout=5):
            raise AssertionError("Operation was not allowed to finish")
        return {"completed": []}

    monkeypatch.setattr(web_app, "run_action", wait_for_finish)
    client = TestClient(web_app.app)
    operation_id = str(uuid.uuid4())

    with ThreadPoolExecutor(max_workers=1) as executor:
        operation = executor.submit(
            client.post,
            "/api/action/zip_files/run",
            json={"root": str(tmp_path), "operation_id": operation_id},
        )
        assert progress_reported.wait(timeout=2)
        progress = client.get(f"/api/operations/{operation_id}/progress")
        finish_operation.set()
        response = operation.result(timeout=3)

    assert progress.status_code == 200
    assert progress.json() == {"current_item": "Selected/game.iso → Selected/game.zip"}
    assert response.status_code == 200
    assert response.json() == {"completed": []}


def test_action_selection_endpoint_lists_eligible_items(tmp_path, monkeypatch):
    monkeypatch.setattr(web_app, "config", ConfigManager(tmp_path / "config"))
    roms = tmp_path / "roms"
    roms.mkdir()
    (roms / "Games").mkdir()
    (roms / "game.zip").touch()
    (roms / "game.rom").touch()
    client = TestClient(web_app.app)

    response = client.post(
        "/api/action/unzip/selection",
        json={"root": str(roms)},
    )

    assert response.status_code == 200
    assert response.json()["items"] == [
        {"path": "game.zip", "type": "archive"},
        {"path": "Games", "type": "folder"},
    ]
