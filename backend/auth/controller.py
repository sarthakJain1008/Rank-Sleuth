from sqlalchemy.orm import Session
from backend.auth.schema import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    MessageResponse,
)
from backend.auth.service import AuthService


def register_controller(data: RegisterRequest, db: Session) -> UserResponse:
    """
    Calls AuthService to register a user,
    then serializes the ORM User object into a UserResponse.
    """
    service = AuthService(db)
    new_user = service.register(data)
    return UserResponse.model_validate(new_user)


def login_controller(data: LoginRequest, db: Session) -> TokenResponse:
    """
    Calls AuthService to validate credentials,
    then returns the JWT token response.
    """
    service = AuthService(db)
    return service.login(data)


def forgot_password_controller(data: ForgotPasswordRequest, db: Session) -> MessageResponse:
    service = AuthService(db)
    return service.forgot_password(data)


def reset_password_controller(data: ResetPasswordRequest, db: Session) -> MessageResponse:
    service = AuthService(db)
    return service.reset_password(data)
