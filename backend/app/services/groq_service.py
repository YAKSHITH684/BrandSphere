import json
import re
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.services.prompts import SYSTEM_BASE


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Safely extract and parse a JSON object from an LLM response."""
    text = (raw_text or "").strip()
    if not text:
        raise ValueError("Empty AI response.")
    # Strip markdown code fences if present
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fenced:
        text = fenced.group(1).strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    # Attempt to slice outermost { ... }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        parsed = json.loads(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("Model response did not contain a valid JSON object.")


class GroqService:
    """Backend-only wrapper around the Groq SDK with strict error handling and zero secret logging."""

    def _get_client(self):
        settings = get_settings()
        if not settings.groq_configured:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Groq AI is not configured yet. Set GROQ_API_KEY and GROQ_MODEL in backend/.env "
                    "and restart the server. All manual features continue to work normally."
                ),
            )
        from groq import Groq

        return Groq(api_key=settings.GROQ_API_KEY, timeout=settings.GROQ_TIMEOUT_SECONDS)

    def chat_text(
        self,
        user_prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        temperature: float = 0.4,
        max_tokens: int = 1800,
    ) -> str:
        settings = get_settings()
        client = self._get_client()

        messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt or SYSTEM_BASE}]
        if history:
            for item in history[-10:]:
                role = item.get("role")
                content = item.get("content", "")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content[:3000]})
        messages.append({"role": "user", "content": user_prompt})

        try:
            completion = client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            content = completion.choices[0].message.content or ""
            return content.strip()
        except HTTPException:
            raise
        except Exception as exc:
            err_msg = str(exc).lower()
            err_type = type(exc).__name__.lower()
            if "apiconnectionerror" in err_type or "connection error" in err_msg:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Could not connect to Groq API. Check internet access or firewall settings.",
                )
            if "rate limit" in err_msg or "429" in err_msg or "ratelimiterror" in err_type:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Groq API rate limit reached. Please wait a moment and try again.",
                )
            if "timeout" in err_msg or "apitimeouterror" in err_type:
                raise HTTPException(
                    status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                    detail="Groq API request timed out. Please try again with a shorter prompt.",
                )
            if (
                "model_not_found" in err_msg
                or "does not exist" in err_msg
                or "do not have access" in err_msg
                or ("model" in err_msg and ("not found" in err_msg or "decommissioned" in err_msg))
            ):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=(
                        f"Configured GROQ_MODEL ('{settings.GROQ_MODEL}') is unavailable for this API key. "
                        "Update GROQ_MODEL in backend/.env to a currently available model from the Groq console."
                    ),
                )
            if "api key" in err_msg or "401" in err_msg or "unauthorized" in err_msg or "authenticationerror" in err_type:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Groq API authentication failed. Verify GROQ_API_KEY in backend/.env.",
                )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Groq AI provider error. Your existing drafts were preserved; please try again.",
            )

    def chat_json(
        self,
        user_prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> Dict[str, Any]:
        raw = self.chat_text(
            user_prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        try:
            return _extract_json_object(raw)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Groq returned an unexpected format. Please try again; existing data was not modified.",
            )


groq_service = GroqService()
