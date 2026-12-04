"""Security audit log: sign-in lockouts, role and account changes, ended sessions."""
from datetime import UTC, datetime

from pymongo.database import Database


def record(db: Database, action: str, *, actor: dict | None = None, target: dict | None = None,
           ip: str | None = None, **details) -> None:
    db.audit_log.insert_one({
        "action": action,
        "actor_id": actor["_id"] if actor else None, "actor_email": actor.get("email") if actor else None,
        "target_id": target["_id"] if target else None, "target_email": target.get("email") if target else None,
        "details": details, "ip": ip, "created_at": datetime.now(UTC),
    })
