

import logging
import sys
import json

from pathlib import Path
from datetime import datetime, timezone
from threading import Lock
from uuid import uuid4
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Log directory
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "application.log"
TOKEN_LOG_FILE = LOG_DIR / "token_usage.jsonl"
_file_lock = Lock()

### logger setup
def get_logger(name: str) -> logging.Logger:

    logger = logging.getLogger(name)

    # Prevent duplicate handlers
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # Prevent propagation to root logger
    logger.propagate = False

    # Log format
    formatter = logging.Formatter(
        fmt=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # Rotating file handler
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
        delay=True
    )

    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Attach handlers
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


### token usage logging
def log_token_usage(
    model: str,
    input_tokens: int,
    output_tokens: int,
    caller: str = "unknown"
):

    record = {
        "request_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "caller": caller,
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens
    }

    with _file_lock:

        with open(TOKEN_LOG_FILE, "a", encoding="utf-8") as file:
            file.write(json.dumps(record) + "\n")

    return record