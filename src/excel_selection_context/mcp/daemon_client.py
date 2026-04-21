from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from ..bridge_store import load_bridge_info
from ..config import (
    DEFAULT_HOST,
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    HEALTH_PATH,
    SELECTION_PATH,
    daemon_start_timeout_seconds,
)
from ..models import HealthResponse, SelectionRequest, SelectionResponse


DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000


def _daemon_launch_command() -> list[str]:
    override = os.environ.get("EXCEL_SELECTION_DAEMON_EXE")
    if override:
        return [override]
    if getattr(sys, "frozen", False):
        current_dir = Path(sys.executable).resolve().parent
        for name in ("excel-selection-daemon.exe", "excel_selection_daemon.exe", "selection_daemon.exe"):
            candidate = current_dir / name
            if candidate.exists():
                return [str(candidate)]
    script = shutil.which("excel-selection-daemon")
    if script:
        return [script]
    return [sys.executable, "-m", "excel_selection_context.daemon.app"]


def _health_url(port: int) -> str:
    return f"http://{DEFAULT_HOST}:{port}{HEALTH_PATH}"


def _selection_url(port: int) -> str:
    return f"http://{DEFAULT_HOST}:{port}{SELECTION_PATH}"


def _fetch_json(
    url: str,
    *,
    token: str,
    data: dict | None = None,
    timeout: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
) -> dict:
    payload = None
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    method = "GET"
    if data is not None:
        method = "POST"
        payload = json.dumps(data).encode("utf-8")
    request = urllib.request.Request(url, data=payload, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def probe_health() -> HealthResponse | None:
    bridge = load_bridge_info()
    if bridge is None:
        return None
    try:
        payload = _fetch_json(_health_url(bridge.port), token=bridge.token)
    except (OSError, urllib.error.URLError, json.JSONDecodeError):
        return None
    return HealthResponse.model_validate(payload)


def ensure_daemon_running() -> HealthResponse:
    health = probe_health()
    if health is not None:
        return health

    subprocess.Popen(
        _daemon_launch_command(),
        creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        close_fds=True,
    )

    deadline = time.time() + daemon_start_timeout_seconds()
    while time.time() < deadline:
        health = probe_health()
        if health is not None:
            return health
        time.sleep(0.25)
    raise RuntimeError("selection_daemon did not start before timeout")


def get_active_selection(
    *,
    include_values: bool = True,
    include_formulas: bool = False,
    max_cells: int = 5000,
) -> SelectionResponse:
    ensure_daemon_running()
    bridge = load_bridge_info()
    if bridge is None:
        raise RuntimeError("bridge.json was not created by selection_daemon")
    payload = _fetch_json(
        _selection_url(bridge.port),
        token=bridge.token,
        data=SelectionRequest(
            include_values=include_values,
            include_formulas=include_formulas,
            max_cells=max_cells,
        ).model_dump(),
    )
    return SelectionResponse.model_validate(payload)
