"""Authentication use-cases."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse


class AuthService:
    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)
        self.db = db

    def register(self, payload: RegisterRequest) -> TokenResponse:
        if self.users.get_by_email(payload.email):
            raise ConflictError("Email is already registered")

        user = self.users.create(
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name.strip(),
        )
        self.db.commit()
        self.db.refresh(user)
        return self._token_response(user)

    def login(self, payload: LoginRequest) -> TokenResponse:
        # Uniform message — do not reveal whether email exists.
        user = self.users.get_by_email(payload.email)
        if user is None or not user.is_active:
            raise UnauthorizedError("Invalid credentials")
        if not verify_password(payload.password, user.password_hash):
            raise UnauthorizedError("Invalid credentials")
        return self._token_response(user)

    def get_me(self, user: User) -> UserResponse:
        return UserResponse.model_validate(user)

    def _token_response(self, user: User) -> TokenResponse:
        token = create_access_token(subject=str(user.id))
        return TokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )
