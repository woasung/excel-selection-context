from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

import scripts.build_bundle as build_bundle


def test_pyinstaller_binary_paths_include_ssl_dlls_from_active_environment(monkeypatch, tmp_path: Path) -> None:
    fake_exe = tmp_path / "python.exe"
    fake_exe.write_text("stub", encoding="utf-8")
    binary_dir = tmp_path / "Library" / "bin"
    binary_dir.mkdir(parents=True)

    required = [
        "ffi.dll",
        "libbz2.dll",
        "libexpat.dll",
        "liblzma.dll",
        "libcrypto-3-x64.dll",
        "libssl-3-x64.dll",
    ]
    for name in required:
        (binary_dir / name).write_text(name, encoding="utf-8")

    monkeypatch.setattr(build_bundle.sys, "executable", str(fake_exe))

    paths = build_bundle.pyinstaller_binary_paths()

    assert paths == [binary_dir / name for name in required]


def test_pyinstaller_binary_paths_raise_when_ssl_dll_missing(monkeypatch, tmp_path: Path) -> None:
    fake_exe = tmp_path / "python.exe"
    fake_exe.write_text("stub", encoding="utf-8")
    binary_dir = tmp_path / "Library" / "bin"
    binary_dir.mkdir(parents=True)

    present = [
        "ffi.dll",
        "libbz2.dll",
        "libexpat.dll",
        "liblzma.dll",
        "libcrypto-3-x64.dll",
    ]
    for name in present:
        (binary_dir / name).write_text(name, encoding="utf-8")

    monkeypatch.setattr(build_bundle.sys, "executable", str(fake_exe))

    with pytest.raises(RuntimeError, match="libssl-3-x64.dll"):
        build_bundle.pyinstaller_binary_paths()


def test_run_pyinstaller_adds_noconsole_only_when_requested(monkeypatch, tmp_path: Path) -> None:
    dist_dir = tmp_path / "dist"
    work_dir = tmp_path / "work"
    specs_dir = tmp_path / "specs"
    dist_dir.mkdir()
    work_dir.mkdir()
    specs_dir.mkdir()

    captured_commands: list[list[str]] = []

    def fake_run(cmd: list[str], check: bool, cwd: str) -> None:
        captured_commands.append(cmd)
        name = cmd[cmd.index("--name") + 1]
        (dist_dir / f"{name}.exe").write_text("stub", encoding="utf-8")

    monkeypatch.setattr(build_bundle, "DIST_DIR", dist_dir)
    monkeypatch.setattr(build_bundle, "WORK_DIR", work_dir)
    monkeypatch.setattr(build_bundle, "SPECS_DIR", specs_dir)
    monkeypatch.setattr(
        build_bundle,
        "pyinstaller_binary_args",
        lambda: [
            "--add-binary",
            r"C:\env\Library\bin\libcrypto-3-x64.dll;.",
            "--add-binary",
            r"C:\env\Library\bin\libssl-3-x64.dll;.",
        ],
    )
    monkeypatch.setattr(build_bundle.subprocess, "run", fake_run)

    daemon_exe = build_bundle.run_pyinstaller(
        Path("scripts/entrypoint_daemon.py"),
        "excel-selection-daemon",
        noconsole=True,
    )
    mcp_exe = build_bundle.run_pyinstaller(
        Path("scripts/entrypoint_mcp.py"),
        "excel-selection-context-mcp",
    )

    assert daemon_exe == dist_dir / "excel-selection-daemon.exe"
    assert mcp_exe == dist_dir / "excel-selection-context-mcp.exe"
    assert "--noconsole" in captured_commands[0]
    assert "--noconsole" not in captured_commands[1]
    assert any("libcrypto-3-x64.dll" in item for item in captured_commands[0])
    assert any("libssl-3-x64.dll" in item for item in captured_commands[0])


def test_main_builds_only_daemon_with_noconsole(monkeypatch, tmp_path: Path) -> None:
    captured_calls: list[tuple[Path, str, bool]] = []

    monkeypatch.setattr(build_bundle, "read_project_version", lambda: "0.1.2")
    monkeypatch.setattr(build_bundle, "read_manifest", lambda _: {"name": "x", "vendor": "y", "version": "1", "repo_url": "z"})
    monkeypatch.setattr(build_bundle, "read_app_update", lambda: {"bundle_name": "bundle"})
    monkeypatch.setattr(build_bundle, "clean_artifacts", lambda: None)
    monkeypatch.setattr(build_bundle, "download_release_binary", lambda *_: tmp_path / "tool.exe")
    monkeypatch.setattr(build_bundle, "stage_bundle", lambda *args: tmp_path / "bundle-root")
    monkeypatch.setattr(build_bundle, "create_zip", lambda _: tmp_path / "bundle.zip")

    def fake_run_pyinstaller(entry: Path, name: str, *, noconsole: bool = False) -> Path:
        captured_calls.append((entry, name, noconsole))
        return tmp_path / f"{name}.exe"

    monkeypatch.setattr(build_bundle, "run_pyinstaller", fake_run_pyinstaller)

    exit_code = build_bundle.main()

    assert exit_code == 0
    assert captured_calls == [
        (build_bundle.ROOT / "scripts" / "entrypoint_mcp.py", "excel-selection-context-mcp", False),
        (build_bundle.ROOT / "scripts" / "entrypoint_daemon.py", "excel-selection-daemon", True),
    ]


@pytest.mark.skipif(os.name != "nt", reason="Windows-only bundle smoke test")
def test_existing_bundle_mcp_exe_starts_past_ssl_import_when_bundle_present(tmp_path: Path) -> None:
    bundle_dirs = sorted(build_bundle.STAGING_DIR.glob("excel-selection-context-bundle-v*"))
    if not bundle_dirs:
        pytest.skip("Fresh staged bundle not present; build the bundle before running smoke validation")

    bundle_root = bundle_dirs[-1]
    exe_path = bundle_root / "bin" / "excel-selection-context-mcp.exe"
    if not exe_path.exists():
        pytest.skip("Fresh staged MCP executable not present; build the bundle before running smoke validation")

    result = subprocess.run(
        [str(exe_path), "--help"],
        capture_output=True,
        text=True,
        timeout=10,
    )

    combined_output = (result.stdout or "") + (result.stderr or "")
    assert "ImportError: DLL load failed while importing _ssl" not in combined_output
    assert "Traceback" not in combined_output
    assert "usage: excel-selection-context-mcp" in combined_output
