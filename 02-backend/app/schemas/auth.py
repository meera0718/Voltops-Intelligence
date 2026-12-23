"""Pydantic schemas for authentication, Google OAuth, password reset & email verification."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, EmailStr, Field

UserRole = Literal[
    "super_admin",
    "org_admin",
    "fleet_manager",
    "depot_manager",
    "analyst",
    "admin",
    "dispatcher",
    "energy_manager",
    "viewer",
]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    role: UserRole = "analyst"
    organization_code: str = "VOLTOPS-IN"
    organization_name: str | None = Field(default=None, max_length=255)
    accept_terms: bool = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class GoogleAuthRequest(BaseModel):
    id_token: str | None = None
    code: str | None = None
    redirect_uri: str | None = None
    organization_code: str | None = None
    organization_name: str | None = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class UserResponse(BaseModel):
    id: str
    organization_id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    email_verified: bool = True
    auth_provider: str = "local"


class TokenResponse(BaseModel):
    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in_minutes: int = 60
    requires_email_verification: bool = False
    verification_sent: bool = False
    message: str | None = None
    user: UserResponse


class AuthProvidersResponse(BaseModel):
    google_enabled: bool
    google_client_id: str | None = None
    smtp_configured: bool
    require_email_verification: bool
