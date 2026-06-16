"""
AuthService — application-layer orchestrator for authentication flows.

Handles user registration, credential verification, JWT token issuance,
token refresh, and password change. Raises HTTPException with appropriate
status codes so FastAPI routes can remain thin.
"""

from __future__ import annotations

import logging
from datetime import timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dtos.user_dtos import (
    ChangePasswordRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
)
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
    verify_refresh_token,
)
from app.infrastructure.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class AuthService:
    """
    Orchestrates all authentication-related business logic.

    Depends on :class:`UserRepository` for persistence and the security
    utilities in ``app.core.security`` for hashing and JWT operations.

    Parameters
    ----------
    db : AsyncSession
        The scoped async database session for the current request.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._user_repo = UserRepository(db)

    # ──────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────

    def _build_token_response(self, user_id: UUID, role: str) -> TokenResponse:
        """
        Build a token pair for the given user.

        Parameters
        ----------
        user_id : UUID
            The user's primary key — encoded as JWT ``sub``.
        role : str
            The user's role string — encoded in the access token.

        Returns
        -------
        TokenResponse
            Access token, refresh token, token type, and expiry seconds.
        """
        access_token = create_access_token(
            subject=user_id,
            role=role,
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
        refresh_token = create_refresh_token(
            subject=user_id,
            expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    # ──────────────────────────────────────────────────────────
    # Public service methods
    # ──────────────────────────────────────────────────────────

    async def register(self, user_create: UserCreate) -> UserResponse:
        """
        Register a new user account.

        Validates that the email is not already taken, hashes the password,
        and persists the user. Does NOT issue tokens — the caller should
        redirect to login after registration.

        Parameters
        ----------
        user_create : UserCreate
            Validated registration payload.

        Returns
        -------
        UserResponse
            The newly created user (without sensitive fields).

        Raises
        ------
        HTTPException 409
            If the email address is already registered.
        HTTPException 500
            If the database write fails for an unexpected reason.
        """
        logger.info("Registering new user: %s", user_create.email)

        if await self._user_repo.email_exists(user_create.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email '{user_create.email}' is already registered.",
            )

        try:
            hashed_password = get_password_hash(user_create.password)
            user = await self._user_repo.create(
                {
                    "email": user_create.email.lower().strip(),
                    "hashed_password": hashed_password,
                    "full_name": user_create.full_name,
                    "role": user_create.role,
                    "is_active": True,
                    "is_verified": False,
                }
            )
            logger.info(
                "User registered successfully id=%s email=%s",
                user.id,
                user.email,
            )
            return UserResponse.model_validate(user)
        except Exception as exc:
            logger.error("Registration failed for %s: %s", user_create.email, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Account creation failed. Please try again later.",
            ) from exc

    async def login(self, email: str, password: str) -> TokenResponse:
        """
        Authenticate a user with email and password.

        On success, updates ``last_login_at`` and returns a fresh token pair.

        Parameters
        ----------
        email : str
            The user's email address.
        password : str
            The plain-text password to verify.

        Returns
        -------
        TokenResponse
            JWT access token and refresh token.

        Raises
        ------
        HTTPException 401
            If credentials are invalid (email not found or wrong password).
        HTTPException 403
            If the account is deactivated.
        """
        logger.info("Login attempt for email=%s", email)

        user = await self._user_repo.get_by_email(email)

        # Use a generic message to avoid user enumeration
        invalid_credentials_exc = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

        if user is None:
            logger.warning("Login failed — email not found: %s", email)
            raise invalid_credentials_exc

        if not verify_password(password, user.hashed_password):
            logger.warning("Login failed — wrong password for user id=%s", user.id)
            raise invalid_credentials_exc

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated. Please contact support.",
            )

        # Update last login timestamp (fire-and-forget within session)
        try:
            await self._user_repo.update_last_login(user.id)
        except Exception as exc:
            # Non-fatal — log but continue
            logger.error(
                "Failed to update last_login_at for user id=%s: %s", user.id, exc
            )

        logger.info("User logged in successfully id=%s", user.id)
        return self._build_token_response(user.id, str(user.role))

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """
        Exchange a valid refresh token for a new token pair.

        Parameters
        ----------
        refresh_token : str
            A non-expired JWT refresh token issued by this service.

        Returns
        -------
        TokenResponse
            New access token and refresh token pair.

        Raises
        ------
        HTTPException 401
            If the refresh token is invalid, expired, or the user no longer exists.
        HTTPException 403
            If the user's account has been deactivated.
        """
        logger.info("Token refresh requested")

        try:
            payload = verify_refresh_token(refresh_token)
        except ValueError as exc:
            logger.warning("Invalid refresh token: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

        user_id_str: str | None = payload.get("sub")
        if not user_id_str:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed token payload.",
            )

        try:
            user_id = UUID(user_id_str)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Malformed token subject.",
            )

        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User associated with token not found.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated.",
            )

        logger.info("Tokens refreshed for user id=%s", user.id)
        return self._build_token_response(user.id, str(user.role))

    async def change_password(
        self,
        user_id: UUID,
        change_request: ChangePasswordRequest,
    ) -> None:
        """
        Change the password for an authenticated user.

        Verifies the old password before applying the new hash, so that
        a stolen session token alone cannot be used to lock out the owner.

        Parameters
        ----------
        user_id : UUID
            The authenticated user's primary key.
        change_request : ChangePasswordRequest
            Contains ``old_password`` and validated ``new_password``.

        Raises
        ------
        HTTPException 401
            If the old password does not match.
        HTTPException 404
            If the user record is not found (should not occur in normal flow).
        HTTPException 500
            If the database update fails.
        """
        logger.info("Password change requested for user id=%s", user_id)

        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        if not verify_password(change_request.old_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Current password is incorrect.",
            )

        try:
            new_hash = get_password_hash(change_request.new_password)
            await self._user_repo.update(user_id, {"hashed_password": new_hash})
            logger.info("Password changed for user id=%s", user_id)
        except Exception as exc:
            logger.error(
                "Password update failed for user id=%s: %s", user_id, exc
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Password update failed. Please try again later.",
            ) from exc
