import asyncio
import logging
import tkinter
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import filedialog
from typing import Any, Callable

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config_manager import ConfigManager, application_directory, resource_directory
from log_manager import LogManager
from core.operations import (
    OperationCancelled,
    OperationError,
    plan_action,
    preview_folder,
    run_action,
    selection_items,
)


app = FastAPI(title="RomForge")
log_manager = LogManager(application_directory() / "logs")
config = ConfigManager()
log_manager.set_level(config.settings()["log_level"])
logger = logging.getLogger("romforge.web")
web_directory = resource_directory() / "web"
app.mount("/assets", StaticFiles(directory=web_directory), name="assets")
logger.info("RomForge initialized; daily logs are stored in %s", application_directory() / "logs")


@dataclass
class ActiveOperation:
    cancellation_event: threading.Event = field(default_factory=threading.Event)
    current_item: str = ""


_active_operations: dict[str, ActiveOperation] = {}
_active_operations_lock = threading.Lock()


class SettingsPayload(BaseModel):
    language: str
    exclude_patterns: list[str] | None = None
    log_level: str | None = None


class FolderPayload(BaseModel):
    path: str
    operation_id: str | None = None


class BrowsePayload(BaseModel):
    path: str | None = None


class WindowPayload(BaseModel):
    geometry: dict[str, Any]


class TemplatePayload(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    parameters: dict[str, Any]


class ActionSettingsPayload(BaseModel):
    destination_enabled: bool = False
    destination_folder: str = ""


class ActionPayload(BaseModel):
    root: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    conflict_policy: str = "skip"
    operation_id: str | None = None


class SelectionPayload(BaseModel):
    root: str
    operation_id: str | None = None


@app.middleware("http")
async def log_api_requests(request, call_next):
    started_at = time.perf_counter()
    path = request.url.path
    log_request = (
        path.startswith("/api/")
        and not path.startswith("/api/windows/")
        and not path.endswith("/progress")
    )
    if log_request:
        logger.debug("Received %s %s", request.method, path)
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled request error: %s %s", request.method, request.url.path)
        raise
    if log_request:
        status = response.status_code
        level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
        duration_ms = (time.perf_counter() - started_at) * 1000
        logger.log(level, "%s %s returned %d in %.1f ms", request.method, path, status, duration_ms)
    return response


async def _run_cancellable(
    operation_id: str | None,
    worker: Callable[[threading.Event, Callable[[str], None]], dict[str, Any]],
) -> dict[str, Any]:
    state = ActiveOperation()
    normalized_id: str | None = None
    if operation_id:
        try:
            normalized_id = str(uuid.UUID(operation_id))
        except ValueError as error:
            raise HTTPException(status_code=400, detail="Invalid operation ID") from error
        with _active_operations_lock:
            if normalized_id in _active_operations:
                raise HTTPException(status_code=409, detail="Operation ID is already active")
            _active_operations[normalized_id] = state

    def report_progress(current_item: str) -> None:
        with _active_operations_lock:
            state.current_item = current_item

    try:
        return await asyncio.to_thread(worker, state.cancellation_event, report_progress)
    except OperationCancelled as error:
        return {
            "cancelled": True,
            "completed": error.completed,
            "deleted_archives": error.deleted_archives,
        }
    finally:
        if normalized_id:
            with _active_operations_lock:
                _active_operations.pop(normalized_id, None)


@app.get("/")
def home() -> FileResponse:
    return FileResponse(web_directory / "index.html")


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    return config.settings()


@app.put("/api/settings")
def put_settings(payload: SettingsPayload) -> dict[str, Any]:
    try:
        current = config.settings()
        current["language"] = payload.language
        if payload.exclude_patterns is not None:
            current["exclude_patterns"] = payload.exclude_patterns
        if payload.log_level is not None:
            current["log_level"] = payload.log_level
        settings = config.save_settings(current)
        log_manager.set_level(settings["log_level"])
        if payload.log_level is not None:
            for name in ("pywebview", "uvicorn.error"):
                logging.getLogger(name).setLevel(log_manager.logger.level)
            logger.info("Log level changed to %s", settings["log_level"])
            if settings["log_level"] == "DEBUG":
                logger.debug("Detailed application logging is enabled")
        return settings
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.get("/api/windows")
def get_windows() -> dict[str, Any]:
    return config.windows()


@app.put("/api/windows/{window_id}")
def put_window(window_id: str, payload: WindowPayload) -> dict[str, Any]:
    try:
        return config.save_window(window_id, payload.geometry)
    except (ValueError, TypeError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.get("/api/templates/{macro}")
def get_templates(macro: str) -> dict[str, Any]:
    try:
        return config.templates(macro)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.put("/api/templates/{macro}")
def put_template(macro: str, payload: TemplatePayload) -> dict[str, Any]:
    try:
        return config.save_template(macro, payload.name.strip(), payload.parameters)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.put("/api/templates/{macro}/last-used")
def use_template(macro: str, payload: dict[str, str]) -> dict[str, Any]:
    try:
        return config.use_template(macro, payload.get("name", ""))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.get("/api/action-settings/{macro}")
def get_action_settings(macro: str) -> dict[str, Any]:
    try:
        return config.action_settings(macro)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.put("/api/action-settings/{macro}")
def put_action_settings(macro: str, payload: ActionSettingsPayload) -> dict[str, Any]:
    try:
        return config.save_action_settings(
            macro, payload.destination_enabled, payload.destination_folder
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/folder/browse")
def browse_folder(payload: BrowsePayload | None = None) -> dict[str, str]:
    try:
        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        initial_directory = Path(payload.path).expanduser() if payload and payload.path else None
        while initial_directory is not None and not initial_directory.is_dir():
            parent = initial_directory.parent
            initial_directory = parent if parent != initial_directory else None
        selected = filedialog.askdirectory(
            initialdir=str(initial_directory) if initial_directory is not None else None
        )
    except tkinter.TclError as error:
        logger.exception("Folder selection dialog failed")
        raise HTTPException(status_code=500, detail=f"Folder dialog failed: {error}") from error
    finally:
        if "root" in locals():
            root.destroy()
    return {"path": selected}


@app.post("/api/folder/preview")
async def folder_preview(payload: FolderPayload) -> dict[str, Any]:
    try:
        folder = Path(payload.path).expanduser().resolve()
        excluded_patterns = config.settings()["exclude_patterns"]
        logger.debug(
            "Scanning folder %s with %d exclusion patterns",
            folder,
            len(excluded_patterns),
        )
        result = await _run_cancellable(
            payload.operation_id,
            lambda cancellation_event, _report_progress: preview_folder(
                folder, excluded_patterns, cancellation_event
            ),
        )
        if result.get("cancelled"):
            return result
        logger.debug(
            "Folder scan found %d top-level entries and %d file extensions",
            len(result["entries"]),
            len(result["extensions"]),
        )
        config.add_recent_folder(str(folder))
        return result
    except (OperationError, OSError) as error:
        logger.warning("Folder preview failed for %s: %s", payload.path, error)
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/action/{action}/preview")
async def action_preview(action: str, payload: ActionPayload) -> dict[str, Any]:
    try:
        return await _run_cancellable(
            payload.operation_id,
            lambda cancellation_event, _report_progress: plan_action(
                payload.root,
                action,
                payload.parameters,
                payload.conflict_policy,
                config.settings()["exclude_patterns"],
                cancellation_event,
            ),
        )
    except (OperationError, OSError) as error:
        logger.warning("Action %s preview failed: %s", action, error)
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/action/{action}/selection")
async def action_selection(action: str, payload: SelectionPayload) -> dict[str, Any]:
    try:
        return await _run_cancellable(
            payload.operation_id,
            lambda cancellation_event, _report_progress: {
                "items": selection_items(
                    payload.root,
                    action,
                    config.settings()["exclude_patterns"],
                    cancellation_event,
                )
            },
        )
    except (OperationError, OSError) as error:
        logger.warning("Action %s selection listing failed: %s", action, error)
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/action/{action}/run")
async def action_run(action: str, payload: ActionPayload) -> dict[str, Any]:
    try:
        result = await _run_cancellable(
            payload.operation_id,
            lambda cancellation_event, report_progress: run_action(
                payload.root,
                action,
                payload.parameters,
                payload.conflict_policy,
                config.settings()["exclude_patterns"],
                cancellation_event,
                report_progress,
            ),
        )
        if result.get("cancelled"):
            logger.info("Action %s was cancelled after %d completed items", action, len(result.get("completed", [])))
        else:
            failed = result.get("failed", [])
            logger.info(
                "Action %s finished with %d completed and %d failed items",
                action,
                len(result.get("completed", [])),
                len(failed),
            )
            for item in failed:
                logger.error("Action %s failed for %s: %s", action, item.get("source", ""), item.get("reason", ""))
        return result
    except (OperationError, OSError) as error:
        logger.exception("Action %s run failed: %s", action, error)
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/operations/{operation_id}/cancel")
def cancel_operation(operation_id: str) -> dict[str, bool]:
    try:
        normalized_id = str(uuid.UUID(operation_id))
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Invalid operation ID") from error
    with _active_operations_lock:
        state = _active_operations.get(normalized_id)
        if state is None:
            return {"cancelling": False}
        state.cancellation_event.set()
    return {"cancelling": True}


@app.get("/api/operations/{operation_id}/progress")
def operation_progress(operation_id: str) -> dict[str, str]:
    try:
        normalized_id = str(uuid.UUID(operation_id))
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Invalid operation ID") from error
    with _active_operations_lock:
        state = _active_operations.get(normalized_id)
        return {"current_item": state.current_item if state else ""}
