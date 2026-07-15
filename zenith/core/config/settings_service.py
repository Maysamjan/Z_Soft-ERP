"""Read/write typed application settings (JSON values in the settings table)."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.models.settings import Setting


class SettingsService:
    def get(self, session: Session, key: str, default: Any = None) -> Any:
        stmt = select(Setting).where(Setting.key == key)
        row = session.execute(stmt).scalars().first()
        if row is None or row.value is None:
            return default
        try:
            return json.loads(row.value)
        except json.JSONDecodeError:
            return row.value

    def set(self, session: Session, key: str, value: Any, category: str = "general") -> None:
        stmt = select(Setting).where(Setting.key == key)
        row = session.execute(stmt).scalars().first()
        encoded = json.dumps(value, default=str)
        if row is None:
            session.add(Setting(key=key, value=encoded, category=category))
        else:
            row.value = encoded
        session.flush()

    def all(self, session: Session) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for row in session.execute(select(Setting)).scalars():
            try:
                result[row.key] = json.loads(row.value) if row.value else None
            except json.JSONDecodeError:
                result[row.key] = row.value
        return result
