from typing import Optional
from pydantic import BaseModel, EmailStr


# ── Request Schemas (what the client sends) ─────────────────────────────────

class RegisterRequest(BaseModel):
    full_name: Optional[str] = None
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


# ── Response Schemas (what the API returns) ──────────────────────────────────

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    full_name: Optional[str]
    email: str
    is_active: bool

    class Config:
        from_attributes = True  # lets Pydantic read from ORM objects


class MessageResponse(BaseModel):
    message: str
