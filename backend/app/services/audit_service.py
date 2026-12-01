from datetime import UTC, datetime
from typing import Any
import uuid

from app.db.firebase import get_rtdb_ref


def record_audit_log(
    *,
    actor_id: str | None,
    actor_role: str,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Persist an audit log entry in Firebase RTDB. Never pass plaintext passwords or hashes."""
    log_id = str(uuid.uuid4())
    get_rtdb_ref(f"auditLogs/{log_id}").set(
        {
            "actor_id": actor_id,
            "actor_role": actor_role,
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "metadata": metadata or {},
            "created_at": datetime.now(UTC).isoformat(),
        }
    )
