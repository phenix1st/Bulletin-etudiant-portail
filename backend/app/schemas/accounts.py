from datetime import datetime
import uuid

from pydantic import BaseModel, Field


class StudentAccountItem(BaseModel):
    account_id: uuid.UUID
    student_id: uuid.UUID
    matricule: str
    first_name: str
    last_name: str
    is_active: bool
    is_deleted: bool
    must_change_password: bool
    last_login: datetime | None
    created_at: datetime


class CreateStudentAccountRequest(BaseModel):
    student_id: uuid.UUID


class CreateAdminAccountRequest(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role: str = Field(default="admin", pattern="^(admin|super_admin)$")


class AdminAccountItem(BaseModel):
    id: uuid.UUID
    username: str
    role: str
    is_active: bool
    is_deleted: bool
    must_change_password: bool
    last_login: datetime | None
    created_at: datetime


class ResetPasswordRequest(BaseModel):
    new_password: str | None = Field(default=None, min_length=8, max_length=128)
    revoke_sessions: bool = True


class PasswordResetResponse(BaseModel):
    temporary_password: str | None = None
    must_change_password: bool
    sessions_revoked: bool
