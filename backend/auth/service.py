from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from repository.user_repository import UserRepository
from utility.password_handler import hash_password, verify_password
from utility.jwt_handler import create_access_token
from backend.auth.schema import RegisterRequest, LoginRequest, TokenResponse
from database.models.user import User


class AuthService:
    """
    Contains all authentication business logic.
    Has no knowledge of HTTP — it just raises exceptions or returns data.
    """

    def __init__(self, db: Session):
        self.user_repo = UserRepository(db)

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
