from __future__ import annotations

from types import SimpleNamespace

import excel_selection_context.excel_binding as binding
from excel_selection_context.models import BindingSource, SelectionRequest


class _Counter:
    def __init__(self, count: int):
        self.Count = count


class _Range:
    def __init__(self, address: str, values, formulas=None, rows: int = 1, cols: int = 1):
        self.Address = address
        self.Value2 = values
        self.Formula = formulas if formulas is not None else values
        self.Rows = _Counter(rows)
        self.Columns = _Counter(cols)

    def Resize(self, rows: int, cols: int):
        return _Range(self.Address, self.Value2, self.Formula, rows=rows, cols=cols)


def test_capture_selection_initializes_and_uninitializes_com(monkeypatch) -> None:
    calls: list[str] = []

    monkeypatch.setattr(
        binding,
        "pythoncom",
        SimpleNamespace(CoInitialize=lambda: calls.append("init"), CoUninitialize=lambda: calls.append("uninit")),
    )
    monkeypatch.setattr(binding, "win32com", object())
    monkeypatch.setattr(binding, "win32gui", object())
    monkeypatch.setattr(binding, "win32process", object())

    app = SimpleNamespace(
        ActiveWorkbook=SimpleNamespace(Name="Book1.xlsx", FullName=r"C:\Book1.xlsx", Path=r"C:\\", Saved=True),
        ActiveSheet=SimpleNamespace(Name="Sheet1"),
        Selection=_Range("$A$1", "hello"),
        ActiveCell=_Range("$A$1", "hello"),
    )
    monkeypatch.setattr(binding, "get_excel_application_from_hwnd", lambda hwnd: app)

    response = binding.capture_selection_from_binding(
        binding.BindingHandle(hwnd=1, pid=100, source=BindingSource.FOREGROUND),
        SelectionRequest(),
    )

    assert response.workbook_name == "Book1.xlsx"
    assert response.range_a1 == "A1"
    assert response.values2d == [["hello"]]
    assert calls == ["init", "uninit"]


def test_capture_selection_uninitializes_com_on_failure(monkeypatch) -> None:
    calls: list[str] = []

    monkeypatch.setattr(
        binding,
        "pythoncom",
        SimpleNamespace(CoInitialize=lambda: calls.append("init"), CoUninitialize=lambda: calls.append("uninit")),
    )
    monkeypatch.setattr(binding, "win32com", object())
    monkeypatch.setattr(binding, "win32gui", object())
    monkeypatch.setattr(binding, "win32process", object())
    monkeypatch.setattr(binding, "get_excel_application_from_hwnd", lambda hwnd: (_ for _ in ()).throw(RuntimeError("boom")))

    try:
        binding.capture_selection_from_binding(
            binding.BindingHandle(hwnd=1, pid=100, source=BindingSource.FOREGROUND),
            SelectionRequest(),
        )
    except RuntimeError as exc:
        assert str(exc) == "boom"
    else:
        raise AssertionError("RuntimeError was expected")

    assert calls == ["init", "uninit"]
