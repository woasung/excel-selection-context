from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from ..config import poll_interval_seconds
from ..excel_binding import (
    BindingHandle,
    capture_selection_from_binding,
    find_any_excel_window,
    get_foreground_excel_binding,
    get_pid_for_hwnd,
    get_single_excel_binding,
    is_window_alive,
)
from ..models import (
    BlockedReason,
    BindingSource,
    BridgeInfo,
    HealthResponse,
    SelectionRequest,
    SelectionResponse,
    utc_now_iso,
)


@dataclass
class DaemonState:
    bridge_info: BridgeInfo
    started_at: str = field(default_factory=utc_now_iso)
    last_binding: BindingHandle | None = None
    last_snapshot: SelectionResponse | None = None
    last_seen_at: str | None = None
    last_activity_monotonic: float = field(default_factory=time.monotonic)

    def __post_init__(self) -> None:
        self._lock = threading.RLock()

    def mark_activity(self) -> None:
        with self._lock:
            self.last_activity_monotonic = time.monotonic()

    def refresh_foreground_binding(self) -> None:
        binding = get_foreground_excel_binding()
        if binding is None:
            return
        with self._lock:
            self.last_binding = binding
            self.last_seen_at = utc_now_iso()

    def start_foreground_tracker(self, stop_event: threading.Event) -> threading.Thread:
        def _run() -> None:
            interval = poll_interval_seconds()
            while not stop_event.is_set():
                try:
                    self.refresh_foreground_binding()
                except Exception:
                    pass
                stop_event.wait(interval)

        thread = threading.Thread(target=_run, name="excel-selection-foreground-tracker", daemon=True)
        thread.start()
        return thread

    def _resolve_binding(self) -> BindingHandle | None:
        current = get_foreground_excel_binding()
        if current is not None:
            return current
        with self._lock:
            if self.last_binding and is_window_alive(self.last_binding.hwnd):
                return BindingHandle(
                    hwnd=self.last_binding.hwnd,
                    pid=get_pid_for_hwnd(self.last_binding.hwnd),
                    source=BindingSource.LAST_SEEN,
                )
        fallback = get_single_excel_binding()
        if fallback is not None:
            return fallback
        return None

    def get_health(self) -> HealthResponse:
        binding = self._resolve_binding()
        return HealthResponse(
            pid=self.bridge_info.pid,
            port=self.bridge_info.port,
            started_at=self.started_at,
            excel_running=find_any_excel_window(),
            excel_bound=binding is not None,
            last_excel_pid=binding.pid if binding else None,
            last_seen_at=self.last_seen_at,
        )

    def get_active_selection(self, request: SelectionRequest) -> SelectionResponse:
        self.mark_activity()
        binding = self._resolve_binding()
        if binding is None:
            if find_any_excel_window():
                return SelectionResponse.blocked(
                    BlockedReason.EXCEL_NOT_BOUND,
                    excel_running=True,
                )
            return SelectionResponse.not_running()

        try:
            response = capture_selection_from_binding(binding, request)
        except Exception:
            with self._lock:
                if self.last_snapshot is not None:
                    fallback = self.last_snapshot.model_copy()
                    fallback.binding_source = BindingSource.LAST_SEEN
                    fallback.timestamp = utc_now_iso()
                    return fallback
            return SelectionResponse.blocked(
                BlockedReason.COM_CALL_FAILED,
                excel_running=True,
                binding_source=binding.source,
                process_id=binding.pid,
            )

        with self._lock:
            self.last_binding = BindingHandle(hwnd=binding.hwnd, pid=binding.pid, source=binding.source)
            self.last_snapshot = response.model_copy()
            self.last_seen_at = utc_now_iso()
        return response
