"""A generic Qt table model wrapping a list of row tuples/lists."""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt


class SimpleTableModel(QAbstractTableModel):
    def __init__(self, columns: list[str], rows: list[list[Any]] | None = None) -> None:
        super().__init__()
        self._columns = columns
        self._rows: list[list[Any]] = rows or []
        # Optional parallel list of row identifiers (e.g. DB ids).
        self._ids: list[Any] = []

    def set_rows(self, rows: list[list[Any]], ids: list[Any] | None = None) -> None:
        self.beginResetModel()
        self._rows = rows
        self._ids = ids or []
        self.endResetModel()

    def row_id(self, row: int) -> Any:
        if 0 <= row < len(self._ids):
            return self._ids[row]
        return None

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._columns)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None
        value = self._rows[index.row()][index.column()]
        return "" if value is None else str(value)

    def headerData(  # noqa: N802
        self, section: int, orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            return self._columns[section]
        return section + 1
