#!/usr/bin/env python3
"""
Database seed script.
Creates demo users, jobs, and sample data for development/testing.

Usage: python scripts/seed.py
"""
import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/resume_screener"
)

# Sample jobs
SAMPLE_JOBS = [
    {
        "title": "Senior Backend Engineer",
        "description": """We are looking for a Senior Backend Engineer to join our growing team. 
You will design and build scalable microservices using Python and FastAPI.

Requirements:
- 5+ years of backend development experience
- Strong Python proficiency (FastAPI, Django, or Flask)
- PostgreSQL and Redis experience
- Docker and Kubernetes knowledge
- Experience with CI/CD pipelines
- Strong problem-solving skills

Nice to have:
- Machine learning experience
- AWS or GCP certification
- Open source contributions""",
        "company": "TechCorp Inc.",
        "location": "San Francisco, CA (Hybrid)",
        "employment_type": "full-time",
        "experience_level": "senior",
        "min_experience_years": 5.0,
        "max_experience_years": 12.0,
        "salary_min": 150000,
        "salary_max": 220000,
        "is_remote": True,
        "status": "active",
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis"],
        "preferred_skills": ["Kubernetes", "AWS", "Machine Learning"],
        "required_education": "Bachelor's",
    },
    {
        "title": "Frontend Developer - React",
        "description": """Join our product team as a Frontend Developer.
        
Responsibilities:
- Build responsive web applications with React and TypeScript
- Collaborate with UX designers to implement beautiful interfaces
- Optimize application performance
- Write unit and integration tests

Requirements:
- 3+ years of frontend development
- Strong React and TypeScript skills
- CSS/TailwindCSS expertise
- REST API integration experience
- Git proficiency""",
        "company": "DesignFirst Agency",
        "location": "New York, NY",
        "employment_type": "full-time",
        "experience_level": "mid",
        "min_experience_years": 3.0,
        "max_experience_years": 7.0,
        "salary_min": 100000,
        "salary_max": 150000,
        "is_remote": False,
        "status": "active",
        "required_skills": ["React", "TypeScript", "JavaScript", "CSS"],
        "preferred_skills": ["Next.js", "GraphQL", "TailwindCSS"],
        "required_education": "Bachelor's",
    },
    {
        "title": "Machine Learning Engineer",
        "description": """We are seeking a Machine Learning Engineer to develop and deploy AI models at scale.

Key Responsibilities:
- Design and implement ML pipelines
- Fine-tune and deploy large language models
- Work with cross-functional teams
- Optimize model performance and latency

Requirements:
- PhD or Master's in CS, ML, or related field
- 4+ years of ML engineering experience
- Python (PyTorch, TensorFlow, scikit-learn)
- Experience with MLOps tools (MLflow, Kubeflow)
- Strong statistics and mathematics background""",
        "company": "AI Innovations Lab",
        "location": "Remote",
        "employment_type": "full-time",
        "experience_level": "senior",
        "min_experience_years": 4.0,
        "salary_min": 160000,
        "salary_max": 250000,
        "is_remote": True,
        "status": "active",
        "required_skills": ["Python", "PyTorch", "TensorFlow", "scikit-learn", "MLflow"],
        "preferred_skills": ["Kubernetes", "Spark", "Transformers"],
        "required_education": "Master's",
    },
    {
        "title": "DevOps Engineer",
        "description": """Looking for a DevOps Engineer to manage our cloud infrastructure.

Responsibilities:
- Maintain and improve CI/CD pipelines
- Manage Kubernetes clusters on AWS
- Implement infrastructure as code with Terraform
- Monitor system reliability and performance
- Security hardening

Requirements:
- 3+ years of DevOps experience
- AWS expertise (EKS, RDS, S3, CloudWatch)
- Kubernetes and Docker proficiency
- Terraform or Pulumi experience
- Linux administration""",
        "company": "CloudScale Systems",
        "location": "Austin, TX (Remote-friendly)",
        "employment_type": "full-time",
        "experience_level": "mid",
        "min_experience_years": 3.0,
        "salary_min": 120000,
        "salary_max": 170000,
        "is_remote": True,
        "status": "active",
        "required_skills": ["AWS", "Kubernetes", "Docker", "Terraform", "Linux"],
        "preferred_skills": ["Python", "Ansible", "Prometheus", "Grafana"],
        "required_education": "Bachelor's",
    },
]


async def seed_database():
    """Seed the database with demo data."""
    engine = create_async_engine(DATABASE_URL, echo=False)
    AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with AsyncSessionLocal() as session:
        # Import models
        from app.infrastructure.database.models import User, Job, UserRole, JobStatus
        from app.core.security import get_password_hash

        logger.info("Starting database seed...")

        # Create admin user
        admin = User(
            email="admin@resumescreener.ai",
            hashed_password=get_password_hash("Admin@12345"),
            full_name="System Admin",
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
        )
        session.add(admin)

        # Create recruiter users
        recruiters = []
        for i, recruiter_data in enumerate([
            {"name": "Sarah Johnson", "email": "sarah.recruiter@techcorp.com"},
            {"name": "Michael Chen", "email": "michael.recruiter@designfirst.com"},
        ]):
            recruiter = User(
                email=recruiter_data["email"],
                hashed_password=get_password_hash("Recruiter@12345"),
                full_name=recruiter_data["name"],
                role=UserRole.RECRUITER,
                is_active=True,
                is_verified=True,
                location="San Francisco, CA",
                linkedin_url=f"https://linkedin.com/in/{recruiter_data['name'].lower().replace(' ', '-')}",
            )
            session.add(recruiter)
            recruiters.append(recruiter)

        # Create candidate users
        candidates = []
        candidate_data_list = [
            {"name": "Alex Thompson", "email": "alex.candidate@email.com"},
            {"name": "Priya Sharma", "email": "priya.candidate@email.com"},
            {"name": "James Wilson", "email": "james.candidate@email.com"},
            {"name": "Emma Davis", "email": "emma.candidate@email.com"},
            {"name": "Carlos Rodriguez", "email": "carlos.candidate@email.com"},
        ]
        for c_data in candidate_data_list:
            candidate = User(
                email=c_data["email"],
                hashed_password=get_password_hash("Candidate@12345"),
                full_name=c_data["name"],
                role=UserRole.CANDIDATE,
                is_active=True,
                is_verified=True,
            )
            session.add(candidate)
            candidates.append(candidate)

        await session.flush()  # Get IDs

        # Create jobs
        for i, job_data in enumerate(SAMPLE_JOBS):
            recruiter = recruiters[i % len(recruiters)]
            job = Job(
                recruiter_id=recruiter.id,
                **{k: v for k, v in job_data.items() if k != "status"},
                status=JobStatus.ACTIVE,
            )
            session.add(job)

        await session.commit()

        logger.info("✅ Seed completed successfully!")
        logger.info("\n🔑 Demo Credentials:")
        logger.info("  Admin:     admin@resumescreener.ai / Admin@12345")
        logger.info("  Recruiter: sarah.recruiter@techcorp.com / Recruiter@12345")
        logger.info("  Candidate: alex.candidate@email.com / Candidate@12345")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_database())
