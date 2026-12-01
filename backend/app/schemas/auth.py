import uuid

from pydantic import BaseModel, Field


class StudentLoginRequest(BaseModel):
    matricule: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class AdminLoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AuthUserResponse(BaseModel):
    actor_id: uuid.UUID
    actor_role: str
    identifier: str
    must_change_password: bool
    admin_role: str | None = None
