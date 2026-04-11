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
MANIFEST_PATH = PACKAGING_DIR / "third_party" / "excel-mcp.json"
APP_UPDATE_PATH = PACKAGING_DIR / "app-update.json"
SKILL_SOURCE_DIR = PACKAGING_DIR / "skills" / "excel-mcp"


def read_project_version() -> str:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return data["project"]["version"]


def read_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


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


def pyinstaller_binary_args() -> list[str]:
    binary_dir = Path(sys.executable).resolve().parent / "Library" / "bin"
    required = [
        "ffi.dll",
        "libbz2.dll",
        "libexpat.dll",
        "liblzma.dll",
    ]
    args: list[str] = []
    for dll in required:
        path = binary_dir / dll
        if not path.exists():
            raise RuntimeError(f"Required DLL not found for bundle build: {path}")
        args.extend(["--add-binary", f"{path};."])
    return args


def run_pyinstaller(entry: Path, name: str) -> Path:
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
    cmd[3:3] = pyinstaller_binary_args()
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    exe = DIST_DIR / f"{name}.exe"
    if not exe.exists():
        raise RuntimeError(f"PyInstaller did not produce {exe}")
    return exe


def download_excel_mcp(manifest: dict) -> Path:
    zip_path = ARTIFACTS_DIR / manifest["expected_filename"]
    req = urllib.request.Request(manifest["download_url"], headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as response:
        zip_path.write_bytes(response.read())
    extract_dir = ARTIFACTS_DIR / "excel-mcp-extract"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(extract_dir)
    exe_path = extract_dir / manifest["binary_relative_path"]
    if not exe_path.exists():
        raise RuntimeError(f"Bundled excel MCP binary not found: {exe_path}")
    return exe_path


def render_template(path: Path, replacements: dict[str, str]) -> str:
    text = path.read_text(encoding="utf-8")
    for key, value in replacements.items():
        text = text.replace(f"{{{{{key}}}}}", value)
    return text


def stage_bundle(
    app_version: str,
    manifest: dict,
    app_update: dict,
    mcp_exe: Path,
    daemon_exe: Path,
    excel_exe: Path,
) -> Path:
    bundle_root = STAGING_DIR / f"excel-selection-context-bundle-v{app_version}"
    bin_dir = bundle_root / "bin"
    excel_dir = bundle_root / "third_party" / "excel-mcp"
    skill_dir = bundle_root / "skills" / "excel-mcp"
    bin_dir.mkdir(parents=True, exist_ok=True)
    excel_dir.mkdir(parents=True, exist_ok=True)
    skill_dir.parent.mkdir(parents=True, exist_ok=True)

    shutil.copy2(mcp_exe, bin_dir / mcp_exe.name)
    shutil.copy2(daemon_exe, bin_dir / daemon_exe.name)
    shutil.copy2(excel_exe, excel_dir / "mcp-excel.exe")
    shutil.copy2(PACKAGING_DIR / "install.ps1", bundle_root / "install.ps1")
    shutil.copy2(PACKAGING_DIR / "uninstall.ps1", bundle_root / "uninstall.ps1")
    shutil.copy2(PACKAGING_DIR / "update.ps1", bundle_root / "update.ps1")
    if not SKILL_SOURCE_DIR.exists():
        raise RuntimeError(f"Bundled skill source not found: {SKILL_SOURCE_DIR}")
    shutil.copytree(SKILL_SOURCE_DIR, skill_dir, dirs_exist_ok=True)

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
        "bundledExcelMcp": {
            "name": manifest["name"],
            "vendor": manifest["vendor"],
            "version": manifest["version"],
            "repoUrl": manifest["repo_url"],
        },
    }
    (bundle_root / "bundle-manifest.json").write_text(
        json.dumps(bundle_manifest, indent=2),
        encoding="utf-8",
    )

    replacements = {
        "APP_VERSION": app_version,
        "EXCEL_MCP_NAME": manifest["name"],
        "EXCEL_MCP_VENDOR": manifest["vendor"],
        "EXCEL_MCP_VERSION": manifest["version"],
        "EXCEL_MCP_LICENSE": manifest["license"],
        "EXCEL_MCP_REPO_URL": manifest["repo_url"],
        "EXCEL_MCP_DOWNLOAD_URL": manifest["download_url"],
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
    manifest = read_manifest()
    app_update = read_app_update()
    clean_artifacts()
    mcp_exe = run_pyinstaller(ROOT / "scripts" / "entrypoint_mcp.py", "excel-selection-context-mcp")
    daemon_exe = run_pyinstaller(ROOT / "scripts" / "entrypoint_daemon.py", "excel-selection-daemon")
    excel_exe = download_excel_mcp(manifest)
    bundle_root = stage_bundle(app_version, manifest, app_update, mcp_exe, daemon_exe, excel_exe)
    zip_path = create_zip(bundle_root)
    print(f"Bundle created: {zip_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
