import json
import logging
import os
import re
import sys
from pathlib import Path
from threading import RLock
from typing import Any

from core.exclusions import normalize_exclusion_patterns
from log_manager import LOG_LEVELS

logger = logging.getLogger("romforge.config")


def application_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def resource_directory() -> Path:
    if getattr(sys, "_MEIPASS", None):
        return Path(sys._MEIPASS)
    return application_directory()


class ConfigManager:
    def __init__(self, directory: Path | None = None) -> None:
        self.directory = directory or application_directory() / "config"
        self.template_directory = self.directory / "templates"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.template_directory.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._ensure_json(
            self.directory / "settings.json",
            {
                "language": "en",
                "recent_folders": [],
                "exclude_patterns": [],
                "log_level": "INFO",
            },
        )
        self._ensure_json(self.directory / "windows.json", {})

    @staticmethod
    def _ensure_json(path: Path, default: Any) -> None:
        if not path.exists():
            path.write_text(json.dumps(default, indent=2), encoding="utf-8")

    def read(self, filename: str, default: Any) -> Any:
        path = self.directory / filename
        with self._lock:
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                logger.warning("Unable to read configuration file %s: %s", path, error)
                return default

    def write(self, filename: str, value: Any) -> None:
        path = self.directory / filename
        with self._lock:
            temporary = path.with_suffix(path.suffix + ".tmp")
            temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
            os.replace(temporary, path)

    def settings(self) -> dict[str, Any]:
        value = self.read("settings.json", {})
        value.setdefault("language", "en")
        value.setdefault("recent_folders", [])
        value.setdefault("log_level", "INFO")
        if not isinstance(value["log_level"], str) or value["log_level"] not in LOG_LEVELS:
            logger.warning("Ignoring invalid log level in settings.json")
            value["log_level"] = "INFO"
        if "exclude_patterns" not in value:
            value["exclude_patterns"] = []
            self.write("settings.json", value)
        try:
            value["exclude_patterns"] = normalize_exclusion_patterns(value.get("exclude_patterns", []))
        except ValueError as error:
            logger.warning("Ignoring invalid exclusion patterns in settings.json: %s", error)
            value["exclude_patterns"] = []
        return value

    def save_settings(self, value: dict[str, Any]) -> dict[str, Any]:
        language = value.get("language", "en")
        if language not in {"en", "it"}:
            raise ValueError("Unsupported language")
        log_level = value.get("log_level", "INFO")
        if not isinstance(log_level, str) or log_level not in LOG_LEVELS:
            raise ValueError("Invalid log level")
        recent = value.get("recent_folders", [])
        if not isinstance(recent, list) or not all(isinstance(item, str) for item in recent):
            raise ValueError("Invalid recent folders")
        excluded_patterns = normalize_exclusion_patterns(value.get("exclude_patterns", []))
        value = {
            "language": language,
            "recent_folders": recent[:10],
            "exclude_patterns": excluded_patterns,
            "log_level": log_level,
        }
        self.write("settings.json", value)
        return value

    def add_recent_folder(self, folder: str) -> dict[str, Any]:
        settings = self.settings()
        recent = [item for item in settings["recent_folders"] if item != folder]
        settings["recent_folders"] = [folder, *recent][:10]
        return self.save_settings(settings)

    def windows(self) -> dict[str, Any]:
        return self.read("windows.json", {})

    def save_window(self, window_id: str, geometry: dict[str, Any]) -> dict[str, Any]:
        if not re.fullmatch(r"[a-z0-9_-]{1,40}", window_id):
            raise ValueError("Invalid window identifier")
        result = self.windows()
        result[window_id] = {
            "x": max(0, min(int(geometry.get("x", 80)), 10000)),
            "y": max(0, min(int(geometry.get("y", 80)), 10000)),
            "width": max(640, min(int(geometry.get("width", 1000)), 4000)),
            "height": max(480, min(int(geometry.get("height", 760)), 3000)),
            "maximized": bool(geometry.get("maximized", False)),
        }
        self.write("windows.json", result)
        return result[window_id]

    def templates(self, macro: str) -> dict[str, Any]:
        if not re.fullmatch(r"[a-z0-9_]{1,40}", macro):
            raise ValueError("Invalid macro identifier")
        path = self.template_directory / f"{macro}.json"
        if not path.exists():
            return {"templates": [], "last_used": ""}
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            logger.warning("Unable to read template file %s: %s", path, error)
            return {"templates": [], "last_used": ""}
        return {
            "templates": value.get("templates", []),
            "last_used": value.get("last_used", ""),
        }

    def save_template(
        self, macro: str, name: str, parameters: dict[str, Any]
    ) -> dict[str, Any]:
        name = name.strip()
        if not name:
            raise ValueError("Template name cannot be empty")
        state = self.templates(macro)
        template = {"name": name, "parameters": parameters}
        templates = [item for item in state["templates"] if item.get("name") != name]
        templates.append(template)
        state = {"templates": templates, "last_used": name}
        self.write(f"templates/{macro}.json", state)
        return state

    def use_template(self, macro: str, name: str) -> dict[str, Any]:
        state = self.templates(macro)
        if name and not any(item.get("name") == name for item in state["templates"]):
            raise ValueError("Template does not exist")
        state["last_used"] = name
        self.write(f"templates/{macro}.json", state)
        return state

    def action_settings(self, macro: str) -> dict[str, Any]:
        if not re.fullmatch(r"[a-z0-9_]{1,40}", macro):
            raise ValueError("Invalid macro identifier")
        settings = self.read("action_settings.json", {})
        if not isinstance(settings, dict):
            logger.warning("Ignoring invalid action settings")
            return {"destination_enabled": False, "destination_folder": ""}
        value = settings.get(macro, {})
        if not isinstance(value, dict):
            logger.warning("Ignoring invalid settings for macro %s", macro)
            value = {}
        destination_enabled = value.get("destination_enabled", False)
        destination_folder = value.get("destination_folder", "")
        if not isinstance(destination_enabled, bool):
            destination_enabled = False
        if not isinstance(destination_folder, str):
            destination_folder = ""
        return {
            "destination_enabled": destination_enabled,
            "destination_folder": destination_folder,
        }

    def save_action_settings(
        self, macro: str, destination_enabled: bool, destination_folder: str
    ) -> dict[str, Any]:
        if not re.fullmatch(r"[a-z0-9_]{1,40}", macro):
            raise ValueError("Invalid macro identifier")
        if not isinstance(destination_enabled, bool) or not isinstance(
            destination_folder, str
        ):
            raise ValueError("Invalid action settings")
        settings = self.read("action_settings.json", {})
        if not isinstance(settings, dict):
            logger.warning("Replacing invalid action settings with an empty configuration")
            settings = {}
        value = {
            "destination_enabled": destination_enabled,
            "destination_folder": destination_folder.strip(),
        }
        settings[macro] = value
        self.write("action_settings.json", settings)
        return value
