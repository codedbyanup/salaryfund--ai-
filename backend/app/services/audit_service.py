"""
Audit Logging Service for recording financial and state transition audit logs.
"""
import uuid
import json
from datetime import datetime, timezone
from typing import Any, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.rbac import AuditLog


class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log_action(
        self,
        action: str,
        entity_name: str,
        entity_id: str | None = None,
        user_id: uuid.UUID | None = None,
        role: str | None = None,
        meta: Dict[str, Any] | None = None,
    ) -> AuditLog:
        log_entry = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=entity_name,
            resource_id=str(entity_id) if entity_id else None,
            metadata_json=json.dumps(meta or {}),
            status="SUCCESS",
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(log_entry)
        await self.db.commit()
        return log_entry

