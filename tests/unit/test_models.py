from excel_selection_context.models import BlockedReason, SelectionResponse


def test_not_running_response() -> None:
    response = SelectionResponse.not_running()
    assert response.excel_running is False
    assert response.blocked_reason == BlockedReason.EXCEL_NOT_RUNNING


def test_blocked_response_sets_can_open_flag() -> None:
    response = SelectionResponse.blocked(
        BlockedReason.UNSAVED_CURRENT_WORKBOOK_REQUIRES_SAVE_FIRST,
        excel_running=True,
        workbook_name="Book1.xlsx",
        workbook_path="C:\\Book1.xlsx",
        workbook_saved=False,
    )
    assert response.can_open_with_excel_mcp is False

