from datetime import UTC, datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.api.deps import get_current_admin
from app.core.security import generate_temporary_password, hash_password
from app.db.firebase import get_rtdb_ref
from app.schemas.accounts import (
    CreateAdminAccountRequest,
    CreateStudentAccountRequest,
    PasswordResetResponse,
    ResetPasswordRequest,
)
from app.services.audit_service import record_audit_log
from app.services.auth_service import revoke_all_actor_sessions

router = APIRouter(prefix="/api/admin/accounts", tags=["admin-accounts"])


@router.get("/students")
async def list_student_accounts(
    search: str | None = Query(default=None, max_length=100),
    is_active: bool | None = Query(default=None),
    include_deleted: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: tuple[str, dict] = Depends(get_current_admin),
) -> list[dict]:
    accounts = get_rtdb_ref("studentAccounts").get() or {}
    students = get_rtdb_ref("students").get() or {}
    results: list[dict] = []
    term = search.strip().lower() if search else None

    for sid, acc in accounts.items():
        if not include_deleted and acc.get("is_deleted"):
            continue
        if is_active is not None and acc.get("is_active") is not is_active:
            continue
        stu = students.get(sid)
        if not stu:
            continue
        if term and not (
            term in stu.get("matricule", "").lower()
            or term in stu.get("first_name", "").lower()
            or term in stu.get("last_name", "").lower()
        ):
            continue
        results.append(
            {
                "account_id": sid,
                "student_id": sid,
                "matricule": stu.get("matricule", ""),
                "first_name": stu.get("first_name", ""),
                "last_name": stu.get("last_name", ""),
                "is_active": acc.get("is_active", True),
                "is_deleted": acc.get("is_deleted", False),
                "must_change_password": acc.get("must_change_password", False),
                "last_login": acc.get("last_login"),
                "created_at": acc.get("created_at"),
            }
        )
    return results[offset : offset + limit]


@router.post("/students", response_model=PasswordResetResponse, status_code=status.HTTP_201_CREATED)
async def create_student_account(
    payload: CreateStudentAccountRequest,
    current_admin: tuple[str, dict] = Depends(get_current_admin),
) -> PasswordResetResponse:
    admin_id, _ = current_admin
    sid = str(payload.student_id)
    student = get_rtdb_ref(f"students/{sid}").get()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    existing = get_rtdb_ref(f"studentAccounts/{sid}").get()
    if existing and not existing.get("is_deleted"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student already has an active account")

    temp_pwd = generate_temporary_password()
    now = datetime.now(UTC).isoformat()
    get_rtdb_ref(f"studentAccounts/{sid}").set(
        {
            "password_hash": hash_password(temp_pwd),
            "is_active": True,
            "is_deleted": False,
            "must_change_password": True,
            "last_login": None,
            "deleted_at": None,
            "created_at": existing.get("created_at", now) if existing else now,
            "updated_at": now,
        }
    )
    record_audit_log(
        actor_id=admin_id,
        actor_role="admin",
        action="student_account_created",
        entity_type="student_account",
        entity_id=sid,
        metadata={"matricule": student.get("matricule")},
    )
    return PasswordResetResponse(
        temporary_password=temp_pwd,
        must_change_password=True,
        sessions_revoked=False,
    )


@router.post("/students/bulk-generate")
async def bulk_generate_new_student_passwords(
    current_admin: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    """Generate accounts and temporary passwords ONLY for students without an existing account."""
    admin_id, _ = current_admin
    students = get_rtdb_ref("students").get() or {}
    accounts = get_rtdb_ref("studentAccounts").get() or {}

    now = datetime.now(UTC).isoformat()
    updates: dict = {}
    generated: list[dict[str, str]] = []

    for sid, stu in students.items():
        if sid in accounts and not accounts[sid].get("is_deleted"):
            continue
        temp_pwd = generate_temporary_password()
        updates[f"studentAccounts/{sid}"] = {
            "password_hash": hash_password(temp_pwd),
            "is_active": True,
            "is_deleted": False,
            "must_change_password": True,
            "last_login": None,
            "deleted_at": None,
            "created_at": now,
            "updated_at": now,
        }
        generated.append(
            {
                "matricule": stu.get("matricule", ""),
                "full_name": f"{stu.get('last_name', '')} {stu.get('first_name', '')}".strip(),
                "temporary_password": temp_pwd,
            }
        )

    if updates:
        get_rtdb_ref("/").update(updates)
        record_audit_log(
            actor_id=admin_id,
            actor_role="admin",
            action="student_accounts_bulk_generated",
            entity_type="student_account",
            metadata={"count": len(generated)},
        )

    return {"created_count": len(generated), "credentials": generated}


@router.post("/students/{student_id}/reset-password", response_model=PasswordResetResponse)
async def reset_student_password(
    student_id: str,
    payload: ResetPasswordRequest,
    current_admin: tuple[str, dict] = Depends(get_current_admin),
) -> PasswordResetResponse:
    admin_id, _ = current_admin
    acc = get_rtdb_ref(f"studentAccounts/{student_id}").get()
    if not acc or acc.get("is_deleted"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student account not found")

    temp_pwd = payload.new_password or generate_temporary_password()
    get_rtdb_ref(f"studentAccounts/{student_id}").update(
        {
            "password_hash": hash_password(temp_pwd),
            "must_change_password": True,
            "updated_at": datetime.now(UTC).isoformat(),
        }
    )
    if payload.revoke_sessions:
        revoke_all_actor_sessions(actor_id=student_id)

    record_audit_log(
        actor_id=admin_id,
        actor_role="admin",
        action="student_password_reset",
        entity_type="student_account",
        entity_id=student_id,
        metadata={"sessions_revoked": payload.revoke_sessions},
    )
    return PasswordResetResponse(
        temporary_password=None if payload.new_password else temp_pwd,
        must_change_password=True,
        sessions_revoked=payload.revoke_sessions,
    )


@router.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student_account(
    student_id: str,
    current_admin: tuple[str, dict] = Depends(get_current_admin),
) -> None:
    admin_id, _ = current_admin
    acc = get_rtdb_ref(f"studentAccounts/{student_id}").get()
    if not acc or acc.get("is_deleted"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student account not found")

    get_rtdb_ref(f"studentAccounts/{student_id}").update(
        {
            "is_deleted": True,
            "is_active": False,
            "deleted_at": datetime.now(UTC).isoformat(),
        }
    )
    revoke_all_actor_sessions(actor_id=student_id)
    record_audit_log(
        actor_id=admin_id,
        actor_role="admin",
        action="student_account_deleted",
        entity_type="student_account",
        entity_id=student_id,
    )


@router.get("/admins")
async def list_admin_accounts(
    _: tuple[str, dict] = Depends(get_current_admin),
) -> list[dict]:
    admins = get_rtdb_ref("admins").get() or {}
    return [
        {
            "id": aid,
            "username": a.get("username"),
            "role": a.get("role", "admin"),
            "is_active": a.get("is_active", True),
            "is_deleted": a.get("is_deleted", False),
            "must_change_password": a.get("must_change_password", False),
            "last_login": a.get("last_login"),
            "created_at": a.get("created_at"),
        }
        for aid, a in admins.items()
        if not a.get("is_deleted")
    ]


@router.post("/admins", response_model=PasswordResetResponse, status_code=status.HTTP_201_CREATED)
async def create_admin_account(
    payload: CreateAdminAccountRequest,
    current_admin: tuple[str, dict] = Depends(get_current_admin),
) -> PasswordResetResponse:
    admin_id, admin = current_admin
    if payload.role == "super_admin" and admin.get("role") != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a super_admin can create another super_admin",
        )
    username = payload.username.strip()
    if get_rtdb_ref(f"indexes/adminByUsername/{username}").get():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")

    temp_pwd = payload.password or generate_temporary_password()
    new_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()
    get_rtdb_ref("/").update(
        {
            f"admins/{new_id}": {
                "username": username,
                "password_hash": hash_password(temp_pwd),
                "role": payload.role,
                "is_active": True,
                "is_deleted": False,
                "must_change_password": payload.password is None,
                "last_login": None,
                "created_at": now,
            },
            f"indexes/adminByUsername/{username}": new_id,
        }
    )
    record_audit_log(
        actor_id=admin_id,
        actor_role="admin",
        action="admin_account_created",
        entity_type="admin_account",
        entity_id=new_id,
        metadata={"username": username, "role": payload.role},
    )
    return PasswordResetResponse(
        temporary_password=None if payload.password else temp_pwd,
        must_change_password=payload.password is None,
        sessions_revoked=False,
    )


class PurgeAcademicDataRequest(BaseModel):
    confirm: str


@router.post("/purge-academic-data")
async def purge_old_academic_data(
    payload: PurgeAcademicDataRequest,
    current_admin: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    admin_id, _ = current_admin
    if payload.confirm != "PURGE_ALL_ACADEMIC_DATA":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirmation string 'PURGE_ALL_ACADEMIC_DATA' is required.",
        )

    get_rtdb_ref("/").update(
        {
            "grades": None,
            "semesterResults": None,
            "annualSummaries": None,
            "semesterAttempts": None,
            "enrollments": None,
            "classCourses": None,
            "importBatches": None,
            "importErrors": None,
            "indexes/studentEnrollments": None,
            "indexes/studentAttempts": None,
            "indexes/enrollmentByStudentClass": None,
            "indexes/attemptByKey": None,
        }
    )
    record_audit_log(
        actor_id=admin_id,
        actor_role="admin",
        action="academic_data_purged",
        entity_type="system",
        metadata={"note": "All old academic results, enrollments, and imports removed"},
    )
    return {
        "status": "purged",
        "message": "Toutes les anciennes données académiques ont été supprimées (les PDF ne sont jamais stockés de façon permanente).",
    }
