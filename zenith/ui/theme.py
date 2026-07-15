"""Light/dark theming and RTL helpers for the UI."""

from __future__ import annotations

LIGHT_QSS = """
* { font-family: 'Segoe UI', 'Vazirmatn', sans-serif; font-size: 13px; }
QMainWindow, QWidget { background: #f5f6fa; color: #1f2430; }
#Sidebar { background: #1f2937; }
#Sidebar QPushButton {
    color: #e5e7eb; text-align: left; padding: 10px 16px; border: none;
    background: transparent;
}
#Sidebar QPushButton:hover { background: #374151; }
#Sidebar QPushButton:checked { background: #2563eb; color: white; }
QPushButton {
    background: #2563eb; color: white; border: none; padding: 8px 16px;
    border-radius: 6px;
}
QPushButton:hover { background: #1d4ed8; }
QLineEdit, QComboBox, QDateEdit {
    background: white; border: 1px solid #d1d5db; border-radius: 6px; padding: 6px;
}
QTableView { background: white; border: 1px solid #e5e7eb; gridline-color: #eef0f4; }
QHeaderView::section { background: #eef2ff; padding: 6px; border: none; }
"""

DARK_QSS = """
* { font-family: 'Segoe UI', 'Vazirmatn', sans-serif; font-size: 13px; }
QMainWindow, QWidget { background: #111827; color: #e5e7eb; }
#Sidebar { background: #0b1220; }
#Sidebar QPushButton {
    color: #cbd5e1; text-align: left; padding: 10px 16px; border: none;
    background: transparent;
}
#Sidebar QPushButton:hover { background: #1f2937; }
#Sidebar QPushButton:checked { background: #2563eb; color: white; }
QPushButton {
    background: #2563eb; color: white; border: none; padding: 8px 16px;
    border-radius: 6px;
}
QLineEdit, QComboBox, QDateEdit {
    background: #1f2937; border: 1px solid #374151; border-radius: 6px; padding: 6px;
}
QTableView { background: #1f2937; border: 1px solid #374151; }
QHeaderView::section { background: #1e293b; padding: 6px; border: none; }
"""


def stylesheet(dark: bool = False) -> str:
    return DARK_QSS if dark else LIGHT_QSS
