"""Reusable list screen: search + table + pagination + permission-aware toolbar.

Concrete screens supply a title, column headers, a ``load`` callback that
returns ``(rows, ids)`` for a search term/page, and optional handlers for
New/Edit/Delete/Print/Export. This gives every entity screen search, filtering,
pagination, empty-state and permission checks for free — so screens contain no
data-access code, only calls to services.
"""

from __future__ import annotations

from typing import Any, Callable

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from zenith.ui.framework.table_model import SimpleTableModel

LoadCallback = Callable[[str, int], tuple[list[list[Any]], list[Any]]]


class ListScreen(QWidget):
    def __init__(
        self,
        title: str,
        columns: list[str],
        load: LoadCallback,
        *,
        page_size: int = 25,
        can_create: bool = True,
        on_new: Callable[[], None] | None = None,
        on_edit: Callable[[Any], None] | None = None,
        on_delete: Callable[[Any], None] | None = None,
        on_print: Callable[[Any], None] | None = None,
        on_export: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self._load = load
        self._page = 0
        self._page_size = page_size
        self._on_new = on_new
        self._on_edit = on_edit
        self._on_delete = on_delete
        self._on_print = on_print
        self._on_export = on_export

        root = QVBoxLayout(self)
        header = QHBoxLayout()
        heading = QLabel(title)
        heading.setStyleSheet("font-size: 20px; font-weight: 600;")
        header.addWidget(heading)
        header.addStretch(1)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search…  (Ctrl+F)")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._on_search_changed)
        self.search.setMaximumWidth(280)
        header.addWidget(self.search)
        root.addLayout(header)

        toolbar = QHBoxLayout()
        self._buttons: dict[str, QPushButton] = {}
        if on_new and can_create:
            self._add_button(toolbar, "new", "New", on_new, shortcut="Ctrl+N")
        if on_edit:
            self._add_button(toolbar, "edit", "Edit", self._edit_selected)
        if on_delete:
            self._add_button(toolbar, "delete", "Delete", self._delete_selected)
        if on_print:
            self._add_button(toolbar, "print", "Print", self._print_selected)
        if on_export:
            self._add_button(toolbar, "export", "Export", on_export)
        self._add_button(toolbar, "refresh", "Refresh", self.reload, shortcut="F5")
        toolbar.addStretch(1)
        root.addLayout(toolbar)

        self.table = QTableView()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.model = SimpleTableModel(columns)
        self.table.setModel(self.model)
        self.table.doubleClicked.connect(lambda _idx: self._edit_selected())
        root.addWidget(self.table)

        self.empty_label = QLabel("No records yet. Click ‘New’ to add one.")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color:#888; padding:16px;")
        root.addWidget(self.empty_label)

        pager = QHBoxLayout()
        self.prev_btn = QPushButton("‹ Prev")
        self.next_btn = QPushButton("Next ›")
        self.page_label = QLabel("Page 1")
        self.prev_btn.clicked.connect(self._prev_page)
        self.next_btn.clicked.connect(self._next_page)
        pager.addStretch(1)
        pager.addWidget(self.prev_btn)
        pager.addWidget(self.page_label)
        pager.addWidget(self.next_btn)
        root.addLayout(pager)

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(200)
        self._debounce.timeout.connect(self.reload)

        self.reload()

    def _add_button(self, layout, key, text, handler, shortcut: str | None = None):
        btn = QPushButton(text)
        btn.clicked.connect(handler)
        if shortcut:
            btn.setShortcut(shortcut)
        layout.addWidget(btn)
        self._buttons[key] = btn

    # -- data ------------------------------------------------------------
    def reload(self) -> None:
        term = self.search.text().strip()
        try:
            rows, ids = self._load(term, self._page)
        except Exception as exc:  # surfaced, never swallowed silently
            QMessageBox.critical(self, "Error", f"Could not load data:\n{exc}")
            rows, ids = [], []
        self.model.set_rows(rows, ids)
        has_rows = bool(rows)
        self.table.setVisible(has_rows)
        self.empty_label.setVisible(not has_rows)
        self.page_label.setText(f"Page {self._page + 1}")
        self.prev_btn.setEnabled(self._page > 0)
        self.next_btn.setEnabled(len(rows) >= self._page_size)
        if has_rows:
            self.table.horizontalHeader().setSectionResizeMode(
                0, QHeaderView.ResizeMode.Stretch
            )

    def _on_search_changed(self, _text: str) -> None:
        self._page = 0
        self._debounce.start()

    def _prev_page(self) -> None:
        if self._page > 0:
            self._page -= 1
            self.reload()

    def _next_page(self) -> None:
        self._page += 1
        self.reload()

    def selected_id(self) -> Any:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        return self.model.row_id(rows[0].row())

    def _edit_selected(self) -> None:
        entity_id = self.selected_id()
        if entity_id is None or self._on_edit is None:
            return
        self._on_edit(entity_id)
        self.reload()

    def _delete_selected(self) -> None:
        entity_id = self.selected_id()
        if entity_id is None or self._on_delete is None:
            return
        if QMessageBox.question(self, "Confirm", "Delete the selected record?") \
                == QMessageBox.StandardButton.Yes:
            self._on_delete(entity_id)
            self.reload()

    def _print_selected(self) -> None:
        entity_id = self.selected_id()
        if entity_id is not None and self._on_print is not None:
            self._on_print(entity_id)
