from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from database.connection import get_db
from backend.auth.schema import RegisterRequest, LoginRequest, TokenResponse, UserResponse
from backend.auth.controller import register_controller, login_controller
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
