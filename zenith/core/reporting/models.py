"""Report result container shared by the report service and exporters."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any


@dataclass
class ReportResult:
    code: str
    title: str
    columns: list[str]
    rows: list[list[Any]] = field(default_factory=list)
    totals: dict[str, Decimal] = field(default_factory=dict)
    meta: dict[str, Any] = field(default_factory=dict)

    def as_dicts(self) -> list[dict[str, Any]]:
        return [dict(zip(self.columns, row)) for row in self.rows]

    @property
    def row_count(self) -> int:
        return len(self.rows)
