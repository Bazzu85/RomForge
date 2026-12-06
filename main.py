import socket
import sys
import threading
import time
import webbrowser

import uvicorn

from web.app import app


def find_available_port() -> int:
    with socket.socket() as connection:
        connection.bind(("127.0.0.1", 0))
        return connection.getsockname()[1]


def main() -> None:
    port = find_available_port()
    url = f"http://127.0.0.1:{port}"
    if "--no-browser" not in sys.argv:
        threading.Thread(
            target=lambda: (time.sleep(1), webbrowser.open(url, new=1)),
            daemon=True,
        ).start()
    print(f"RomForge is available at {url}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")


if __name__ == "__main__":
    main()
