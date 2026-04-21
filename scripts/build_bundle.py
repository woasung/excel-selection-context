from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

try:
    import tomllib
except ImportError:  # pragma: no cover
    import tomli as tomllib  # type: ignore


ROOT = Path(__file__).resolve().parents[1]
PACKAGING_DIR = ROOT / "packaging"
ARTIFACTS_DIR = ROOT / "artifacts"
WORK_DIR = ARTIFACTS_DIR / "pyinstaller-work"
DIST_DIR = ARTIFACTS_DIR / "pyinstaller-dist"
SPECS_DIR = ARTIFACTS_DIR / "pyinstaller-spec"
STAGING_DIR = ARTIFACTS_DIR / "bundle-staging"
CLI_MANIFEST_PATH = PACKAGING_DIR / "third_party" / "excel-cli.json"
MCP_MANIFEST_PATH = PACKAGING_DIR / "third_party" / "excel-mcp.json"
APP_UPDATE_PATH = PACKAGING_DIR / "app-update.json"
CLI_SKILL_SOURCE_DIR = PACKAGING_DIR / "skills" / "excel-cli"
MCP_SKILL_SOURCE_DIR = PACKAGING_DIR / "skills" / "excel-mcp"
AGENTS_TEMPLATE_PATH = PACKAGING_DIR / "AGENTS.bundle.md"


def read_project_version() -> str:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return data["project"]["version"]


def read_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_app_update() -> dict:
    return json.loads(APP_UPDATE_PATH.read_text(encoding="utf-8"))


def clean_artifacts() -> None:
    if ARTIFACTS_DIR.exists():
        shutil.rmtree(ARTIFACTS_DIR)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    SPECS_DIR.mkdir(parents=True, exist_ok=True)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)


def pyinstaller_binary_paths() -> list[Path]:
    binary_dir = Path(sys.executable).resolve().parent / "Library" / "bin"
    required = [
        "ffi.dll",
        "libbz2.dll",
        "libexpat.dll",
        "liblzma.dll",
        "libcrypto-3-x64.dll",
        "libssl-3-x64.dll",
    ]
    paths: list[Path] = []
    for dll in required:
        path = binary_dir / dll
        if not path.exists():
            raise RuntimeError(
                f"Required DLL not found in active Python environment for bundle build: {path}"
            )
        paths.append(path)
    return paths


def pyinstaller_binary_args() -> list[str]:
    args: list[str] = []
    for path in pyinstaller_binary_paths():
        args.extend(["--add-binary", f"{path};."])
    return args


def run_pyinstaller(entry: Path, name: str, *, noconsole: bool = False) -> Path:
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--name",
        name,
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(WORK_DIR / name),
        "--specpath",
        str(SPECS_DIR),
        "--paths",
        str(ROOT / "src"),
        "--hidden-import",
        "pythoncom",
        "--hidden-import",
        "pywintypes",
        "--hidden-import",
        "win32timezone",
        "--collect-submodules",
        "win32com",
        str(entry),
    ]
    if noconsole:
        cmd.insert(6, "--noconsole")
    cmd[3:3] = pyinstaller_binary_args()
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    exe = DIST_DIR / f"{name}.exe"
    if not exe.exists():
        raise RuntimeError(f"PyInstaller did not produce {exe}")
    return exe


def download_release_binary(manifest: dict, extract_dir_name: str) -> Path:
    zip_path = ARTIFACTS_DIR / manifest["expected_filename"]
    req = urllib.request.Request(
        manifest["download_url"],
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(req) as response:
        zip_path.write_bytes(response.read())
    extract_dir = ARTIFACTS_DIR / extract_dir_name
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(extract_dir)
    exe_path = extract_dir / manifest["binary_relative_path"]
    if not exe_path.exists():
        raise RuntimeError(f"Bundled binary not found: {exe_path}")
    return exe_path


def render_template(path: Path, replacements: dict[str, str]) -> str:
    text = path.read_text(encoding="utf-8")
    for key, value in replacements.items():
        text = text.replace(f"{{{{{key}}}}}", value)
    return text


def stage_bundle(
    app_version: str,
    cli_manifest: dict,
    mcp_manifest: dict,
    app_update: dict,
    selection_mcp_exe: Path,
    daemon_exe: Path,
    excel_cli_exe: Path,
    excel_mcp_exe: Path,
) -> Path:
    bundle_root = STAGING_DIR / f"excel-selection-context-bundle-v{app_version}"
    bin_dir = bundle_root / "bin"
    cli_dir = bundle_root / "third_party" / "excel-cli"
    mcp_dir = bundle_root / "third_party" / "excel-mcp"
    cli_skill_dir = bundle_root / "skills" / "excel-cli"
    mcp_skill_dir = bundle_root / "skills" / "excel-mcp"
    bin_dir.mkdir(parents=True, exist_ok=True)
    cli_dir.mkdir(parents=True, exist_ok=True)
    mcp_dir.mkdir(parents=True, exist_ok=True)
    cli_skill_dir.parent.mkdir(parents=True, exist_ok=True)

    shutil.copy2(selection_mcp_exe, bin_dir / selection_mcp_exe.name)
    shutil.copy2(daemon_exe, bin_dir / daemon_exe.name)
    shutil.copy2(excel_cli_exe, cli_dir / "excelcli.exe")
    shutil.copy2(excel_mcp_exe, mcp_dir / "mcp-excel.exe")
    shutil.copy2(PACKAGING_DIR / "install.ps1", bundle_root / "install.ps1")
    shutil.copy2(PACKAGING_DIR / "uninstall.ps1", bundle_root / "uninstall.ps1")
    shutil.copy2(PACKAGING_DIR / "update.ps1", bundle_root / "update.ps1")
    if not AGENTS_TEMPLATE_PATH.exists():
        raise RuntimeError(f"Bundled AGENTS template not found: {AGENTS_TEMPLATE_PATH}")
    shutil.copy2(AGENTS_TEMPLATE_PATH, bundle_root / "AGENTS.bundle.md")

    if not CLI_SKILL_SOURCE_DIR.exists():
        raise RuntimeError(f"Bundled CLI skill source not found: {CLI_SKILL_SOURCE_DIR}")
    if not MCP_SKILL_SOURCE_DIR.exists():
        raise RuntimeError(f"Bundled MCP skill source not found: {MCP_SKILL_SOURCE_DIR}")
    shutil.copytree(CLI_SKILL_SOURCE_DIR, cli_skill_dir, dirs_exist_ok=True)
    shutil.copytree(MCP_SKILL_SOURCE_DIR, mcp_skill_dir, dirs_exist_ok=True)

    bundle_manifest = {
        "appVersion": app_version,
        "bundleName": app_update["bundle_name"],
        "update": {
            "githubRepo": app_update.get("github_repo", ""),
            "githubReleaseApiTemplate": app_update.get(
                "github_release_api_template",
                "https://api.github.com/repos/{repo}/releases/latest",
            ),
            "assetPattern": app_update.get(
                "asset_pattern",
                "excel-selection-context-bundle-v{version}.zip",
            ),
            "bundleName": app_update["bundle_name"],
        },
        "bundledExcelCli": {
            "name": cli_manifest["name"],
            "vendor": cli_manifest["vendor"],
            "version": cli_manifest["version"],
            "repoUrl": cli_manifest["repo_url"],
        },
        "bundledExcelMcp": {
            "name": mcp_manifest["name"],
            "vendor": mcp_manifest["vendor"],
            "version": mcp_manifest["version"],
            "repoUrl": mcp_manifest["repo_url"],
        },
    }
    (bundle_root / "bundle-manifest.json").write_text(
        json.dumps(bundle_manifest, indent=2),
        encoding="utf-8",
    )

    replacements = {
        "APP_VERSION": app_version,
        "EXCEL_CLI_NAME": cli_manifest["name"],
        "EXCEL_CLI_VENDOR": cli_manifest["vendor"],
        "EXCEL_CLI_VERSION": cli_manifest["version"],
        "EXCEL_CLI_LICENSE": cli_manifest["license"],
        "EXCEL_CLI_REPO_URL": cli_manifest["repo_url"],
        "EXCEL_CLI_DOWNLOAD_URL": cli_manifest["download_url"],
        "EXCEL_MCP_NAME": mcp_manifest["name"],
        "EXCEL_MCP_VENDOR": mcp_manifest["vendor"],
        "EXCEL_MCP_VERSION": mcp_manifest["version"],
        "EXCEL_MCP_LICENSE": mcp_manifest["license"],
        "EXCEL_MCP_REPO_URL": mcp_manifest["repo_url"],
        "EXCEL_MCP_DOWNLOAD_URL": mcp_manifest["download_url"],
    }
    (bundle_root / "README.bundle.md").write_text(
        render_template(PACKAGING_DIR / "README.bundle.md.tmpl", replacements),
        encoding="utf-8",
    )
    (bundle_root / "THIRD_PARTY_NOTICES.md").write_text(
        render_template(PACKAGING_DIR / "THIRD_PARTY_NOTICES.md.tmpl", replacements),
        encoding="utf-8",
    )
    return bundle_root


def create_zip(bundle_root: Path) -> Path:
    zip_path = ARTIFACTS_DIR / f"{bundle_root.name}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for file_path in bundle_root.rglob("*"):
            if file_path.is_file():
                archive.write(file_path, file_path.relative_to(bundle_root.parent))
    return zip_path


def main() -> int:
    app_version = read_project_version()
    cli_manifest = read_manifest(CLI_MANIFEST_PATH)
    mcp_manifest = read_manifest(MCP_MANIFEST_PATH)
    app_update = read_app_update()
    clean_artifacts()
    selection_mcp_exe = run_pyinstaller(
        ROOT / "scripts" / "entrypoint_mcp.py",
        "excel-selection-context-mcp",
    )
    daemon_exe = run_pyinstaller(
        ROOT / "scripts" / "entrypoint_daemon.py",
        "excel-selection-daemon",
        noconsole=True,
    )
    excel_cli_exe = download_release_binary(cli_manifest, "excel-cli-extract")
    excel_mcp_exe = download_release_binary(mcp_manifest, "excel-mcp-extract")
    bundle_root = stage_bundle(
        app_version,
        cli_manifest,
        mcp_manifest,
        app_update,
        selection_mcp_exe,
        daemon_exe,
        excel_cli_exe,
        excel_mcp_exe,
    )
    zip_path = create_zip(bundle_root)
    print(f"Bundle created: {zip_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
