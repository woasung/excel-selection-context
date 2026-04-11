from __future__ import annotations

import argparse
import ctypes
import os
import secrets
import socket
import sys
import threading
import time

from ..bridge_store import delete_bridge_info, write_bridge_info
from ..config import DEFAULT_HOST, idle_timeout_seconds
from ..models import BridgeInfo
from .http_api import SelectionHTTPServer
from .state import DaemonState

ERROR_ALREADY_EXISTS = 183


def _create_single_instance_mutex() -> ctypes.c_void_p:
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, "Local\\CodexExcelSelectionContextDaemon")
    if not handle:
        raise RuntimeError("CreateMutexW failed")
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        raise SystemExit(0)
    return handle


def _pick_free_port(host: str) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


def _start_idle_reaper(state: DaemonState, stop_event: threading.Event) -> threading.Thread:
    timeout_seconds = idle_timeout_seconds()

    def _run() -> None:
        while not stop_event.is_set():
            if time.monotonic() - state.last_activity_monotonic > timeout_seconds:
                stop_event.set()
                return
            stop_event.wait(1.0)

    thread = threading.Thread(target=_run, name="excel-selection-idle-reaper", daemon=True)
    thread.start()
    return thread


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Background daemon for Excel selection context")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=0)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    mutex_handle = _create_single_instance_mutex()
    stop_event = threading.Event()
    server = None

    try:
        port = args.port or _pick_free_port(args.host)
        bridge = BridgeInfo(
            pid=os.getpid(),
            port=port,
            token=secrets.token_urlsafe(24),
        )
        state = DaemonState(bridge_info=bridge, started_at=bridge.started_at)
        server = SelectionHTTPServer(args.host, port, state)
        server.timeout = 1.0

        write_bridge_info(bridge)
        state.start_foreground_tracker(stop_event)
        _start_idle_reaper(state, stop_event)

        while not stop_event.is_set():
            server.handle_request()
    finally:
        try:
            delete_bridge_info()
        except Exception:
            pass
        if server is not None:
            server.server_close()
        if mutex_handle:
            ctypes.windll.kernel32.ReleaseMutex(mutex_handle)
            ctypes.windll.kernel32.CloseHandle(mutex_handle)

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

