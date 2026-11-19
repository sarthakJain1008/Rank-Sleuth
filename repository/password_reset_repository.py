from typing import Optional
from sqlalchemy.orm import Session
from database.models.password_reset_token import PasswordResetToken
from utility.reset_token_handler import generate_reset_token, reset_token_expiry


class PasswordResetRepository:
    """Handles all DB operations for password-reset tokens."""

    def __init__(self, db: Session):
        self.db = db

    def create_token(self, user_id: int) -> str:
        """
        Invalidates any existing unused tokens for this user,
        then creates a fresh one. Returns the raw token string.
        """
        # Invalidate old tokens for this user
        self.db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used == False,  # noqa: E712
        ).update({"used": True})
        self.db.commit()

        raw_token = generate_reset_token()
        record = PasswordResetToken(
            user_id=user_id,
            token=raw_token,
            expires_at=reset_token_expiry(),
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return raw_token

    def get_valid_token(self, raw_token: str) -> Optional[PasswordResetToken]:
        """Returns the token record if it exists, is unused, and has not expired."""
        return (
            self.db.query(PasswordResetToken)
            .filter(
                PasswordResetToken.token == raw_token,
                PasswordResetToken.used == False,  # noqa: E712
            )
            .first()
        )

    def mark_used(self, record: PasswordResetToken) -> None:
        record.used = True
        self.db.commit()
