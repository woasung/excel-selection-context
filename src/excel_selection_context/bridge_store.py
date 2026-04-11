from __future__ import annotations

import json
from pathlib import Path

from .config import app_dir, bridge_path
from .models import BridgeInfo


def ensure_app_dir() -> Path:
    path = app_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_bridge_info(info: BridgeInfo, path: Path | None = None) -> Path:
    target = path or bridge_path()
    ensure_app_dir()
    tmp = target.with_suffix(".tmp")
    tmp.write_text(info.model_dump_json(indent=2), encoding="utf-8")
    tmp.replace(target)
    return target


def load_bridge_info(path: Path | None = None) -> BridgeInfo | None:
    target = path or bridge_path()
    if not target.exists():
        return None
    return BridgeInfo.model_validate(json.loads(target.read_text(encoding="utf-8")))


def delete_bridge_info(path: Path | None = None) -> None:
    target = path or bridge_path()
    if target.exists():
        target.unlink()

