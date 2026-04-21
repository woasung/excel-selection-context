from __future__ import annotations

import pytest

from excel_selection_context.mcp import server


def test_main_runs_mcp_server_without_args(monkeypatch) -> None:
    calls: list[str] = []

    monkeypatch.setattr(server.mcp, "run", lambda: calls.append("run"))

    exit_code = server.main([])

    assert exit_code == 0
    assert calls == ["run"]


def test_main_prints_version_without_starting_server(monkeypatch, capsys) -> None:
    calls: list[str] = []

    monkeypatch.setattr(server.mcp, "run", lambda: calls.append("run"))
    monkeypatch.setattr(server, "current_app_version", lambda: "9.9.9")

    exit_code = server.main(["--version"])

    assert exit_code == 0
    assert calls == []
    assert capsys.readouterr().out.strip() == "excel-selection-context-mcp 9.9.9"


def test_main_prints_help_without_starting_server(monkeypatch, capsys) -> None:
    calls: list[str] = []

    monkeypatch.setattr(server.mcp, "run", lambda: calls.append("run"))

    with pytest.raises(SystemExit) as exc_info:
        server.main(["--help"])

    assert exc_info.value.code == 0
    assert calls == []
    assert "usage: excel-selection-context-mcp" in capsys.readouterr().out
