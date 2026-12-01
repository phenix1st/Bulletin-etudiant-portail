from datetime import UTC, datetime

from fastapi import Cookie, Depends, HTTPException, status

from app.core.security import hash_session_token
from app.db.firebase import get_rtdb_ref

SESSION_COOKIE_NAME = "portal_session"


async def get_current_session(
    portal_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> dict:
    if not portal_session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    token_hash = hash_session_token(portal_session)
    session = get_rtdb_ref(f"sessions/{token_hash}").get()
    now_ts = int(datetime.now(UTC).timestamp())
    if not session or session.get("revoked") or session.get("expires_at", 0) <= now_ts:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or invalid")
    return session


async def get_current_student(
    session: dict = Depends(get_current_session),
) -> tuple[str, dict, dict]:
    if session.get("actor_role") != "student":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Student access required")
    student_id = session["actor_id"]
    student = get_rtdb_ref(f"students/{student_id}").get()
    account = get_rtdb_ref(f"studentAccounts/{student_id}").get()
    if not student or not account:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not found")
    if account.get("is_deleted") or not account.get("is_active"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
    return student_id, student, account


async def get_current_admin(
    session: dict = Depends(get_current_session),
) -> tuple[str, dict]:
    if session.get("actor_role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required")
    admin_id = session["actor_id"]
    admin = get_rtdb_ref(f"admins/{admin_id}").get()
    if not admin or admin.get("is_deleted") or not admin.get("is_active"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
    return admin_id, admin
