from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status

from app.api.deps import SESSION_COOKIE_NAME, get_current_session
from app.core.config import get_settings
from app.core.rate_limit import enforce_login_rate_limit
from app.db.firebase import get_rtdb_ref
from app.schemas.auth import (
    AdminLoginRequest,
    AuthUserResponse,
    ChangePasswordRequest,
    StudentLoginRequest,
)
from app.services.audit_service import record_audit_log
from app.services.auth_service import (
    authenticate_admin,
    authenticate_student,
    change_actor_password,
    create_session,
    revoke_all_actor_sessions,
    revoke_session_by_token,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()


def _set_session_cookie(response: Response, raw_token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=raw_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.session_ttl_seconds,
        path="/",
    )


@router.post("/student/login", response_model=AuthUserResponse, dependencies=[Depends(enforce_login_rate_limit)])
async def student_login(payload: StudentLoginRequest, response: Response) -> AuthUserResponse:
    result = authenticate_student(matricule=payload.matricule, password=payload.password)
    if not result:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid matricule or password")
    student_id, student, account = result
    raw_token = create_session(actor_id=student_id, actor_role="student")
    _set_session_cookie(response, raw_token)
    return AuthUserResponse(
        actor_id=student_id,
        actor_role="student",
        identifier=student["matricule"],
        must_change_password=account.get("must_change_password", False),
    )


@router.post("/admin/login", response_model=AuthUserResponse, dependencies=[Depends(enforce_login_rate_limit)])
async def admin_login(payload: AdminLoginRequest, response: Response) -> AuthUserResponse:
    result = authenticate_admin(username=payload.username, password=payload.password)
    if not result:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
    admin_id, admin = result
    raw_token = create_session(actor_id=admin_id, actor_role="admin")
    _set_session_cookie(response, raw_token)
    return AuthUserResponse(
        actor_id=admin_id,
        actor_role="admin",
        identifier=admin["username"],
        must_change_password=admin.get("must_change_password", False),
        admin_role=admin.get("role", "admin"),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    portal_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> None:
    if portal_session:
        revoke_session_by_token(portal_session)
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")


@router.get("/me", response_model=AuthUserResponse)
async def get_me(session: dict = Depends(get_current_session)) -> AuthUserResponse:
    actor_id = session["actor_id"]
    role = session["actor_role"]
    if role == "student":
        student = get_rtdb_ref(f"students/{actor_id}").get()
        acc = get_rtdb_ref(f"studentAccounts/{actor_id}").get()
        if not student or not acc or acc.get("is_deleted") or not acc.get("is_active"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account inactive")
        return AuthUserResponse(
            actor_id=actor_id,
            actor_role="student",
            identifier=student["matricule"],
            must_change_password=acc.get("must_change_password", False),
        )

    admin = get_rtdb_ref(f"admins/{actor_id}").get()
    if not admin or admin.get("is_deleted") or not admin.get("is_active"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account inactive")
    return AuthUserResponse(
        actor_id=actor_id,
        actor_role="admin",
        identifier=admin["username"],
        must_change_password=admin.get("must_change_password", False),
        admin_role=admin.get("role", "admin"),
    )


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: ChangePasswordRequest,
    session: dict = Depends(get_current_session),
) -> None:
    actor_id = session["actor_id"]
    role = session["actor_role"]
    ok = change_actor_password(
        actor_id=actor_id,
        actor_role=role,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    revoke_all_actor_sessions(actor_id=actor_id)
    record_audit_log(
        actor_id=actor_id,
        actor_role=role,
        action=f"{role}_password_changed",
        entity_type=f"{role}_account",
        entity_id=actor_id,
    )
