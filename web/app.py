import tkinter
from pathlib import Path
from tkinter import filedialog
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config_manager import ConfigManager, resource_directory
from core.operations import OperationError, plan_action, preview_folder, run_action


app = FastAPI(title="RomForge")
config = ConfigManager()
web_directory = resource_directory() / "web"
app.mount("/assets", StaticFiles(directory=web_directory), name="assets")


class SettingsPayload(BaseModel):
    language: str
    exclude_patterns: list[str] | None = None


class FolderPayload(BaseModel):
    path: str


class WindowPayload(BaseModel):
    geometry: dict[str, Any]


class TemplatePayload(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    parameters: dict[str, Any]


class ActionPayload(BaseModel):
    root: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    conflict_policy: str = "skip"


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
        return config.save_settings(current)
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


@app.post("/api/folder/browse")
def browse_folder() -> dict[str, str]:
    try:
        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        selected = filedialog.askdirectory()
        root.destroy()
    except tkinter.TclError as error:
        raise HTTPException(status_code=500, detail=f"Folder dialog failed: {error}") from error
    return {"path": selected}


@app.post("/api/folder/preview")
def folder_preview(payload: FolderPayload) -> dict[str, Any]:
    try:
        folder = Path(payload.path).expanduser().resolve()
        result = preview_folder(folder, config.settings()["exclude_patterns"])
        config.add_recent_folder(str(folder))
        return result
    except (OperationError, OSError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/action/{action}/preview")
def action_preview(action: str, payload: ActionPayload) -> dict[str, Any]:
    try:
        return plan_action(
            payload.root,
            action,
            payload.parameters,
            payload.conflict_policy,
            config.settings()["exclude_patterns"],
        )
    except (OperationError, OSError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/action/{action}/run")
def action_run(action: str, payload: ActionPayload) -> dict[str, Any]:
    try:
        return run_action(
            payload.root,
            action,
            payload.parameters,
            payload.conflict_policy,
            config.settings()["exclude_patterns"],
        )
    except (OperationError, OSError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
