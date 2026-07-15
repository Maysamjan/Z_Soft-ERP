"""Append-only audit logging.

The service only ever *adds* rows. There is deliberately no update/delete API,
so ordinary application code cannot tamper with the trail.
"""

from __future__ import annotations

import json
import logging
import socket
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from zenith.core.authorization.security_context import SecurityContext
from zenith.core.models.audit import AuditLog

logger = logging.getLogger(__name__)


def _machine_name() -> str:
    try:
        return socket.gethostname()
    except OSError:  # pragma: no cover
        return "unknown"


class AuditService:
    def log(
        self,
        session: Session,
        ctx: SecurityContext,
        action: str,
        entity: str | None = None,
        entity_id: Any = None,
        *,
        old_values: dict | None = None,
        new_values: dict | None = None,
    ) -> None:
        """Record an auditable action within the caller's transaction."""
        session.add(
            AuditLog(
                user_id=ctx.user_id,
                username=ctx.username,
                action=action,
                entity=entity,
                entity_id=None if entity_id is None else str(entity_id),
                old_values=json.dumps(old_values, default=str) if old_values else None,
                new_values=json.dumps(new_values, default=str) if new_values else None,
                machine=_machine_name(),
                created_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
        )
