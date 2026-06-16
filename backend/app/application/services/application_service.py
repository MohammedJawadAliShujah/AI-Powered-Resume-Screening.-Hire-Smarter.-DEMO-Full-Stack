"""
Application Service — manages job applications, recruiter actions, and dashboard analytics.
"""
import logging
import uuid
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Application, ApplicationStatus, Notification, RecruiterNote
from app.infrastructure.repositories.application_repository import ApplicationRepository
from app.infrastructure.repositories.job_repository import JobRepository
from app.infrastructure.repositories.ranking_repository import RankingRepository
from app.infrastructure.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class ApplicationService:
    """Service for managing job applications."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.app_repo = ApplicationRepository(db)
        self.job_repo = JobRepository(db)
        self.ranking_repo = RankingRepository(db)
        self.user_repo = UserRepository(db)

    async def apply_for_job(
        self,
        candidate_id: uuid.UUID,
        job_id: uuid.UUID,
        resume_id: Optional[uuid.UUID],
        cover_letter: Optional[str] = None,
    ) -> Application:
        """Submit a job application."""
        # Check job exists and is active
        job = await self.job_repo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.status != "active":
            raise HTTPException(
                status_code=400,
                detail="This job is not currently accepting applications"
            )

        # Check for duplicate application
        existing = await self.app_repo.check_existing(candidate_id, job_id)
        if existing:
            raise HTTPException(
                status_code=409,
                detail="You have already applied for this position"
            )

        # Create application
        application = Application(
            job_id=job_id,
            candidate_id=candidate_id,
            resume_id=resume_id,
            cover_letter=cover_letter,
            status=ApplicationStatus.APPLIED,
        )
        self.db.add(application)
        await self.db.flush()  # Get ID before commit

        # Create notification for recruiter
        notification = Notification(
            user_id=job.recruiter_id,
            title="New Application",
            message=f"A new candidate has applied for {job.title}",
            notification_type="new_application",
            action_url=f"/recruiter/jobs/{job_id}/applicants",
            metadata={"application_id": str(application.id), "job_id": str(job_id)},
        )
        self.db.add(notification)
        await self.db.commit()
        await self.db.refresh(application)

        # Trigger matching (in production: Celery task)
        if resume_id:
            try:
                from app.application.services.matching_service import MatchingService
                matcher = MatchingService(self.db)
                await matcher.compute_match_for_application(application.id)
            except Exception as e:
                logger.error(f"Failed to compute match for application {application.id}: {e}")

        logger.info(f"Application {application.id} created: candidate={candidate_id} job={job_id}")
        return application

    async def get_candidate_applications(
        self,
        candidate_id: uuid.UUID,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> dict:
        """Get all applications for a candidate."""
        apps, total = await self.app_repo.get_by_candidate_id(
            candidate_id=candidate_id, status=status, page=page, size=size
        )
        return {
            "items": apps,
            "total": total,
            "page": page,
            "size": size,
            "pages": (total + size - 1) // size,
        }

    async def get_job_applicants(
        self,
        job_id: uuid.UUID,
        recruiter_id: uuid.UUID,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> dict:
        """Get all applicants for a job (recruiter view)."""
        job = await self.job_repo.get_by_id(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job.recruiter_id != recruiter_id:
            raise HTTPException(status_code=403, detail="Access denied")

        apps, total = await self.app_repo.get_by_job_id(
            job_id=job_id, status=status, page=page, size=size
        )
        return {
            "items": apps,
            "total": total,
            "page": page,
            "size": size,
            "pages": (total + size - 1) // size,
        }

    async def update_application_status(
        self,
        application_id: uuid.UUID,
        recruiter_id: uuid.UUID,
        new_status: str,
    ) -> Application:
        """Update application status (recruiter action)."""
        app = await self.app_repo.get_with_ranking(application_id)
        if not app:
            raise HTTPException(status_code=404, detail="Application not found")

        # Verify recruiter owns the job
        job = await self.job_repo.get_by_id(app.job_id)
        if job.recruiter_id != recruiter_id:
            raise HTTPException(status_code=403, detail="Access denied")

        valid_statuses = [s.value for s in ApplicationStatus]
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )

        # Update status
        updated_app = await self.app_repo.update(application_id, {"status": new_status})

        # If shortlisted, update ranking
        if new_status == "shortlisted" and app.ranking:
            await self.ranking_repo.update(app.ranking.id, {"is_shortlisted": True})

        # Notify candidate
        status_messages = {
            "reviewing": "Your application is being reviewed",
            "shortlisted": "Congratulations! You have been shortlisted",
            "interview": "You have been invited for an interview",
            "offered": "You have received a job offer",
            "rejected": "Your application status has been updated",
        }

        notification = Notification(
            user_id=app.candidate_id,
            title=f"Application Update — {job.title}",
            message=status_messages.get(new_status, f"Your application status changed to {new_status}"),
            notification_type="application_update",
            action_url=f"/candidate/applications/{application_id}",
            metadata={"application_id": str(application_id), "status": new_status},
        )
        self.db.add(notification)
        await self.db.commit()

        return updated_app

    async def add_recruiter_note(
        self,
        application_id: uuid.UUID,
        recruiter_id: uuid.UUID,
        content: str,
        is_private: bool = True,
    ) -> RecruiterNote:
        """Add a recruiter note to an application."""
        app = await self.app_repo.get_by_id(application_id)
        if not app:
            raise HTTPException(status_code=404, detail="Application not found")

        job = await self.job_repo.get_by_id(app.job_id)
        if job.recruiter_id != recruiter_id:
            raise HTTPException(status_code=403, detail="Access denied")

        note = RecruiterNote(
            application_id=application_id,
            recruiter_id=recruiter_id,
            content=content,
            is_private=is_private,
        )
        self.db.add(note)
        await self.db.commit()
        await self.db.refresh(note)
        return note

    async def get_recruiter_dashboard(self, recruiter_id: uuid.UUID) -> dict:
        """Get comprehensive recruiter dashboard analytics."""
        return await self.app_repo.get_recruiter_analytics(recruiter_id)

    async def get_candidate_dashboard(self, candidate_id: uuid.UUID) -> dict:
        """Get candidate dashboard stats."""
        stats = await self.app_repo.get_candidate_stats(candidate_id)
        return stats

    async def withdraw_application(
        self,
        application_id: uuid.UUID,
        candidate_id: uuid.UUID,
    ) -> Application:
        """Candidate withdraws an application."""
        app = await self.app_repo.get_by_id(application_id)
        if not app:
            raise HTTPException(status_code=404, detail="Application not found")

        if app.candidate_id != candidate_id:
            raise HTTPException(status_code=403, detail="Access denied")

        if app.status in ("rejected", "withdrawn"):
            raise HTTPException(status_code=400, detail="Cannot withdraw this application")

        return await self.app_repo.update(application_id, {"status": "withdrawn"})
