from datetime import datetime, timedelta
import logging
import uuid

from log_manager import LogManager


def test_daily_logs_include_level_and_respect_runtime_level_changes(tmp_path):
    logger = logging.getLogger(f"romforge.test.{uuid.uuid4()}")
    manager = LogManager(tmp_path, "INFO", logger)

    manager.logger.debug("hidden debug message")
    manager.logger.info("visible info message")
    manager.set_level("ERROR")
    manager.logger.warning("hidden warning message")
    manager.logger.error("visible error message")
    manager.close()

    log_path = tmp_path / f"romforge-{datetime.now():%Y-%m-%d}.log"
    contents = log_path.read_text(encoding="utf-8")
    assert "INFO romforge.test." in contents
    assert "visible info message" in contents
    assert "ERROR romforge.test." in contents
    assert "visible error message" in contents
    assert "hidden debug message" not in contents
    assert "hidden warning message" not in contents


def test_daily_handler_writes_to_a_new_file_after_the_date_changes(tmp_path):
    logger = logging.getLogger(f"romforge.test.{uuid.uuid4()}")
    manager = LogManager(tmp_path, "INFO", logger)
    today = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    yesterday = today - timedelta(days=1)

    for day, message in ((yesterday, "yesterday"), (today, "today")):
        record = manager.logger.makeRecord(
            manager.logger.name,
            logging.INFO,
            __file__,
            1,
            message,
            (),
            None,
        )
        record.created = day.timestamp()
        manager.handler.handle(record)
    manager.close()

    yesterday_log = tmp_path / f"romforge-{yesterday:%Y-%m-%d}.log"
    today_log = tmp_path / f"romforge-{today:%Y-%m-%d}.log"
    assert yesterday_log.read_text(encoding="utf-8").endswith("yesterday\n")
    assert today_log.read_text(encoding="utf-8").endswith("today\n")


def test_debug_logging_reopens_the_stream_after_an_external_close(tmp_path):
    logger = logging.getLogger(f"romforge.test.{uuid.uuid4()}")
    manager = LogManager(tmp_path, "DEBUG", logger)

    manager.logger.debug("debug before external close")
    manager.handler.close()
    manager.logger.debug("debug after external close")
    manager.close()

    log_path = tmp_path / f"romforge-{datetime.now():%Y-%m-%d}.log"
    contents = log_path.read_text(encoding="utf-8")
    assert "debug before external close" in contents
    assert "debug after external close" in contents
