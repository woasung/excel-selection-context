from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from .version import current_app_version


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class BindingSource(str, Enum):
    FOREGROUND = "foreground"
    LAST_SEEN = "last_seen"


class BlockedReason(str, Enum):
    EXCEL_NOT_RUNNING = "excel_not_running"
    EXCEL_NOT_BOUND = "excel_not_bound"
    SELECTION_UNAVAILABLE = "selection_unavailable"
    EDIT_MODE_BLOCKED = "edit_mode_blocked"
    MODAL_DIALOG_OPEN = "modal_dialog_open"
    WORKBOOK_PATH_UNAVAILABLE = "workbook_path_unavailable"
    UNSAVED_CURRENT_WORKBOOK_REQUIRES_SAVE_FIRST = "unsaved_current_workbook_requires_save_first"
    COM_CALL_FAILED = "com_call_failed"


class BridgeInfo(BaseModel):
    pid: int
    port: int
    token: str
    started_at: str = Field(default_factory=utc_now_iso)


class HealthResponse(BaseModel):
    bridge_version: str = Field(default_factory=current_app_version)
    pid: int
    port: int
    started_at: str
    excel_running: bool
    excel_bound: bool
    last_excel_pid: int | None = None
    last_seen_at: str | None = None


class SelectionRequest(BaseModel):
    include_values: bool = True
    include_formulas: bool = False
    max_cells: int = 5000


class SelectionResponse(BaseModel):
    excel_running: bool
    binding_source: BindingSource | None = None
    process_id: int | None = None
    workbook_name: str | None = None
    workbook_path: str | None = None
    workbook_saved: bool | None = None
    sheet_name: str | None = None
    range_a1: str | None = None
    active_cell_a1: str | None = None
    cell_count: int | None = None
    values2d: list[list[Any]] | None = None
    formulas2d: list[list[str | None]] | None = None
    truncated: bool = False
    can_open_with_excel_mcp: bool = False
    blocked_reason: BlockedReason | None = None
    timestamp: str = Field(default_factory=utc_now_iso)

    @classmethod
    def not_running(cls) -> "SelectionResponse":
        return cls(
            excel_running=False,
            blocked_reason=BlockedReason.EXCEL_NOT_RUNNING,
        )

    @classmethod
    def blocked(
        cls,
        reason: BlockedReason,
        *,
        excel_running: bool = True,
        binding_source: BindingSource | None = None,
        process_id: int | None = None,
        workbook_name: str | None = None,
        workbook_path: str | None = None,
        workbook_saved: bool | None = None,
        sheet_name: str | None = None,
        range_a1: str | None = None,
        active_cell_a1: str | None = None,
        cell_count: int | None = None,
    ) -> "SelectionResponse":
        return cls(
            excel_running=excel_running,
            binding_source=binding_source,
            process_id=process_id,
            workbook_name=workbook_name,
            workbook_path=workbook_path,
            workbook_saved=workbook_saved,
            sheet_name=sheet_name,
            range_a1=range_a1,
            active_cell_a1=active_cell_a1,
            cell_count=cell_count,
            blocked_reason=reason,
            can_open_with_excel_mcp=bool(workbook_saved and workbook_path),
        )
