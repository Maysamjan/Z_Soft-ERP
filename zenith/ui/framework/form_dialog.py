"""A dialog that builds itself from a list of :class:`FieldSpec`.

Returns a plain ``dict`` of values and enforces required-field validation, so
screens never hand-build form layouts and validation is consistent everywhere.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QSpinBox,
    QVBoxLayout,
)
from PyQt6.QtCore import QDate

from zenith.ui.framework.fields import FieldSpec


class FormDialog(QDialog):
    def __init__(self, title: str, fields: list[FieldSpec],
                 values: dict[str, Any] | None = None) -> None:
        super().__init__()
        self.setWindowTitle(title)
        self.setMinimumWidth(420)
        self._fields = fields
        self._widgets: dict[str, Any] = {}
        values = values or {}

        layout = QVBoxLayout(self)
        form = QFormLayout()
        for spec in fields:
            widget = self._build_widget(spec, values.get(spec.key, spec.default))
            self._widgets[spec.key] = widget
            label = spec.label + (" *" if spec.required else "")
            form.addRow(label, widget)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _build_widget(self, spec: FieldSpec, value: Any):
        if spec.kind == "bool":
            w = QCheckBox()
            w.setChecked(bool(value))
            return w
        if spec.kind == "choice":
            w = QComboBox()
            w.addItems(spec.choices)
            if value is not None:
                idx = w.findText(str(value))
                if idx >= 0:
                    w.setCurrentIndex(idx)
            return w
        if spec.kind == "number":
            w = QSpinBox()
            w.setRange(0, 1_000_000)
            if value:
                w.setValue(int(value))
            return w
        if spec.kind == "date":
            w = QDateEdit()
            w.setCalendarPopup(True)
            w.setDate(QDate.currentDate())
            return w
        if spec.kind == "multiline":
            w = QPlainTextEdit()
            if value:
                w.setPlainText(str(value))
            return w
        w = QLineEdit()
        if value is not None:
            w.setText(str(value))
        return w

    def _widget_value(self, spec: FieldSpec) -> Any:
        w = self._widgets[spec.key]
        if spec.kind == "bool":
            return w.isChecked()
        if spec.kind == "choice":
            return w.currentText()
        if spec.kind == "number":
            return w.value()
        if spec.kind == "date":
            return w.date().toPyDate()
        if spec.kind == "multiline":
            return w.toPlainText().strip()
        return w.text().strip()

    def values(self) -> dict[str, Any]:
        return {spec.key: self._widget_value(spec) for spec in self._fields}

    def _on_accept(self) -> None:
        for spec in self._fields:
            value = self._widget_value(spec)
            if spec.required and (value is None or value == ""):
                QMessageBox.warning(self, "Validation", f"'{spec.label}' is required.")
                return
            if spec.kind == "decimal" and value not in (None, ""):
                try:
                    Decimal(str(value))
                except (InvalidOperation, ValueError):
                    QMessageBox.warning(self, "Validation", f"'{spec.label}' must be a number.")
                    return
        self.accept()


def prompt_form(title: str, fields: list[FieldSpec],
                values: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Show the dialog; return the values dict on OK, ``None`` on cancel."""
    dialog = FormDialog(title, fields, values)
    if dialog.exec() == QDialog.DialogCode.Accepted:
        return dialog.values()
    return None
