from __future__ import annotations

import ctypes
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from .models import BindingSource, BlockedReason, SelectionRequest, SelectionResponse
from .selection_service import compute_preview_dimensions, normalize_matrix

try:
    import pythoncom
    import win32com.client
    import win32gui
    import win32process
except ImportError:  # pragma: no cover - runtime dependency on Windows
    pythoncom = None
    win32com = None
    win32gui = None
    win32process = None


OBJID_NATIVEOM = -16 & 0xFFFFFFFF
GA_ROOT = 2
GA_ROOTOWNER = 3


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    ]


def _guid_from_uuid(value: uuid.UUID) -> GUID:
    data = value.bytes_le
    return GUID(
        int.from_bytes(data[0:4], "little"),
        int.from_bytes(data[4:6], "little"),
        int.from_bytes(data[6:8], "little"),
        (ctypes.c_ubyte * 8)(*data[8:16]),
    )


@dataclass
class BindingHandle:
    hwnd: int
    pid: int
    source: BindingSource


def _require_windows_modules() -> None:
    if not all((pythoncom, win32com, win32gui, win32process)):
        raise RuntimeError("pywin32 is required on Windows to access Excel.")


def _user32():
    return ctypes.windll.user32


def get_root_hwnd(hwnd: int) -> int:
    _require_windows_modules()
    return _user32().GetAncestor(hwnd, GA_ROOTOWNER) or _user32().GetAncestor(hwnd, GA_ROOT) or hwnd


def is_window_alive(hwnd: int | None) -> bool:
    _require_windows_modules()
    if not hwnd:
        return False
    return bool(win32gui.IsWindow(hwnd))


def _try_string(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _is_excel_window(hwnd: int) -> bool:
    _require_windows_modules()
    if not hwnd:
        return False
    root = get_root_hwnd(hwnd)
    try:
        return win32gui.GetClassName(root).upper() == "XLMAIN"
    except Exception:
        return False


def _normalize_a1_address(value: Any) -> str | None:
    text = _try_string(value)
    if text is None:
        return None
    return text.replace("$", "")


def get_foreground_excel_binding() -> BindingHandle | None:
    _require_windows_modules()
    hwnd = win32gui.GetForegroundWindow()
    if not _is_excel_window(hwnd):
        return None
    root = get_root_hwnd(hwnd)
    _, pid = win32process.GetWindowThreadProcessId(root)
    return BindingHandle(hwnd=root, pid=pid, source=BindingSource.FOREGROUND)


def _enumerate_excel_windows() -> list[BindingHandle]:
    _require_windows_modules()
    windows: list[BindingHandle] = []

    def _callback(hwnd: int, _: Any) -> bool:
        if not _is_excel_window(hwnd):
            return True
        root = get_root_hwnd(hwnd)
        if not win32gui.IsWindowVisible(root):
            return True
        title = _try_string(win32gui.GetWindowText(root))
        if not title:
            return True
        _, pid = win32process.GetWindowThreadProcessId(root)
        windows.append(BindingHandle(hwnd=root, pid=pid, source=BindingSource.LAST_SEEN))
        return True

    win32gui.EnumWindows(_callback, None)
    deduped: dict[int, BindingHandle] = {}
    for binding in windows:
        deduped[binding.hwnd] = binding
    return list(deduped.values())


def get_single_excel_binding() -> BindingHandle | None:
    windows = _enumerate_excel_windows()
    if len(windows) == 1:
        return windows[0]
    return None


def find_any_excel_window() -> bool:
    _require_windows_modules()
    try:
        return bool(win32gui.FindWindow("XLMAIN", None))
    except Exception:
        return False


def get_pid_for_hwnd(hwnd: int) -> int:
    _require_windows_modules()
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    return pid


@contextmanager
def _coinitialized():
    _require_windows_modules()
    pythoncom.CoInitialize()
    try:
        yield
    finally:
        pythoncom.CoUninitialize()


def get_excel_application_from_hwnd(hwnd: int):
    _require_windows_modules()
    iid = _guid_from_uuid(uuid.UUID(str(pythoncom.IID_IDispatch)))
    ptr = ctypes.c_void_p()
    root = int(get_root_hwnd(hwnd))
    native_target = root

    def _callback(child_hwnd: int, _: Any) -> bool:
        nonlocal native_target
        try:
            if win32gui.GetClassName(child_hwnd) == "EXCEL7":
                native_target = child_hwnd
                return False
        except Exception:
            pass
        return True

    win32gui.EnumChildWindows(root, _callback, None)
    hr = ctypes.oledll.oleacc.AccessibleObjectFromWindow(
        native_target,
        OBJID_NATIVEOM,
        ctypes.byref(iid),
        ctypes.byref(ptr),
    )
    if hr != 0 or not ptr.value:
        raise RuntimeError(f"AccessibleObjectFromWindow failed: HRESULT=0x{hr:08X}")
    dispatch = pythoncom.ObjectFromAddress(ptr.value, pythoncom.IID_IDispatch)
    obj = win32com.client.Dispatch(dispatch)
    return getattr(obj, "Application", obj)


def _build_preview_range(selection: Any, request: SelectionRequest) -> tuple[Any, int, int, int, bool]:
    rows = int(selection.Rows.Count)
    cols = int(selection.Columns.Count)
    cell_count = rows * cols
    preview_rows, preview_cols, truncated = compute_preview_dimensions(rows, cols, request.max_cells)
    preview = selection.Resize(preview_rows, preview_cols) if truncated else selection
    return preview, rows, cols, cell_count, truncated


def capture_selection_from_binding(binding: BindingHandle, request: SelectionRequest) -> SelectionResponse:
    _require_windows_modules()
    app = workbook = sheet = selection = active_cell = preview = None
    with _coinitialized():
        try:
            app = get_excel_application_from_hwnd(binding.hwnd)
            workbook = getattr(app, "ActiveWorkbook", None)
            sheet = getattr(app, "ActiveSheet", None)
            selection = getattr(app, "Selection", None)
            active_cell = getattr(app, "ActiveCell", None)

            if workbook is None or sheet is None or selection is None or not hasattr(selection, "Address"):
                return SelectionResponse.blocked(
                    BlockedReason.SELECTION_UNAVAILABLE,
                    excel_running=True,
                    binding_source=binding.source,
                    process_id=binding.pid,
                )

            preview, _, _, cell_count, truncated = _build_preview_range(selection, request)

            workbook_path = _try_string(getattr(workbook, "FullName", None))
            workbook_folder = _try_string(getattr(workbook, "Path", None))
            if not workbook_folder:
                workbook_path = None

            workbook_saved = bool(workbook_path) and bool(getattr(workbook, "Saved", False))
            can_open = bool(workbook_saved and workbook_path)

            blocked_reason = None
            if workbook_path is None:
                blocked_reason = BlockedReason.WORKBOOK_PATH_UNAVAILABLE
            elif not workbook_saved:
                blocked_reason = BlockedReason.UNSAVED_CURRENT_WORKBOOK_REQUIRES_SAVE_FIRST

            values2d = None
            formulas2d = None
            if request.include_values:
                values2d = normalize_matrix(preview.Value2, int(preview.Rows.Count), int(preview.Columns.Count))
            if request.include_formulas:
                formulas2d = normalize_matrix(preview.Formula, int(preview.Rows.Count), int(preview.Columns.Count))

            return SelectionResponse(
                excel_running=True,
                binding_source=binding.source,
                process_id=binding.pid,
                workbook_name=_try_string(getattr(workbook, "Name", None)),
                workbook_path=workbook_path,
                workbook_saved=workbook_saved,
                sheet_name=_try_string(getattr(sheet, "Name", None)),
                range_a1=_normalize_a1_address(selection.Address),
                active_cell_a1=_normalize_a1_address(active_cell.Address if active_cell is not None else None),
                cell_count=cell_count,
                values2d=values2d,
                formulas2d=formulas2d,
                truncated=truncated,
                can_open_with_excel_mcp=can_open,
                blocked_reason=blocked_reason,
            )
        finally:
            preview = None
            active_cell = None
            selection = None
            sheet = None
            workbook = None
            app = None
