import logging
import threading
import time
import tkinter
from tkinter import messagebox

import uvicorn

from config_manager import application_directory, resource_directory
from web.app import app, config, log_manager


logger = logging.getLogger("romforge.desktop")


def _configure_external_loggers() -> None:
    for name in ("pywebview", "uvicorn.error"):
        external_logger = logging.getLogger(name)
        if log_manager.handler not in external_logger.handlers:
            external_logger.addHandler(log_manager.handler)
        external_logger.setLevel(log_manager.logger.level)
        external_logger.propagate = False


def _load_webview():
    _configure_external_loggers()
    import webview

    return webview


def _start_server() -> tuple[uvicorn.Server, threading.Thread, str]:
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=0,
            log_config=None,
            log_level=None,
            access_log=False,
        )
    )

    def serve() -> None:
        try:
            server.run()
        except Exception:
            logger.exception("Local web server failed")

    thread = threading.Thread(target=serve, name="romforge-web-server", daemon=True)
    thread.start()
    deadline = time.monotonic() + 15
    while thread.is_alive() and not server.started and time.monotonic() < deadline:
        time.sleep(0.05)

    if not server.started:
        server.should_exit = True
        thread.join(timeout=5)
        raise RuntimeError("The local web server did not start")

    if not server.servers or not server.servers[0].sockets:
        server.should_exit = True
        thread.join(timeout=5)
        raise RuntimeError("The local web server did not expose a listening socket")
    port = server.servers[0].sockets[0].getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    logger.info("Local web server started at %s", url)
    return server, thread, url


def _stop_server(server: uvicorn.Server, thread: threading.Thread) -> None:
    server.should_exit = True
    thread.join(timeout=10)
    if thread.is_alive():
        server.force_exit = True
        thread.join(timeout=2)
    if thread.is_alive():
        logger.error("Local web server did not stop cleanly")
    else:
        logger.info("Local web server stopped")


def _window_geometry() -> dict[str, int | bool]:
    defaults: dict[str, int | bool] = {
        "x": 80,
        "y": 80,
        "width": 1180,
        "height": 820,
        "maximized": False,
    }
    windows = config.windows()
    saved = windows.get("main", {}) if isinstance(windows, dict) else {}
    if not isinstance(saved, dict):
        logger.warning("Ignoring invalid main window geometry")
        return defaults
    geometry: dict[str, int | bool] = {}
    for key in ("x", "y", "width", "height"):
        try:
            if isinstance(saved.get(key, defaults[key]), bool):
                raise ValueError
            value = int(saved.get(key, defaults[key]))
        except (TypeError, ValueError):
            logger.warning("Ignoring invalid %s value in main window geometry", key)
            value = int(defaults[key])
        minimum, maximum = (640, 4000) if key == "width" else (480, 3000) if key == "height" else (0, 10000)
        geometry[key] = max(minimum, min(value, maximum))
    maximized = saved.get("maximized", False)
    if not isinstance(maximized, bool):
        logger.warning("Ignoring invalid maximized value in main window geometry")
        maximized = False
    geometry["maximized"] = maximized
    return geometry


def _show_startup_error() -> None:
    language = config.settings().get("language", "en")
    if language == "it":
        message = "RomForge non è riuscito ad avviarsi. Consulta il log giornaliero nella cartella logs."
    else:
        message = "RomForge could not start. See the daily log in the logs folder."
    try:
        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            messagebox.showerror("RomForge", message, parent=root)
        finally:
            root.destroy()
    except tkinter.TclError:
        logger.exception("Unable to display the startup error dialog")


def main() -> int:
    server: uvicorn.Server | None = None
    server_thread: threading.Thread | None = None
    try:
        webview = _load_webview()
        server, server_thread, url = _start_server()
        geometry = _window_geometry()
        webview.create_window(
            "RomForge",
            url,
            x=int(geometry["x"]),
            y=int(geometry["y"]),
            width=int(geometry["width"]),
            height=int(geometry["height"]),
            min_size=(640, 480),
            maximized=bool(geometry["maximized"]),
        )
        storage_path = application_directory() / "config" / "webview"
        storage_path.mkdir(parents=True, exist_ok=True)
        icon_path = resource_directory() / "assets" / "romforge.ico"
        if not icon_path.is_file():
            logger.warning("Application icon was not found at %s", icon_path)
        logger.info("Opening the native RomForge window")
        webview.start(
            debug=False,
            http_server=False,
            private_mode=False,
            storage_path=str(storage_path),
            icon=str(icon_path) if icon_path.is_file() else None,
        )
        return 0
    except Exception:
        logger.exception("RomForge desktop startup failed")
        _show_startup_error()
        return 1
    finally:
        if server is not None and server_thread is not None:
            _stop_server(server, server_thread)


if __name__ == "__main__":
    raise SystemExit(main())
