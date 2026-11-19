from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from database.connection import get_db
from backend.auth.schema import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    MessageResponse,
)
from backend.auth.controller import (
    register_controller,
    login_controller,
    forgot_password_controller,
    reset_password_controller,
)
from utility.dependencies import get_current_user
from database.models.user import User

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """
    Register a new user account.
    - Validates the email is not already taken
    - Hashes the password before storing
    """
    return register_controller(data, db)


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """
    Login with email and password.
    - Returns a JWT Bearer token on success
    - Use this token in the Authorization header for protected routes
    """
    return login_controller(data, db)


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def get_me(current_user: User = Depends(get_current_user)):
    """
    Returns the currently authenticated user's profile.
    - Requires a valid Bearer token in the Authorization header
    """
    return current_user


@router.post("/forgot-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def forgot_password(data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """
    Initiates the 'Forgot My Password' flow.
    - Accepts the user's registered email address
    - Creates a time-limited reset token (15 min by default)
    - In production: sends a reset link by email
    - In dev mode: returns the token directly in the response for testing
    - Always returns the same message regardless of whether the email exists
      (prevents user enumeration)
    """
    return forgot_password_controller(data, db)


@router.post("/reset-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):
    """
    Completes the 'Recover Password' flow.
    - Accepts the reset token (from the email link / dev response) and the new password
    - Validates the token is unused and not expired
    - Updates the hashed password in the database
    - Marks the token as used (one-time use)
    """
    return reset_password_controller(data, db)
