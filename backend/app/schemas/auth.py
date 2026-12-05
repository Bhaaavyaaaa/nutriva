"""Pydantic schemas for authentication and the current user."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserPublic(BaseModel):
    """User data safe to return to the client - no password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    onboarding_complete: bool


class AuthResponse(BaseModel):
    """Returned by register and login: the token plus the user it belongs to."""

    access_token: str
    token_type: str = "bearer"
    user: UserPublic
