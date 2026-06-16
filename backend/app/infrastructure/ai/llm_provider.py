"""
LLM Provider Abstraction Layer.
Strategy pattern implementation for swappable AI providers.
Supports: OpenAI, Anthropic, Google Gemini, Local (Ollama), None (template-based)
"""
import logging
from abc import ABC, abstractmethod
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    """Abstract base class for all LLM providers."""

    @abstractmethod
    async def generate(self, prompt: str, max_tokens: int = 500) -> str:
        """Generate text completion from the given prompt."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the name of this provider."""
        ...


# ─────────────────────────────────────────────────────────────
# Provider Implementations
# ─────────────────────────────────────────────────────────────

class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider."""

    def __init__(self):
        try:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            self._model = settings.OPENAI_MODEL
        except ImportError:
            raise RuntimeError("openai package not installed. Run: pip install openai")

    @property
    def provider_name(self) -> str:
        return "openai"

    async def generate(self, prompt: str, max_tokens: int = 500) -> str:
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": "You are an expert AI recruiting assistant."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=max_tokens,
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider."""

    def __init__(self):
        try:
            import anthropic
            self._client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
            self._model = settings.ANTHROPIC_MODEL
        except ImportError:
            raise RuntimeError("anthropic package not installed. Run: pip install anthropic")

    @property
    def provider_name(self) -> str:
        return "anthropic"

    async def generate(self, prompt: str, max_tokens: int = 500) -> str:
        message = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text.strip()


class GeminiProvider(LLMProvider):
    """Google Gemini provider."""

    def __init__(self):
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._model = genai.GenerativeModel(settings.GEMINI_MODEL)
        except ImportError:
            raise RuntimeError("google-generativeai package not installed.")

    @property
    def provider_name(self) -> str:
        return "gemini"

    async def generate(self, prompt: str, max_tokens: int = 500) -> str:
        response = await self._model.generate_content_async(prompt)
        return response.text.strip()


class LocalLLMProvider(LLMProvider):
    """Local LLM provider via Ollama HTTP API."""

    def __init__(self):
        import httpx
        self._client = httpx.AsyncClient(timeout=60.0)
        self._url = settings.LOCAL_LLM_URL
        self._model = settings.LOCAL_LLM_MODEL

    @property
    def provider_name(self) -> str:
        return "local"

    async def generate(self, prompt: str, max_tokens: int = 500) -> str:
        response = await self._client.post(
            self._url,
            json={
                "model": self._model,
                "prompt": prompt,
                "stream": False,
                "options": {"num_predict": max_tokens},
            },
        )
        response.raise_for_status()
        return response.json().get("response", "").strip()


class TemplateLLMProvider(LLMProvider):
    """
    Template-based 'LLM' that generates summaries without an external API.
    Used when no LLM provider is configured.
    """

    @property
    def provider_name(self) -> str:
        return "template"

    async def generate(self, prompt: str, max_tokens: int = 500) -> str:
        # The prompt contains all context; extract key facts to build a template
        # This is used when no external LLM is available
        return "AI summary generation requires an LLM provider configuration. Please set LLM_PROVIDER in your .env file."


# ─────────────────────────────────────────────────────────────
# Factory
# ─────────────────────────────────────────────────────────────

_provider_instance: Optional[LLMProvider] = None


def get_llm_provider() -> LLMProvider:
    """
    Factory function that returns the configured LLM provider (singleton).
    Provider is determined by settings.LLM_PROVIDER.
    """
    global _provider_instance

    if _provider_instance is not None:
        return _provider_instance

    provider_name = settings.LLM_PROVIDER.lower()
    logger.info(f"Initializing LLM provider: {provider_name}")

    try:
        if provider_name == "openai":
            _provider_instance = OpenAIProvider()
        elif provider_name == "anthropic":
            _provider_instance = AnthropicProvider()
        elif provider_name == "gemini":
            _provider_instance = GeminiProvider()
        elif provider_name == "local":
            _provider_instance = LocalLLMProvider()
        else:
            logger.info("No LLM provider configured. Using template-based summaries.")
            _provider_instance = TemplateLLMProvider()
    except Exception as e:
        logger.warning(f"Failed to initialize {provider_name} provider: {e}. Falling back to template.")
        _provider_instance = TemplateLLMProvider()

    return _provider_instance


# ─────────────────────────────────────────────────────────────
# High-level Summary Generation
# ─────────────────────────────────────────────────────────────

async def generate_candidate_summary(
    candidate_name: str,
    job_title: str,
    resume_parsed: dict,
    match_scores: dict,
) -> str:
    """
    Generate an AI-powered recruiter-friendly candidate summary.
    
    Args:
        candidate_name: Candidate's full name
        job_title: The job position title
        resume_parsed: Parsed resume data
        match_scores: Match score result dict
    
    Returns:
        Generated summary string
    """
    provider = get_llm_provider()

    # Build a rich context prompt
    skills = resume_parsed.get("skills", {})
    tech_skills = skills.get("technical", []) if isinstance(skills, dict) else []
    experience = resume_parsed.get("experience", [])
    education = resume_parsed.get("education", [])
    total_years = resume_parsed.get("total_experience_years", 0) or 0

    exp_titles = [e.get("title", "") for e in experience[:3] if e.get("title")]
    edu_str = ""
    if education:
        edu = education[0]
        edu_str = f"{edu.get('degree', '')} from {edu.get('institution', '')}"

    prompt = f"""You are an expert recruiter writing a concise candidate assessment.

Candidate: {candidate_name}
Position: {job_title}
Total Experience: {total_years:.0f} years
Key Skills: {', '.join(tech_skills[:8])}
Recent Roles: {', '.join(exp_titles)}
Education: {edu_str}
Overall Match Score: {match_scores.get('overall_score', 0):.0f}/100
Semantic Alignment: {match_scores.get('semantic_score', 0):.0f}/100
Skill Match: {match_scores.get('skill_score', 0):.0f}/100

Write a 2-3 sentence recruiter summary that highlights the candidate's key strengths and fit for the {job_title} role. Be specific, professional, and data-driven. Do not use bullet points."""

    try:
        summary = await provider.generate(prompt, max_tokens=200)
        return summary
    except Exception as e:
        logger.error(f"LLM summary generation failed: {e}")
        # Return a template-based fallback
        exp_str = f"{total_years:.0f} years" if total_years >= 1 else "entry-level"
        skills_str = ", ".join(tech_skills[:4]) if tech_skills else "relevant technologies"
        score = match_scores.get("overall_score", 0)
        return (
            f"{candidate_name} brings {exp_str} of professional experience with expertise in {skills_str}. "
            f"Their profile shows a {score:.0f}/100 match for the {job_title} position based on semantic alignment, "
            f"skill coverage, and experience relevance."
        )


async def generate_ats_improvement_tips(
    resume_parsed: dict,
    ats_score: float,
    missing_sections: list[str],
) -> str:
    """Generate AI-powered ATS improvement tips."""
    provider = get_llm_provider()

    if isinstance(provider, TemplateLLMProvider):
        return ""  # No LLM configured, return empty

    skills = resume_parsed.get("skills", {})
    tech_skills = skills.get("technical", []) if isinstance(skills, dict) else []

    prompt = f"""A candidate's resume has an ATS score of {ats_score:.0f}/100.
Missing sections: {', '.join(missing_sections) if missing_sections else 'None'}
Current skills: {', '.join(tech_skills[:6])}

Provide 3 specific, actionable tips to improve the resume's ATS score. Be concise and practical."""

    try:
        return await provider.generate(prompt, max_tokens=300)
    except Exception as e:
        logger.error(f"ATS tips generation failed: {e}")
        return ""
