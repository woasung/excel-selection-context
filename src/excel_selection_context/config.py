from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR_NAME = "CodexExcelSelectionContext"
BRIDGE_FILE_NAME = "bridge.json"
HEALTH_PATH = "/health"
SELECTION_PATH = "/selection"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_IDLE_TIMEOUT_SECONDS = 300
DEFAULT_POLL_INTERVAL_SECONDS = 0.5
DEFAULT_DAEMON_START_TIMEOUT_SECONDS = 10.0
DEFAULT_MAX_CELLS = 5000
DEFAULT_HTTP_TIMEOUT_SECONDS = 5.0


def local_appdata_dir() -> Path:
    raw = os.environ.get("LOCALAPPDATA")
    if raw:
        return Path(raw)
    return Path.home() / "AppData" / "Local"


def app_dir() -> Path:
    return local_appdata_dir() / APP_DIR_NAME


def bridge_path() -> Path:
    return app_dir() / BRIDGE_FILE_NAME


def python_executable() -> str:
    return sys.executable


def idle_timeout_seconds() -> int:
    return int(os.environ.get("EXCEL_SELECTION_IDLE_TIMEOUT_SECONDS", DEFAULT_IDLE_TIMEOUT_SECONDS))


def poll_interval_seconds() -> float:
    return float(os.environ.get("EXCEL_SELECTION_POLL_INTERVAL_SECONDS", DEFAULT_POLL_INTERVAL_SECONDS))


def daemon_start_timeout_seconds() -> float:
    return float(
        os.environ.get(
            "EXCEL_SELECTION_DAEMON_START_TIMEOUT_SECONDS",
            DEFAULT_DAEMON_START_TIMEOUT_SECONDS,
        )
    )

