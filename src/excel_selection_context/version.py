from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # pragma: no cover
    import tomli as tomllib  # type: ignore


def _bundle_manifest_path() -> Path | None:
    if not getattr(sys, "frozen", False):
        return None

    executable = getattr(sys, "executable", "")
    if not executable:
        return None

    manifest_path = Path(executable).resolve().parent.parent / "bundle-manifest.json"
    if manifest_path.exists():
        return manifest_path
    return None


def _pyproject_path() -> Path | None:
    pyproject_path = Path(__file__).resolve().parents[2] / "pyproject.toml"
    if pyproject_path.exists():
        return pyproject_path
    return None


def current_app_version() -> str:
    manifest_path = _bundle_manifest_path()
    if manifest_path is not None:
        try:
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            payload = {}
        version = payload.get("appVersion")
        if isinstance(version, str) and version:
            return version

    pyproject_path = _pyproject_path()
    if pyproject_path is not None:
        try:
            payload = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            payload = {}
        project = payload.get("project", {})
        if isinstance(project, dict):
            version = project.get("version")
            if isinstance(version, str) and version:
                return version

    return "0.0.0"
