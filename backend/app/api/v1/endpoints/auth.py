"""
Auth API endpoints — /api/v1/auth/*

Handles registration, login, token refresh, logout, profile retrieval,
and self-service profile updates. All endpoints follow OpenAPI conventions
with explicit response models, status codes, and error documentation.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dtos.user_dtos import (
    ChangePasswordRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
)
from app.application.services.auth_service import AuthService
from app.application.services.user_service import UserService
from app.core.dependencies import get_current_user
from app.infrastructure.database.models import User, UserRole
from app.infrastructure.database.session import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ─────────────────────────────────────────────────────────────
# Dependency factories
# ─────────────────────────────────────────────────────────────


def get_auth_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    """Inject AuthService with a scoped database session."""
    return AuthService(db)


def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    """Inject UserService with a scoped database session."""
    return UserService(db)


# ─────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    responses={
        201: {"description": "Account created successfully."},
        409: {"description": "Email already registered."},
        422: {"description": "Validation error in request body."},
    },
)
async def register(
    payload: UserCreate,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    """
    Create a new user account.

    - **email**: Must be unique across the system.
    - **password**: Minimum 8 characters; must include upper, lower, and a digit.
    - **role**: Defaults to `candidate`. Cannot self-assign `admin`.
    """
    logger.info("POST /auth/register — email=%s", payload.email)

    # Prevent self-service admin registration
    if payload.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin accounts cannot be self-registered.",
        )

    return await auth_service.register(payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate and receive JWT tokens",
    responses={
        200: {"description": "Authentication successful."},
        401: {"description": "Invalid credentials."},
        403: {"description": "Account is deactivated."},
    },
)
async def login(
    payload: UserLogin,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """
    Authenticate with email and password.

    Returns a short-lived **access token** and a long-lived **refresh token**.
    Store the refresh token securely (HttpOnly cookie or secure client storage).
    """
    logger.info("POST /auth/login — email=%s", payload.email)
    return await auth_service.login(payload.email, payload.password)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh an access token using a refresh token",
    responses={
        200: {"description": "Token pair refreshed successfully."},
        401: {"description": "Invalid or expired refresh token."},
    },
)
async def refresh_tokens(
    payload: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """
    Exchange a valid refresh token for a new access/refresh token pair.

    The old refresh token is considered consumed after this call — clients
    should store and use only the newly issued tokens.
    """
    logger.info("POST /auth/refresh")
    return await auth_service.refresh_tokens(payload.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout (client-side token invalidation)",
    responses={200: {"description": "Logged out successfully."}},
)
async def logout(
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """
    Signal a logout event.

    Because this API uses stateless JWTs, the server does not maintain
    a token blocklist by default. The client is responsible for discarding
    both tokens from storage. If token revocation is required, integrate
    a Redis blocklist in AuthService.

    Returns a confirmation message.
    """
    logger.info("POST /auth/logout — user_id=%s", current_user.id)
    return {"detail": "Successfully logged out. Please discard your tokens."}


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current authenticated user's profile",
    responses={
        200: {"description": "Current user profile."},
        401: {"description": "Not authenticated."},
    },
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """
    Retrieve the profile of the currently authenticated user.

    Requires a valid Bearer access token in the `Authorization` header.
    """
    return UserResponse.model_validate(current_user)


@router.patch(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user's profile",
    responses={
        200: {"description": "Profile updated successfully."},
        401: {"description": "Not authenticated."},
        422: {"description": "Validation error."},
    },
)
async def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    """
    Partially update the authenticated user's own profile.

    Only the fields present in the request body are updated; omitted
    fields retain their current values.
    """
    logger.info("PATCH /auth/me — user_id=%s", current_user.id)
    return await user_service.update_profile(current_user.id, payload)


@router.post(
    "/change-password",
    status_code=status.HTTP_200_OK,
    summary="Change authenticated user's password",
    responses={
        200: {"description": "Password changed successfully."},
        401: {"description": "Old password is incorrect or not authenticated."},
        422: {"description": "Validation error."},
    },
)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict[str, str]:
    """
    Change the password for the currently authenticated user.

    Requires the current password to be provided for verification before
    the new password is applied.
    """
    logger.info("POST /auth/change-password — user_id=%s", current_user.id)
    await auth_service.change_password(current_user.id, payload)
    return {"detail": "Password changed successfully."}
