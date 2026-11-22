from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from repository.user_repository import UserRepository
from repository.password_reset_repository import PasswordResetRepository
from utility.password_handler import hash_password, verify_password
from utility.jwt_handler import create_access_token
from utility.reset_token_handler import is_token_expired
from backend.auth.schema import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    MessageResponse,
)
from database.models.user import User


class AuthService:
    """
    Contains all authentication business logic.
    Has no knowledge of HTTP — it just raises exceptions or returns data.
    """

    def __init__(self, db: Session):
        self.user_repo = UserRepository(db)
        self.reset_repo = PasswordResetRepository(db)

    def register(self, data: RegisterRequest) -> User:
        """Registers a new user. Raises 400 if email is already taken."""
        if self.user_repo.email_exists(data.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"An account with email '{data.email}' already exists.",
            )

        hashed = hash_password(data.password)
        return self.user_repo.create(
            full_name=data.full_name,
            email=data.email,
            hashed_password=hashed,
        )

    def login(self, data: LoginRequest) -> TokenResponse:
        """Validates credentials and returns a JWT token on success."""
        user = self.user_repo.get_by_email(data.email)

        if not user or not verify_password(data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account has been deactivated.",
            )

        token = create_access_token(subject=user.id)
        return TokenResponse(access_token=token)

    def forgot_password(self, data: ForgotPasswordRequest) -> MessageResponse:
        """
        Initiates a password reset.
        Always returns the same message whether the email exists or not
        (prevents user enumeration / email harvesting).
        In production, send the token via email. Here it's returned directly
        for development convenience (token field is printed in the response).
        """
        generic_msg = (
            "If that email is registered, a password-reset link has been sent. "
            "Check your inbox (and spam folder)."
        )

        user = self.user_repo.get_by_email(data.email)
        if not user or not user.is_active:
            # Don't reveal whether the email exists
            return MessageResponse(message=generic_msg)

        raw_token = self.reset_repo.create_token(user.id)

        # ── In production: send raw_token via email ────────────────────────
        # from utility.email import send_reset_email
        # send_reset_email(to=user.email, token=raw_token)
        # ──────────────────────────────────────────────────────────────────
        # For dev: include the token in the response so you can test without SMTP
        return MessageResponse(
            message=f"{generic_msg} [DEV MODE — reset token: {raw_token}]"
        )

    def reset_password(self, data: ResetPasswordRequest) -> MessageResponse:
        """
        Validates the reset token and sets the new password.
        """
        record = self.reset_repo.get_valid_token(data.token)

        if record is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already-used reset token.",
            )

        if is_token_expired(record.expires_at):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reset token has expired. Please request a new one.",
            )

        user = self.user_repo.get_by_id(record.user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid reset token.",
            )

        # Update the password
        user.hashed_password = hash_password(data.new_password)
        self.reset_repo.mark_used(record)
        # Commit the password change (session shared through the same db)
        from sqlalchemy.orm import object_session
        object_session(user).commit()

        return MessageResponse(message="Password has been reset successfully. You can now log in.")
