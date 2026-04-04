import logging
import logging.handlers
import os
import queue

_DIR = os.path.dirname(os.path.abspath(__file__))
_LOG_FILE = os.path.join(_DIR, "flowvoice.log")
_MAX_BYTES = 1 * 1024 * 1024  # 1 MB
_BACKUP_COUNT = 1
_FMT = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
_DATE_FMT = "%Y-%m-%d %H:%M:%S"

# Queue fed by the QueueHandler - consumed live by the log viewer
live_queue: queue.Queue = queue.Queue(maxsize=5000)


def setup() -> None:
    formatter = logging.Formatter(_FMT, datefmt=_DATE_FMT)
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    # Avoid adding duplicate handlers if called more than once
    if root.handlers:
        return

    fh = logging.handlers.RotatingFileHandler(
        _LOG_FILE, maxBytes=_MAX_BYTES, backupCount=_BACKUP_COUNT, encoding="utf-8"
    )
    fh.setFormatter(formatter)
    root.addHandler(fh)

    qh = logging.handlers.QueueHandler(live_queue)
    root.addHandler(qh)


def get_log_file() -> str:
    return _LOG_FILE
