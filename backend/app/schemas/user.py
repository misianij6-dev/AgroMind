from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, field_validator

from app.core.rbac import Role
from app.schemas.common import APIModel


class UserCreate(APIModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, max_length=30)
    user_type: Literal["smallholder", "commercial", "extension_officer", "researcher", "other"] = "smallholder"

    @field_validator("password")
    @classmethod
    def strong_enough(cls, v: str) -> str:
        if v.isalpha() or v.isdigit():
            raise ValueError("Password must mix letters with numbers or symbols")
        return v


class LoginRequest(APIModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserUpdate(APIModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=30)
    user_type: Literal["smallholder", "commercial", "extension_officer", "researcher", "other"] | None = None
    county: str | None = Field(default=None, max_length=60)


class PasswordChange(APIModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class PasswordResetRequest(APIModel):
    email: EmailStr


class PasswordResetConfirm(APIModel):
    token: str = Field(min_length=10)
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(APIModel):
    id: str
    name: str
    email: EmailStr
    role: Role
    phone: str | None = None
    user_type: str | None = None
    county: str | None = None
    created_at: datetime


class AdminUserOut(UserOut):
    active: bool = True
    last_login_at: datetime | None = None
    farm_count: int = 0


class AdminUserList(APIModel):
    items: list[AdminUserOut]
    total: int
    page: int
    page_size: int


class AdminUserUpdate(APIModel):
    role: Role | None = None
    active: bool | None = None


class TokenOut(APIModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
