from __future__ import annotations

from pathlib import Path

from excel_selection_context.models import HealthResponse
from excel_selection_context.mcp import daemon_client


def test_daemon_launch_command_prefers_explicit_override(monkeypatch) -> None:
    monkeypatch.setenv("EXCEL_SELECTION_DAEMON_EXE", r"C:\Tools\excel-selection-daemon.exe")

    command = daemon_client._daemon_launch_command()

    assert command == [r"C:\Tools\excel-selection-daemon.exe"]


def test_daemon_launch_command_uses_frozen_binary_when_available(monkeypatch, tmp_path: Path) -> None:
    daemon_path = tmp_path / "excel-selection-daemon.exe"
    daemon_path.write_text("stub", encoding="utf-8")

    monkeypatch.delenv("EXCEL_SELECTION_DAEMON_EXE", raising=False)
    monkeypatch.setattr(daemon_client.sys, "frozen", True, raising=False)
    monkeypatch.setattr(daemon_client.sys, "executable", str(tmp_path / "excel-selection-context-mcp.exe"))
    monkeypatch.setattr(daemon_client.shutil, "which", lambda _: None)

    command = daemon_client._daemon_launch_command()

    assert command == [str(daemon_path)]


def test_ensure_daemon_running_uses_no_window_creation_flags(monkeypatch) -> None:
    expected_health = HealthResponse(
        pid=123,
        port=456,
        started_at="2026-01-01T00:00:00Z",
        excel_running=True,
        excel_bound=True,
        last_excel_pid=789,
        last_seen_at="2026-01-01T00:00:01Z",
    )
    probe_calls = {"count": 0}
    popen_calls: list[tuple[tuple, dict]] = []

    def fake_probe_health():
        probe_calls["count"] += 1
        if probe_calls["count"] == 1:
            return None
        return expected_health

    def fake_popen(*args, **kwargs):
        popen_calls.append((args, kwargs))
        return object()

    monkeypatch.setattr(daemon_client, "probe_health", fake_probe_health)
    monkeypatch.setattr(daemon_client, "_daemon_launch_command", lambda: ["daemon.exe"])
    monkeypatch.setattr(daemon_client.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(daemon_client.time, "sleep", lambda _: None)
    monkeypatch.setattr(daemon_client, "daemon_start_timeout_seconds", lambda: 1.0)

    result = daemon_client.ensure_daemon_running()

    assert result == expected_health
    assert len(popen_calls) == 1
    _, kwargs = popen_calls[0]
    expected_flags = (
        daemon_client.DETACHED_PROCESS
        | daemon_client.CREATE_NEW_PROCESS_GROUP
        | daemon_client.CREATE_NO_WINDOW
    )
    assert kwargs["creationflags"] == expected_flags
    assert kwargs["stdout"] is daemon_client.subprocess.DEVNULL
    assert kwargs["stderr"] is daemon_client.subprocess.DEVNULL
    assert kwargs["stdin"] is daemon_client.subprocess.DEVNULL
    assert kwargs["close_fds"] is True
