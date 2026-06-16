"""
API Integration tests for auth and user endpoints.
"""
import pytest
from httpx import AsyncClient

from app.infrastructure.database.models import User, UserRole
from tests.conftest import get_auth_headers


@pytest.mark.integration
class TestAuthEndpoints:
    """Tests for authentication API endpoints."""

    async def test_register_candidate(self, client: AsyncClient):
        """New candidate can register successfully."""
        response = await client.post("/api/v1/auth/register", json={
            "email": "newuser@test.com",
            "password": "SecurePass@123",
            "full_name": "New User",
            "role": "candidate",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@test.com"
        assert data["role"] == "candidate"
        assert "hashed_password" not in data

    async def test_register_duplicate_email(self, client: AsyncClient, candidate_user: User):
        """Registering with an existing email returns 409."""
        response = await client.post("/api/v1/auth/register", json={
            "email": candidate_user.email,
            "password": "SecurePass@123",
            "full_name": "Another User",
            "role": "candidate",
        })
        assert response.status_code == 409

    async def test_register_weak_password(self, client: AsyncClient):
        """Weak password should be rejected."""
        response = await client.post("/api/v1/auth/register", json={
            "email": "weak@test.com",
            "password": "weak",
            "full_name": "Weak User",
            "role": "candidate",
        })
        assert response.status_code == 422

    async def test_login_success(self, client: AsyncClient, candidate_user: User):
        """Valid credentials return access and refresh tokens."""
        response = await client.post("/api/v1/auth/login", json={
            "email": "candidate@test.com",
            "password": "TestPass@123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient, candidate_user: User):
        """Wrong password returns 401."""
        response = await client.post("/api/v1/auth/login", json={
            "email": "candidate@test.com",
            "password": "WrongPass@123",
        })
        assert response.status_code == 401

    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Login with nonexistent email returns 401."""
        response = await client.post("/api/v1/auth/login", json={
            "email": "nonexistent@test.com",
            "password": "SomePass@123",
        })
        assert response.status_code == 401

    async def test_get_me_authenticated(self, client: AsyncClient, candidate_user: User):
        """Authenticated user can get their profile."""
        headers = get_auth_headers(candidate_user)
        response = await client.get("/api/v1/auth/me", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == candidate_user.email

    async def test_get_me_unauthenticated(self, client: AsyncClient):
        """Unauthenticated request returns 403."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code in (401, 403)

    async def test_refresh_tokens(self, client: AsyncClient, candidate_user: User):
        """Valid refresh token returns new access token."""
        # First login to get tokens
        login_response = await client.post("/api/v1/auth/login", json={
            "email": "candidate@test.com",
            "password": "TestPass@123",
        })
        tokens = login_response.json()

        # Use refresh token
        response = await client.post("/api/v1/auth/refresh", json={
            "refresh_token": tokens["refresh_token"],
        })
        assert response.status_code == 200
        new_tokens = response.json()
        assert "access_token" in new_tokens


@pytest.mark.integration
class TestJobEndpoints:
    """Tests for job management API endpoints."""

    async def test_create_job_as_recruiter(
        self, client: AsyncClient, recruiter_user: User
    ):
        """Recruiter can create a job posting."""
        headers = get_auth_headers(recruiter_user)
        response = await client.post("/api/v1/jobs/", headers=headers, json={
            "title": "Senior Python Developer",
            "description": "We need a Python expert with FastAPI and PostgreSQL experience.",
            "company": "Test Corp",
            "location": "Remote",
            "employment_type": "full-time",
            "experience_level": "senior",
            "min_experience_years": 5.0,
            "is_remote": True,
            "required_skills": ["Python", "FastAPI"],
        })
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Senior Python Developer"
        assert data["recruiter_id"] == str(recruiter_user.id)

    async def test_create_job_as_candidate_forbidden(
        self, client: AsyncClient, candidate_user: User
    ):
        """Candidate cannot create a job posting."""
        headers = get_auth_headers(candidate_user)
        response = await client.post("/api/v1/jobs/", headers=headers, json={
            "title": "Test Job",
            "description": "Test description",
            "company": "Test Corp",
            "required_skills": [],
        })
        assert response.status_code == 403

    async def test_list_jobs_public(self, client: AsyncClient, sample_job):
        """Anyone can list active jobs."""
        response = await client.get("/api/v1/jobs/")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data

    async def test_get_job_detail(self, client: AsyncClient, sample_job):
        """Anyone can get job details."""
        response = await client.get(f"/api/v1/jobs/{sample_job.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == sample_job.title


@pytest.mark.integration
class TestApplicationEndpoints:
    """Tests for application management."""

    async def test_apply_for_job(
        self, client: AsyncClient, candidate_user: User, sample_job
    ):
        """Candidate can apply for an active job."""
        headers = get_auth_headers(candidate_user)
        response = await client.post("/api/v1/applications/", headers=headers, json={
            "job_id": str(sample_job.id),
            "resume_id": None,
            "cover_letter": "I am very interested in this position.",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["job_id"] == str(sample_job.id)
        assert data["status"] == "applied"

    async def test_duplicate_application_rejected(
        self, client: AsyncClient, candidate_user: User, sample_job
    ):
        """Applying twice to the same job returns 409."""
        headers = get_auth_headers(candidate_user)
        # First application
        await client.post("/api/v1/applications/", headers=headers, json={
            "job_id": str(sample_job.id),
            "resume_id": None,
        })
        # Second application (duplicate)
        response = await client.post("/api/v1/applications/", headers=headers, json={
            "job_id": str(sample_job.id),
            "resume_id": None,
        })
        assert response.status_code == 409

    async def test_get_my_applications(
        self, client: AsyncClient, candidate_user: User
    ):
        """Candidate can view their applications."""
        headers = get_auth_headers(candidate_user)
        response = await client.get("/api/v1/applications/my", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
