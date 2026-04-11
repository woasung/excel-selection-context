from __future__ import annotations

from typing import Any


def compute_preview_dimensions(row_count: int, column_count: int, max_cells: int) -> tuple[int, int, bool]:
    if row_count <= 0 or column_count <= 0:
        return 0, 0, False

    total = row_count * column_count
    if max_cells <= 0:
        max_cells = 1

    if total <= max_cells:
        return row_count, column_count, False

    if column_count <= max_cells:
        rows = max(1, max_cells // column_count)
        return rows, column_count, True

    return 1, max_cells, True


def normalize_matrix(raw: Any, rows: int, columns: int) -> list[list[Any]]:
    if rows <= 0 or columns <= 0:
        return []

    if rows == 1 and columns == 1:
        return [[raw]]

    if isinstance(raw, tuple):
        matrix: list[list[Any]] = []
        for row in raw:
            if isinstance(row, tuple):
                matrix.append(list(row))
            else:
                matrix.append([row])
        return matrix

    if isinstance(raw, list):
        matrix = []
        for row in raw:
            if isinstance(row, list):
                matrix.append(row)
            else:
                matrix.append([row])
        return matrix

    return [[raw]]
