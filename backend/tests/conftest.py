"""
Test fixtures and configuration.
Provides async test database, test client, and factory helpers.
"""
import asyncio
from typing import AsyncGenerator
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import get_password_hash
from app.infrastructure.database.models import Base, User, Job, UserRole, JobStatus
from app.infrastructure.database.session import get_db
from app.main import app

# Test database URL (use SQLite for unit tests, postgres for integration)
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_db() -> AsyncGenerator[AsyncSession, None]:
    """Create a test database with fresh tables per test function."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    AsyncTestSession = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with AsyncTestSession() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create an async test client with overridden DB dependency."""
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ─── User Factories ────────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def candidate_user(test_db: AsyncSession) -> User:
    """Create a test candidate user."""
    user = User(
        email="candidate@test.com",
        hashed_password=get_password_hash("TestPass@123"),
        full_name="Test Candidate",
        role=UserRole.CANDIDATE,
        is_active=True,
        is_verified=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def recruiter_user(test_db: AsyncSession) -> User:
    """Create a test recruiter user."""
    user = User(
        email="recruiter@test.com",
        hashed_password=get_password_hash("TestPass@123"),
        full_name="Test Recruiter",
        role=UserRole.RECRUITER,
        is_active=True,
        is_verified=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_user(test_db: AsyncSession) -> User:
    """Create a test admin user."""
    user = User(
        email="admin@test.com",
        hashed_password=get_password_hash("TestPass@123"),
        full_name="Test Admin",
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest_asyncio.fixture
async def sample_job(test_db: AsyncSession, recruiter_user: User) -> Job:
    """Create a test job posting."""
    job = Job(
        recruiter_id=recruiter_user.id,
        title="Test Software Engineer",
        description="We need a skilled engineer with Python and FastAPI experience.",
        company="Test Corp",
        location="Remote",
        employment_type="full-time",
        experience_level="mid",
        min_experience_years=3.0,
        salary_min=100000,
        salary_max=150000,
        is_remote=True,
        status=JobStatus.ACTIVE,
        required_skills=["Python", "FastAPI", "PostgreSQL"],
        preferred_skills=["Docker", "AWS"],
        required_education="Bachelor's",
    )
    test_db.add(job)
    await test_db.commit()
    await test_db.refresh(job)
    return job


# ─── Token Helpers ─────────────────────────────────────────────────────────────

def get_auth_headers(user: User) -> dict:
    """Get authorization headers for a user."""
    from app.core.security import create_access_token
    token = create_access_token(subject=user.id, role=str(user.role.value if hasattr(user.role, 'value') else user.role))
    return {"Authorization": f"Bearer {token}"}
