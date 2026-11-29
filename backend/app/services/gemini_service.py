"""Core Google Gemini API wrapper using official google-genai SDK with structured JSON,
Pydantic validation, model fallback on 404/503, retries with exponential backoff,
timeout handling, and URL allowlisting.
"""

import asyncio
import json
import logging
from typing import List, Optional, Type, TypeVar
from urllib.parse import urlparse

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.config import get_settings

logger = logging.getLogger("skilllens.gemini")

T = TypeVar("T", bound=BaseModel)

FALLBACK_FLASH_MODELS: List[str] = [
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-flash-latest",
]

ALLOWED_RESOURCE_DOMAINS = {
    "docs.python.org",
    "pandas.pydata.org",
    "www.postgresql.org",
    "postgresql.org",
    "learn.microsoft.com",
    "www.freecodecamp.org",
    "freecodecamp.org",
    "www.kaggle.com",
    "kaggle.com",
    "nptel.ac.in",
    "react.dev",
    "fastapi.tiangolo.com",
    "docs.docker.com",
    "pytorch.org",
    "developer.mozilla.org",
    "spring.io",
    "dev.oracle.com",
    "owasp.org",
    "skills.google",
    "www.cloudskillsboost.google",
    "cloudskillsboost.google",
    "github.com",
    "www.youtube.com",
    "youtube.com",
}


def sanitize_resource_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https"):
            return None
        host = (parsed.netloc or "").lower()
        if any(host == d or host.endswith("." + d) for d in ALLOWED_RESOURCE_DOMAINS):
            return url.strip()
    except Exception:
        return None
    return None


class GeminiQuotaOrServiceError(RuntimeError):
    """Raised when Gemini API fails after retries or hits quota/rate limits."""


class GeminiService:
    def __init__(self) -> None:
        self._client: Optional[genai.Client] = None

    def is_configured(self) -> bool:
        settings = get_settings()
        key = (settings.GEMINI_API_KEY or "").strip()
        return bool(key and not key.startswith("your-"))

    def _get_client(self) -> genai.Client:
        settings = get_settings()
        if not self.is_configured():
            raise RuntimeError("GEMINI_API_KEY is not configured.")
        if self._client is None:
            self._client = genai.Client(api_key=settings.GEMINI_API_KEY.strip())
        return self._client

    def _candidate_models(self) -> List[str]:
        settings = get_settings()
        ordered = [settings.GEMINI_MODEL, *FALLBACK_FLASH_MODELS]
        return list(dict.fromkeys(m for m in ordered if m))

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        timeout_sec: float = 35.0,
        max_retries: int = 1,
    ) -> T:
        """Execute a Gemini structured JSON call with model fallback, timeout, and retries."""
        client = self._get_client()
        models = self._candidate_models()

        last_exc: Optional[Exception] = None
        for model_name in models:
            for attempt in range(max_retries + 1):
                def _sync_call(m: str = model_name) -> str:
                    response = client.models.generate_content(
                        model=m,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=schema,
                            temperature=0.25,
                        ),
                    )
                    return response.text or ""

                try:
                    raw_text = await asyncio.wait_for(
                        asyncio.to_thread(_sync_call), timeout=timeout_sec
                    )
                    cleaned = raw_text.strip()
                    if cleaned.startswith("```"):
                        cleaned = cleaned.strip("`")
                        if cleaned.startswith("json"):
                            cleaned = cleaned[4:].strip()
                    data = json.loads(cleaned)
                    return schema.model_validate(data)
                except Exception as exc:
                    last_exc = exc
                    err_str = str(exc).lower()
                    should_switch_model = any(
                        code in err_str
                        for code in (
                            "404",
                            "not_found",
                            "503",
                            "unavailable",
                            "no longer available",
                            "429",
                            "resource_exhausted",
                            "quota",
                        )
                    ) or isinstance(exc, asyncio.TimeoutError)
                    logger.warning(
                        "Gemini [%s] attempt %d/%d failed (%s): %s",
                        model_name,
                        attempt + 1,
                        max_retries + 1,
                        type(exc).__name__,
                        str(exc)[:180],
                    )
                    if type(exc).__name__ == "ConnectError" or "getaddrinfo failed" in err_str:
                        raise GeminiQuotaOrServiceError(
                            f"Gemini API network unreachable ({type(exc).__name__})."
                        ) from exc
                    if should_switch_model:
                        break  # Immediately switch to next Flash model in list
                    if attempt < max_retries:
                        await asyncio.sleep(0.8 * (2**attempt))

        raise GeminiQuotaOrServiceError(
            f"Gemini API unavailable ({type(last_exc).__name__ if last_exc else 'Error'})."
        )


gemini_service = GeminiService()
