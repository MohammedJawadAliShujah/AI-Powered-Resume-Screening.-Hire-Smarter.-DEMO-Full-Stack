"""
Embedding Engine using Sentence Transformers.
Generates dense vector embeddings for resumes and job descriptions.
Uses all-MiniLM-L6-v2 (384-dim) by default.
Thread-safe singleton pattern for model loading.
"""
import logging
import threading
from functools import lru_cache
from typing import Optional

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine_similarity

from app.core.config import settings

logger = logging.getLogger(__name__)

_model_lock = threading.Lock()
_model_instance = None


def get_embedding_model():
    """
    Load and cache the sentence transformer model (thread-safe singleton).
    """
    global _model_instance
    if _model_instance is None:
        with _model_lock:
            if _model_instance is None:
                logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
                from sentence_transformers import SentenceTransformer
                _model_instance = SentenceTransformer(settings.EMBEDDING_MODEL)
                logger.info(f"Embedding model loaded. Dimension: {_model_instance.get_sentence_embedding_dimension()}")
    return _model_instance


def generate_embedding(text: str) -> list[float]:
    """
    Generate a normalized vector embedding for the given text.
    
    Args:
        text: Input text to embed
    
    Returns:
        List of float values representing the embedding vector
    """
    if not text or not text.strip():
        # Return zero vector for empty input
        model = get_embedding_model()
        dim = model.get_sentence_embedding_dimension()
        return [0.0] * dim

    model = get_embedding_model()

    # Truncate to model's max sequence length (typically 512 tokens)
    # Using character limit as a proxy: ~2000 chars ≈ 512 tokens
    text_truncated = text[:4000]

    embedding = model.encode(text_truncated, normalize_embeddings=True)
    return embedding.tolist()


def generate_embeddings_batch(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    """
    Generate embeddings for multiple texts in batch (more efficient).
    
    Args:
        texts: List of texts to embed
        batch_size: Number of texts per batch
    
    Returns:
        List of embedding vectors
    """
    if not texts:
        return []

    model = get_embedding_model()
    # Truncate each text
    truncated = [t[:4000] if t else "" for t in texts]

    embeddings = model.encode(
        truncated,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [emb.tolist() for emb in embeddings]


def cosine_similarity(vec1: list[float], vec2: list[float]) -> float:
    """
    Calculate cosine similarity between two embedding vectors.
    Both vectors should be normalized (which generate_embedding ensures).
    
    Args:
        vec1: First embedding vector
        vec2: Second embedding vector
    
    Returns:
        Cosine similarity score between 0.0 and 1.0
    """
    if not vec1 or not vec2:
        return 0.0

    arr1 = np.array(vec1).reshape(1, -1)
    arr2 = np.array(vec2).reshape(1, -1)

    similarity = sk_cosine_similarity(arr1, arr2)[0][0]
    # Clamp to [0, 1] (should already be in this range for normalized vectors)
    return float(max(0.0, min(1.0, similarity)))


def prepare_resume_embedding_text(parsed_data: dict) -> str:
    """
    Prepare text for resume embedding generation.
    Combines key resume sections into a rich, weighted text representation.
    
    Args:
        parsed_data: Dictionary with parsed resume fields
    
    Returns:
        Text string optimized for semantic embedding
    """
    parts = []

    # Summary/objective (high weight - repeat for emphasis)
    if parsed_data.get("summary"):
        parts.append(parsed_data["summary"])
        parts.append(parsed_data["summary"])  # repeat for weight

    # Skills (high weight)
    skills = parsed_data.get("skills", {})
    technical_skills = skills.get("technical", [])
    if technical_skills:
        skills_text = "Technical Skills: " + ", ".join(technical_skills)
        parts.append(skills_text)
        parts.append(skills_text)  # repeat for weight

    # Experience titles and descriptions
    for exp in parsed_data.get("experience", []):
        if exp.get("title"):
            parts.append(f"Job Title: {exp['title']}")
        if exp.get("company"):
            parts.append(f"Company: {exp['company']}")
        if exp.get("description"):
            parts.append(exp["description"])

    # Education
    for edu in parsed_data.get("education", []):
        if edu.get("degree") and edu.get("institution"):
            parts.append(f"{edu['degree']} from {edu['institution']}")

    # Certifications
    for cert in parsed_data.get("certifications", []):
        if cert.get("name"):
            parts.append(f"Certification: {cert['name']}")

    # Projects
    for proj in parsed_data.get("projects", []):
        if proj.get("name"):
            parts.append(f"Project: {proj['name']}")
        if proj.get("description"):
            parts.append(proj["description"][:200])

    return "\n".join(parts)


def prepare_job_embedding_text(job: dict) -> str:
    """
    Prepare text for job description embedding generation.
    
    Args:
        job: Dictionary with job fields
    
    Returns:
        Text string optimized for semantic embedding
    """
    parts = []

    if job.get("title"):
        # Repeat title for higher weight
        parts.append(f"Job Title: {job['title']}")
        parts.append(f"Position: {job['title']}")

    if job.get("description"):
        parts.append(job["description"])

    if job.get("required_skills"):
        skills = job["required_skills"]
        if isinstance(skills, list):
            parts.append("Required Skills: " + ", ".join(skills))
            parts.append("Required Skills: " + ", ".join(skills))  # repeat

    if job.get("preferred_skills"):
        skills = job["preferred_skills"]
        if isinstance(skills, list):
            parts.append("Preferred Skills: " + ", ".join(skills))

    if job.get("experience_level"):
        parts.append(f"Experience Level: {job['experience_level']}")

    if job.get("required_education"):
        parts.append(f"Required Education: {job['required_education']}")

    return "\n".join(parts)


def get_embedding_dimension() -> int:
    """Return the dimension of the embedding model."""
    model = get_embedding_model()
    return model.get_sentence_embedding_dimension()
