"""
LLM Service — Abstraction layer supporting OpenAI and rule-based fallback.
Never hard-codes a single provider.
"""
import json
import logging
import re
from typing import Optional
from backend.config import settings

logger = logging.getLogger("llm_service")


class LLMService:
    """Unified LLM interface. Uses OpenAI when configured, falls back to rule-based generation."""

    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.model = settings.LLM_MODEL
        self._client = None
        if settings.OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                logger.warning(f"OpenAI client init failed: {e}. Using fallback.")

    @property
    def is_llm_available(self) -> bool:
        return self._client is not None

    def generate_json(self, system_prompt: str, user_prompt: str, max_tokens: int = 4000) -> Optional[dict]:
        """Generate and parse JSON response from LLM."""
        if self._client:
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"},
                    temperature=0.3
                )
                content = response.choices[0].message.content
                return json.loads(content)
            except Exception as e:
                logger.error(f"LLM call failed: {e}")
                return None
        return None

    def generate_text(self, system_prompt: str, user_prompt: str, max_tokens: int = 1000) -> Optional[str]:
        """Generate plain text response from LLM."""
        if self._client:
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=max_tokens,
                    temperature=0.7
                )
                return response.choices[0].message.content
            except Exception as e:
                logger.error(f"LLM text gen failed: {e}")
                return None
        return None

    def get_embedding(self, text: str) -> Optional[list]:
        """Get text embedding vector."""
        if self._client:
            try:
                response = self._client.embeddings.create(
                    model=settings.EMBEDDING_MODEL,
                    input=text[:8000]
                )
                return response.data[0].embedding
            except Exception as e:
                logger.error(f"Embedding failed: {e}")
        return None


_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
