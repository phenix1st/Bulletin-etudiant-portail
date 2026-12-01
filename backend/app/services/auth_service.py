from datetime import UTC, datetime, timedelta

from app.core.config import get_settings
from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)
from app.db.firebase import get_rtdb_ref

settings = get_settings()


def create_session(*, actor_id: str, actor_role: str) -> str:
    raw_token = generate_session_token()
    token_hash = hash_session_token(raw_token)
    expires_at = int((datetime.now(UTC) + timedelta(seconds=settings.session_ttl_seconds)).timestamp())
    get_rtdb_ref("/").update(
        {
            f"sessions/{token_hash}": {
                "actor_id": actor_id,
                "actor_role": actor_role,
                "expires_at": expires_at,
                "revoked": False,
            },
            f"indexes/actorSessions/{actor_id}/{token_hash}": True,
        }
    )
    return raw_token


def revoke_session_by_token(raw_token: str) -> None:
    token_hash = hash_session_token(raw_token)
    session = get_rtdb_ref(f"sessions/{token_hash}").get()
    if session:
        get_rtdb_ref(f"sessions/{token_hash}/revoked").set(True)


def revoke_all_actor_sessions(*, actor_id: str) -> None:
    tokens = get_rtdb_ref(f"indexes/actorSessions/{actor_id}").get() or {}
    if not tokens:
        return
    updates = {f"sessions/{token_hash}/revoked": True for token_hash in tokens}
    get_rtdb_ref("/").update(updates)


def authenticate_student(*, matricule: str, password: str) -> tuple[str, dict, dict] | None:
    normalized = matricule.strip()
    student_id = get_rtdb_ref(f"indexes/studentByMatricule/{normalized}").get()
    if not student_id:
        return None
    student = get_rtdb_ref(f"students/{student_id}").get()
    account = get_rtdb_ref(f"studentAccounts/{student_id}").get()
    if not student or not account or account.get("is_deleted") or not account.get("is_active"):
        return None
    if not verify_password(password, account.get("password_hash", "")):
        return None
    get_rtdb_ref(f"studentAccounts/{student_id}/last_login").set(datetime.now(UTC).isoformat())
    return student_id, student, account


def authenticate_admin(*, username: str, password: str) -> tuple[str, dict] | None:
    normalized = username.strip()
    admin_id = get_rtdb_ref(f"indexes/adminByUsername/{normalized}").get()
    if not admin_id:
        return None
    admin = get_rtdb_ref(f"admins/{admin_id}").get()
    if not admin or admin.get("is_deleted") or not admin.get("is_active"):
        return None
    if not verify_password(password, admin.get("password_hash", "")):
        return None
    get_rtdb_ref(f"admins/{admin_id}/last_login").set(datetime.now(UTC).isoformat())
    return admin_id, admin


def change_actor_password(
    *,
    actor_id: str,
    actor_role: str,
    current_password: str,
    new_password: str,
) -> bool:
    path = f"studentAccounts/{actor_id}" if actor_role == "student" else f"admins/{actor_id}"
    account = get_rtdb_ref(path).get()
    if not account or not verify_password(current_password, account.get("password_hash", "")):
        return False
    get_rtdb_ref(path).update(
        {
            "password_hash": hash_password(new_password),
            "must_change_password": False,
            "updated_at": datetime.now(UTC).isoformat(),
        }
    )
    return True
