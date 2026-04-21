from __future__ import annotations

import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
PACKAGING_DIR = ROOT / "packaging"
START_MARKER = "<!-- BEGIN excel-selection-context-bundle -->"
END_MARKER = "<!-- END excel-selection-context-bundle -->"
POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")

pytestmark = pytest.mark.skipif(
    POWERSHELL is None or os.name != "nt",
    reason="Windows PowerShell is required for packaging script tests",
)


def _ps_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _create_fake_bundle(
    tmp_path: Path,
    bundle_name: str,
    *,
    version: str = "0.1.2",
    agents_template: str | None = None,
) -> Path:
    bundle_root = tmp_path / bundle_name
    (bundle_root / "bin").mkdir(parents=True)
    (bundle_root / "third_party" / "excel-cli").mkdir(parents=True)
    (bundle_root / "third_party" / "excel-mcp").mkdir(parents=True)
    (bundle_root / "bin" / "excel-selection-context-mcp.exe").write_text("stub", encoding="utf-8")
    (bundle_root / "bin" / "excel-selection-daemon.exe").write_text("stub", encoding="utf-8")
    (bundle_root / "third_party" / "excel-cli" / "excelcli.exe").write_text("stub", encoding="utf-8")
    (bundle_root / "third_party" / "excel-mcp" / "mcp-excel.exe").write_text("stub", encoding="utf-8")

    for script_name in ("install.ps1", "uninstall.ps1", "update.ps1"):
        shutil.copy2(PACKAGING_DIR / script_name, bundle_root / script_name)

    shutil.copytree(PACKAGING_DIR / "skills" / "excel-cli", bundle_root / "skills" / "excel-cli")
    shutil.copytree(PACKAGING_DIR / "skills" / "excel-mcp", bundle_root / "skills" / "excel-mcp")

    template_path = bundle_root / "AGENTS.bundle.md"
    if agents_template is None:
        shutil.copy2(PACKAGING_DIR / "AGENTS.bundle.md", template_path)
    else:
        template_path.write_text(agents_template, encoding="utf-8")

    bundle_manifest = {
        "appVersion": version,
        "bundleName": "excel-selection-context-bundle",
        "update": {
            "githubRepo": "example/repo",
            "githubReleaseApiTemplate": "https://api.github.com/repos/{repo}/releases/latest",
            "assetPattern": "excel-selection-context-bundle-v{version}.zip",
            "bundleName": "excel-selection-context-bundle",
        },
    }
    (bundle_root / "bundle-manifest.json").write_text(
        json.dumps(bundle_manifest, indent=2),
        encoding="utf-8",
    )
    return bundle_root


def _create_bundle_zip(bundle_root: Path, zip_path: Path) -> Path:
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for file_path in bundle_root.rglob("*"):
            if file_path.is_file():
                archive.write(file_path, file_path.relative_to(bundle_root.parent))
    return zip_path


def _run_powershell(command: str, *, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )


def _run_install(
    bundle_root: Path,
    install_root: Path,
    config_path: Path,
    skills_root: Path,
    agents_path: Path,
) -> subprocess.CompletedProcess[str]:
    command = (
        f"& {_ps_literal(str(bundle_root / 'install.ps1'))} "
        f"-InstallRoot {_ps_literal(str(install_root))} "
        f"-ConfigPath {_ps_literal(str(config_path))} "
        f"-SkillsRoot {_ps_literal(str(skills_root))} "
        f"-AgentsPath {_ps_literal(str(agents_path))} "
        f"-PathScope {_ps_literal('Process')}; "
        "Write-Output ('__PATH__=' + $env:PATH)"
    )
    return _run_powershell(command, cwd=bundle_root)


def _run_uninstall(
    bundle_root: Path,
    install_root: Path,
    config_path: Path,
    skills_root: Path,
    agents_path: Path,
) -> subprocess.CompletedProcess[str]:
    command = (
        f"& {_ps_literal(str(bundle_root / 'uninstall.ps1'))} "
        f"-InstallRoot {_ps_literal(str(install_root))} "
        f"-ConfigPath {_ps_literal(str(config_path))} "
        f"-SkillsRoot {_ps_literal(str(skills_root))} "
        f"-AgentsPath {_ps_literal(str(agents_path))} "
        f"-PathScope {_ps_literal('Process')}; "
        "Write-Output ('__PATH__=' + $env:PATH)"
    )
    return _run_powershell(command, cwd=bundle_root)


def _run_update(
    install_root: Path,
    config_path: Path,
    skills_root: Path,
    agents_path: Path,
    bundle_zip_path: Path,
) -> subprocess.CompletedProcess[str]:
    command = (
        f"& {_ps_literal(str(install_root / 'update.ps1'))} "
        f"-InstallRoot {_ps_literal(str(install_root))} "
        f"-ConfigPath {_ps_literal(str(config_path))} "
        f"-SkillsRoot {_ps_literal(str(skills_root))} "
        f"-AgentsPath {_ps_literal(str(agents_path))} "
        f"-BundleZipPath {_ps_literal(str(bundle_zip_path))} "
        f"-PathScope {_ps_literal('Process')} "
        "-SkipProcessCheck "
        "-Force; "
        "Write-Output ('__PATH__=' + $env:PATH)"
    )
    return _run_powershell(command, cwd=install_root)


def _extract_path_line(stdout: str) -> str:
    for line in stdout.splitlines():
        if line.startswith("__PATH__="):
            return line.removeprefix("__PATH__=")
    raise AssertionError(f"PATH marker not found in output:\n{stdout}")


def test_install_script_smoke_creates_config_skills_agents_and_path(tmp_path: Path) -> None:
    bundle_root = _create_fake_bundle(tmp_path, "bundle")
    install_root = tmp_path / "installed"
    codex_root = tmp_path / "codex-home"
    config_path = codex_root / "config.toml"
    skills_root = codex_root / "skills"
    agents_path = codex_root / "AGENTS.md"

    result = _run_install(bundle_root, install_root, config_path, skills_root, agents_path)

    config = config_path.read_text(encoding="utf-8")
    agents = agents_path.read_text(encoding="utf-8")
    cli_dir = str(install_root / "third_party" / "excel-cli")
    path_after = _extract_path_line(result.stdout)

    assert "[mcp_servers.excel_selection_context_mcp]" in config
    assert "[mcp_servers.excel]" in config
    assert str(install_root / "bin" / "excel-selection-context-mcp.exe") in config
    assert str(install_root / "third_party" / "excel-mcp" / "mcp-excel.exe") in config
    assert (skills_root / "excel-cli" / "SKILL.md").exists()
    assert (skills_root / "excel-mcp" / "SKILL.md").exists()
    assert START_MARKER in agents
    assert END_MARKER in agents
    assert "excel_selection_context_mcp.get_active_selection(...)" in agents
    assert "excelcli -q session save --session <id>" in agents
    assert cli_dir in path_after
    assert list(config_path.parent.glob("config.toml.bak-*"))
    assert list(agents_path.parent.glob("AGENTS.md.bak-*"))


def test_install_script_is_idempotent_for_managed_agents_block(tmp_path: Path) -> None:
    bundle_root = _create_fake_bundle(tmp_path, "bundle")
    install_root = tmp_path / "installed"
    codex_root = tmp_path / "codex-home"
    config_path = codex_root / "config.toml"
    skills_root = codex_root / "skills"
    agents_path = codex_root / "AGENTS.md"

    _run_install(bundle_root, install_root, config_path, skills_root, agents_path)
    _run_install(bundle_root, install_root, config_path, skills_root, agents_path)

    agents = agents_path.read_text(encoding="utf-8")

    assert agents.count(START_MARKER) == 1
    assert agents.count(END_MARKER) == 1


def test_install_script_replaces_only_managed_agents_block(tmp_path: Path) -> None:
    bundle_root = _create_fake_bundle(tmp_path, "bundle")
    install_root = tmp_path / "installed"
    codex_root = tmp_path / "codex-home"
    config_path = codex_root / "config.toml"
    skills_root = codex_root / "skills"
    agents_path = codex_root / "AGENTS.md"
    agents_path.parent.mkdir(parents=True, exist_ok=True)
    agents_path.write_text(
        "\n".join(
            [
                "user-before",
                "",
                START_MARKER,
                "old-managed-content",
                END_MARKER,
                "",
                "user-after",
            ]
        ),
        encoding="utf-8",
    )

    _run_install(bundle_root, install_root, config_path, skills_root, agents_path)

    agents = agents_path.read_text(encoding="utf-8")

    assert "user-before" in agents
    assert "user-after" in agents
    assert "old-managed-content" not in agents
    assert "excelcli -q calculationmode set-mode --session <id> --mode manual" in agents
    assert agents.count(START_MARKER) == 1
    assert agents.count(END_MARKER) == 1


def test_uninstall_script_removes_only_managed_agents_block(tmp_path: Path) -> None:
    bundle_root = _create_fake_bundle(tmp_path, "bundle")
    install_root = tmp_path / "installed"
    codex_root = tmp_path / "codex-home"
    config_path = codex_root / "config.toml"
    skills_root = codex_root / "skills"
    agents_path = codex_root / "AGENTS.md"
    agents_path.parent.mkdir(parents=True, exist_ok=True)
    agents_path.write_text("user-before\n\nuser-after\n", encoding="utf-8")

    _run_install(bundle_root, install_root, config_path, skills_root, agents_path)
    result = _run_uninstall(bundle_root, install_root, config_path, skills_root, agents_path)

    agents = agents_path.read_text(encoding="utf-8")
    config = config_path.read_text(encoding="utf-8")
    path_after = _extract_path_line(result.stdout)
    cli_dir = str(install_root / "third_party" / "excel-cli")

    assert START_MARKER not in agents
    assert END_MARKER not in agents
    assert "user-before" in agents
    assert "user-after" in agents
    assert "[mcp_servers.excel_selection_context_mcp]" not in config
    assert "[mcp_servers.excel]" not in config
    assert cli_dir not in path_after
    assert not (skills_root / "excel-cli").exists()
    assert not (skills_root / "excel-mcp").exists()
    assert not install_root.exists()
    assert list(agents_path.parent.glob("AGENTS.md.uninstall.bak-*"))


def test_update_script_refreshes_managed_agents_block_from_bundle_zip(tmp_path: Path) -> None:
    original_bundle = _create_fake_bundle(
        tmp_path,
        "bundle-original",
        agents_template="# Original Template\n\noriginal-marker\n",
    )
    install_root = tmp_path / "installed"
    codex_root = tmp_path / "codex-home"
    config_path = codex_root / "config.toml"
    skills_root = codex_root / "skills"
    agents_path = codex_root / "AGENTS.md"

    _run_install(original_bundle, install_root, config_path, skills_root, agents_path)

    updated_bundle = _create_fake_bundle(
        tmp_path,
        "bundle-updated",
        agents_template="# Updated Template\n\nupdated-marker\n",
    )
    bundle_zip_path = _create_bundle_zip(updated_bundle, tmp_path / "bundle-updated.zip")

    _run_update(install_root, config_path, skills_root, agents_path, bundle_zip_path)

    agents = agents_path.read_text(encoding="utf-8")

    assert "updated-marker" in agents
    assert "original-marker" not in agents
    assert agents.count(START_MARKER) == 1
    assert agents.count(END_MARKER) == 1
