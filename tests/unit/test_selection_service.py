from excel_selection_context.selection_service import compute_preview_dimensions, normalize_matrix


def test_compute_preview_dimensions_without_truncation() -> None:
    assert compute_preview_dimensions(10, 3, 50) == (10, 3, False)


def test_compute_preview_dimensions_truncates_rows_first() -> None:
    assert compute_preview_dimensions(10, 3, 12) == (4, 3, True)


def test_compute_preview_dimensions_truncates_to_single_row_when_columns_exceed_limit() -> None:
    assert compute_preview_dimensions(10, 8, 5) == (1, 5, True)


def test_normalize_matrix_handles_scalar() -> None:
    assert normalize_matrix("x", 1, 1) == [["x"]]


def test_normalize_matrix_handles_tuple_matrix() -> None:
    raw = ((1, 2), (3, 4))
    assert normalize_matrix(raw, 2, 2) == [[1, 2], [3, 4]]

