"""
Resume Service — orchestrates the complete resume processing pipeline:
1. Save uploaded file
2. Extract text
3. Parse with NLP
4. Calculate ATS score
5. Generate embeddings
6. Store all data in DB
"""
import logging
import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.infrastructure.ai.ats_scorer import calculate_ats_score
from app.infrastructure.ai.embedding_engine import (
    generate_embedding,
    prepare_resume_embedding_text,
)
from app.infrastructure.ai.resume_parser import ParsedResume, parse_resume
from app.infrastructure.ai.text_extractor import extract_text
from app.infrastructure.database.models import ParsedResumeData, Resume, ResumeEmbedding
from app.infrastructure.repositories.resume_repository import ResumeRepository

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/msword": "doc",
    "application/octet-stream": None,  # needs extension check
}


class ResumeService:
    """Service for resume upload, parsing, and management."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ResumeRepository(db)

    async def upload_resume(
        self,
        user_id: uuid.UUID,
        file: UploadFile,
        set_as_primary: bool = True,
    ) -> Resume:
        """
        Complete resume upload pipeline:
        1. Validate file
        2. Save to disk
        3. Extract text
        4. Parse NLP
        5. ATS score
        6. Generate embedding
        7. Store in DB
        """
        # Validate file
        file_type = self._validate_file(file)

        # Read file content
        content = await file.read()
        if len(content) > settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE_MB}MB",
            )

        # Save file to disk
        safe_filename = self._get_safe_filename(file.filename, file_type, user_id)
        file_path = os.path.join(settings.upload_path, str(user_id))
        os.makedirs(file_path, exist_ok=True)
        full_path = os.path.join(file_path, safe_filename)

        with open(full_path, "wb") as f:
            f.write(content)

        logger.info(f"Resume file saved: {full_path}")

        # If set_as_primary, unset previous primary
        if set_as_primary:
            await self.repo.unset_primary_for_user(user_id)

        # Create Resume record
        resume = Resume(
            user_id=user_id,
            file_name=file.filename or safe_filename,
            file_path=full_path,
            file_size=len(content),
            file_type=file_type,
            is_primary=set_as_primary,
            is_parsed=False,
        )
        resume = await self.repo.create(resume)

        # Process asynchronously (in same request for simplicity)
        # In production, this would be a Celery task
        await self._process_resume(resume, full_path, file_type)

        return resume

    async def _process_resume(
        self,
        resume: Resume,
        file_path: str,
        file_type: str,
    ) -> None:
        """Run the full parsing pipeline for a resume."""
        try:
            # Step 1: Extract raw text
            logger.info(f"Extracting text from resume {resume.id}")
            raw_text = extract_text(file_path, file_type)

            if not raw_text:
                logger.warning(f"No text extracted from resume {resume.id}")
                await self.repo.update(resume.id, {
                    "parse_error": "Could not extract text from file",
                    "is_parsed": False,
                })
                return

            # Update raw text
            await self.repo.update(resume.id, {"raw_text": raw_text[:50000]})

            # Step 2: NLP parsing
            logger.info(f"Parsing resume {resume.id} with NLP")
            parsed: ParsedResume = parse_resume(raw_text)

            # Step 3: Calculate ATS score
            logger.info(f"Calculating ATS score for resume {resume.id}")
            parsed_dict = self._parsed_resume_to_dict(parsed)
            ats_result = calculate_ats_score(raw_text, parsed_dict)

            # Step 4: Save parsed data
            parsed_data = ParsedResumeData(
                resume_id=resume.id,
                candidate_name=parsed.candidate_name,
                email=parsed.email,
                phone=parsed.phone,
                location=parsed.location,
                linkedin_url=parsed.linkedin_url,
                github_url=parsed.github_url,
                summary=parsed.summary,
                skills=parsed.skills,
                experience=parsed.experience,
                education=parsed.education,
                certifications=parsed.certifications,
                projects=parsed.projects,
                languages=parsed.languages,
                awards=parsed.awards,
                total_experience_years=parsed.total_experience_years,
                highest_education_level=parsed.highest_education_level,
                ats_score=ats_result.ats_score,
                ats_suggestions=ats_result.suggestions,
                completeness_score=ats_result.completeness_score,
                keyword_density=ats_result.keyword_density,
                readability_score=ats_result.readability_score,
            )
            self.db.add(parsed_data)

            # Step 5: Generate embedding
            logger.info(f"Generating embedding for resume {resume.id}")
            embedding_text = prepare_resume_embedding_text(parsed_dict)
            embedding_vector = generate_embedding(embedding_text)

            embedding_record = ResumeEmbedding(
                resume_id=resume.id,
                model_name=settings.EMBEDDING_MODEL,
                embedding=embedding_vector,
                embedding_dim=len(embedding_vector),
            )
            self.db.add(embedding_record)

            # Update resume as parsed with ATS score
            await self.repo.update(resume.id, {
                "is_parsed": True,
                "ats_score": ats_result.ats_score,
                "parse_error": None,
            })

            await self.db.commit()
            logger.info(f"Resume {resume.id} processed successfully. ATS: {ats_result.ats_score}")

        except Exception as e:
            logger.error(f"Error processing resume {resume.id}: {e}", exc_info=True)
            await self.db.rollback()
            await self.repo.update(resume.id, {
                "parse_error": str(e)[:500],
                "is_parsed": False,
            })
            await self.db.commit()

    async def get_user_resumes(self, user_id: uuid.UUID) -> list[Resume]:
        """Get all resumes for a user."""
        return await self.repo.get_by_user_id(user_id)

    async def get_resume_detail(
        self, resume_id: uuid.UUID, user_id: uuid.UUID, is_recruiter: bool = False
    ) -> Resume:
        """Get a single resume with parsed data."""
        resume = await self.repo.get_with_parsed_data(resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        # Only the owner or a recruiter can view
        if not is_recruiter and resume.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        return resume

    async def delete_resume(self, resume_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """Delete a resume and its file."""
        resume = await self.repo.get_by_id(resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        if resume.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        # Delete file from disk
        try:
            if os.path.exists(resume.file_path):
                os.remove(resume.file_path)
        except Exception as e:
            logger.warning(f"Could not delete file {resume.file_path}: {e}")

        await self.repo.delete(resume_id)

    async def set_primary_resume(
        self, resume_id: uuid.UUID, user_id: uuid.UUID
    ) -> Resume:
        """Set a resume as the primary resume for a user."""
        resume = await self.repo.get_by_id(resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found")

        if resume.user_id != user_id:
            raise HTTPException(status_code=403, detail="Access denied")

        await self.repo.unset_primary_for_user(user_id)
        return await self.repo.update(resume_id, {"is_primary": True})

    def _validate_file(self, file: UploadFile) -> str:
        """Validate file type and return the normalized extension."""
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")

        ext = Path(file.filename).suffix.lower().lstrip(".")
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}",
            )

        # Validate content type
        content_type = file.content_type or ""
        if content_type and content_type not in ALLOWED_MIME_TYPES:
            # Allow if extension matches
            if ext not in ("pdf", "docx", "doc"):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid content type: {content_type}",
                )

        return ext if ext in ("pdf", "docx", "doc") else "pdf"

    @staticmethod
    def _get_safe_filename(
        original_name: Optional[str],
        file_type: str,
        user_id: uuid.UUID,
    ) -> str:
        """Generate a safe, unique filename."""
        unique_id = uuid.uuid4().hex[:8]
        return f"resume_{user_id.hex[:8]}_{unique_id}.{file_type}"

    @staticmethod
    def _parsed_resume_to_dict(parsed: ParsedResume) -> dict:
        """Convert ParsedResume dataclass to dict."""
        return {
            "candidate_name": parsed.candidate_name,
            "email": parsed.email,
            "phone": parsed.phone,
            "location": parsed.location,
            "linkedin_url": parsed.linkedin_url,
            "github_url": parsed.github_url,
            "summary": parsed.summary,
            "skills": parsed.skills,
            "experience": parsed.experience,
            "education": parsed.education,
            "certifications": parsed.certifications,
            "projects": parsed.projects,
            "languages": parsed.languages,
            "awards": parsed.awards,
            "total_experience_years": parsed.total_experience_years,
            "highest_education_level": parsed.highest_education_level,
        }
