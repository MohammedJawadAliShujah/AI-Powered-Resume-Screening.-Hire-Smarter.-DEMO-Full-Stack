"""
Matching Service — orchestrates resume-to-job matching pipeline.
Computes multi-dimensional match scores and generates AI summaries.
"""
import logging
import uuid
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.ai.matching_engine import (
    MatchScoreResult,
    calculate_match_score,
    generate_match_summary,
)
from app.infrastructure.ai.llm_provider import generate_candidate_summary
from app.infrastructure.ai.embedding_engine import (
    generate_embedding,
    prepare_job_embedding_text,
)
from app.infrastructure.database.models import Application, JobEmbedding, Ranking
from app.infrastructure.repositories.application_repository import ApplicationRepository
from app.infrastructure.repositories.job_repository import JobRepository
from app.infrastructure.repositories.ranking_repository import RankingRepository
from app.infrastructure.repositories.resume_repository import ResumeRepository

logger = logging.getLogger(__name__)


class MatchingService:
    """Service for computing resume-job match scores."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.app_repo = ApplicationRepository(db)
        self.job_repo = JobRepository(db)
        self.resume_repo = ResumeRepository(db)
        self.ranking_repo = RankingRepository(db)

    async def compute_match_for_application(
        self, application_id: uuid.UUID
    ) -> Ranking:
        """
        Compute and store match score for a specific application.
        Called when a candidate applies, or when triggered manually.
        """
        # Load application with related data
        application = await self.app_repo.get_with_ranking(application_id)
        if not application:
            raise HTTPException(status_code=404, detail="Application not found")

        # Load resume with parsed data and embedding
        resume = await self.resume_repo.get_with_parsed_data(application.resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        resume_with_embedding = await self.resume_repo.get_with_embedding(application.resume_id)

        # Load job with embedding
        job = await self.job_repo.get_with_embedding(application.job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Get embedding vectors
        resume_embedding = []
        if resume_with_embedding and resume_with_embedding.embedding:
            resume_embedding = resume_with_embedding.embedding.embedding

        job_embedding = []
        if job.embedding:
            job_embedding = job.embedding.embedding

        # Build parsed data dict
        parsed_data = {}
        if resume.parsed_data:
            pd = resume.parsed_data
            parsed_data = {
                "candidate_name": pd.candidate_name,
                "skills": pd.skills or {},
                "experience": pd.experience or [],
                "education": pd.education or [],
                "total_experience_years": pd.total_experience_years or 0,
                "highest_education_level": pd.highest_education_level,
                "summary": pd.summary,
            }

        # Build job dict
        job_dict = {
            "title": job.title,
            "description": job.description,
            "required_skills": job.required_skills or [],
            "preferred_skills": job.preferred_skills or [],
            "min_experience_years": job.min_experience_years,
            "max_experience_years": job.max_experience_years,
            "experience_level": job.experience_level,
            "required_education": job.required_education,
        }

        # Calculate match scores
        result: MatchScoreResult = calculate_match_score(
            resume_parsed=parsed_data,
            resume_embedding=resume_embedding,
            job=job_dict,
            job_embedding=job_embedding,
        )

        # Generate AI summary
        ai_summary = generate_match_summary(
            candidate_name=parsed_data.get("candidate_name", "Candidate"),
            job_title=job.title,
            result=result,
            total_experience=parsed_data.get("total_experience_years", 0),
            top_skills=(parsed_data.get("skills") or {}).get("technical", [])[:5],
        )

        # Try LLM summary (if provider configured)
        try:
            llm_summary = await generate_candidate_summary(
                candidate_name=parsed_data.get("candidate_name", "Candidate"),
                job_title=job.title,
                resume_parsed=parsed_data,
                match_scores={
                    "overall_score": result.overall_score,
                    "semantic_score": result.semantic_score,
                    "skill_score": result.skill_score,
                },
            )
            if llm_summary and len(llm_summary) > 20:
                ai_summary = llm_summary
        except Exception as e:
            logger.warning(f"LLM summary failed, using template: {e}")

        # Create or update ranking
        existing_ranking = await self.ranking_repo.get_by_application_id(application_id)

        if existing_ranking:
            ranking = await self.ranking_repo.update(existing_ranking.id, {
                "overall_score": result.overall_score,
                "semantic_score": result.semantic_score,
                "skill_score": result.skill_score,
                "experience_score": result.experience_score,
                "education_score": result.education_score,
                "skill_matches": result.skill_matches,
                "missing_skills": result.missing_skills,
                "ai_summary": ai_summary,
            })
        else:
            ranking = Ranking(
                application_id=application_id,
                overall_score=result.overall_score,
                semantic_score=result.semantic_score,
                skill_score=result.skill_score,
                experience_score=result.experience_score,
                education_score=result.education_score,
                skill_matches=result.skill_matches,
                missing_skills=result.missing_skills,
                ai_summary=ai_summary,
            )
            self.db.add(ranking)
            await self.db.commit()
            await self.db.refresh(ranking)

        # Update rank positions for all applicants on this job
        await self.ranking_repo.update_rank_positions(application.job_id)

        logger.info(
            f"Match computed: application={application_id} "
            f"overall={result.overall_score:.1f} "
            f"semantic={result.semantic_score:.1f}"
        )

        return ranking

    async def compute_matches_for_job(self, job_id: uuid.UUID) -> list[Ranking]:
        """Recompute match scores for ALL applications on a job."""
        applications = await self.app_repo.get_by_job_id(job_id)
        rankings = []

        for app in applications:
            if app.resume_id:
                try:
                    ranking = await self.compute_match_for_application(app.id)
                    rankings.append(ranking)
                except Exception as e:
                    logger.error(f"Failed to compute match for application {app.id}: {e}")

        return rankings

    async def get_job_rankings(
        self,
        job_id: uuid.UUID,
        page: int = 1,
        size: int = 20,
        min_score: Optional[float] = None,
    ) -> dict:
        """Get ranked candidates for a job with pagination."""
        rankings = await self.ranking_repo.get_job_rankings(
            job_id=job_id,
            page=page,
            size=size,
            min_score=min_score,
        )
        total = await self.ranking_repo.count_job_rankings(job_id)

        return {
            "items": rankings,
            "total": total,
            "page": page,
            "size": size,
            "pages": (total + size - 1) // size,
        }
