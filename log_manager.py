import logging
from datetime import datetime
from pathlib import Path
from typing import TextIO


LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


class DailyFileHandler(logging.Handler):
    def __init__(self, directory: Path) -> None:
        super().__init__()
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self._current_day = ""
        self._stream: TextIO | None = None

    def emit(self, record: logging.LogRecord) -> None:
        try:
            day = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d")
            if day != self._current_day or self._stream is None or self._stream.closed:
                if self._stream is not None:
                    self._stream.close()
                path = self.directory / f"romforge-{day}.log"
                self._stream = path.open("a", encoding="utf-8")
                self._current_day = day
            self._stream.write(f"{self.format(record)}\n")
            self._stream.flush()
        except Exception:
            self.handleError(record)

    def close(self) -> None:
        self.acquire()
        try:
            stream, self._stream = self._stream, None
            self._current_day = ""
            if stream is not None:
                stream.close()
        finally:
            self.release()
            super().close()


class LogManager:
    def __init__(
        self,
        directory: Path,
        level: str = "INFO",
        logger: logging.Logger | None = None,
    ) -> None:
        self.logger = logger or logging.getLogger("romforge")
        self.handler = DailyFileHandler(directory)
        self.handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s: %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        self.logger.addHandler(self.handler)
        self.logger.propagate = False
        self.set_level(level)

    def set_level(self, level: str) -> None:
        if level not in LOG_LEVELS:
            raise ValueError("Invalid log level")
        self.logger.setLevel(LOG_LEVELS[level])

    def close(self) -> None:
        self.logger.removeHandler(self.handler)
        self.handler.close()
