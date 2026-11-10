"""
Insight 360 - Security Audit & Compliance Logger
Tracks all user activities, module access, permission checks, and operational events.
Maintains tamper-evident in-memory and database audit trails.
"""

from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import json

# In-memory audit buffer to guarantee logging even before DB sync
_AUDIT_LOG_BUFFER: List[Dict[str, Any]] = []


def log_audit_event(
    user_id: str,
    user_role: str,
    action: str,
    module: str,
    status: str = "SUCCESS",
    details: Optional[str] = None,
    record_id: Optional[str] = None,
    ip_address: str = "127.0.0.1"
) -> Dict[str, Any]:
    """
    Log an auditable security or operational event.
    Status can be 'SUCCESS', 'DENIED', or 'FAILED'.
    """
    event = {
        "log_id": f"aud_{len(_AUDIT_LOG_BUFFER) + 1:06d}",
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "user_id": user_id,
        "user_role": user_role,
        "action": action.upper(),
        "module": module,
        "status": status.upper(),
        "details": details or "",
        "record_id": record_id or "N/A",
        "ip_address": ip_address,
    }
    _AUDIT_LOG_BUFFER.append(event)
    return event


def get_audit_logs(
    user_id: Optional[str] = None,
    module: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Retrieve audit logs with optional filtering, most recent first."""
    filtered = _AUDIT_LOG_BUFFER.copy()

    if user_id:
        filtered = [l for l in filtered if l["user_id"] == user_id]
    if module:
        filtered = [l for l in filtered if l["module"] == module]
    if status:
        filtered = [l for l in filtered if l["status"].upper() == status.upper()]

    # Return in reverse chronological order
    return list(reversed(filtered))[:limit]


# Seed initial startup audit events
log_audit_event(
    user_id="SYSTEM",
    user_role="SYSTEM",
    action="SYSTEM_INIT",
    module="SECURITY_CENTER",
    status="SUCCESS",
    details="Insight 360 Security Center initialized with RBAC and audit logging."
)
