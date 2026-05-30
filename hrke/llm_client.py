import time
import logging
import httpx
from hrke.config import (
    OPENROUTER_BASE_URL,
    OPENROUTER_MODEL,
    SECONDS_BETWEEN_REQUESTS,
    MAX_RETRIES,
    LLM_MAX_TOKENS_COMPLEX,
)

logger = logging.getLogger(__name__)

_last_call = 0.0
_api_key: str = ""


def set_api_key(key: str):
    global _api_key
    _api_key = key.strip()


def _rate_limit():
    global _last_call
    elapsed = time.time() - _last_call
    if elapsed < SECONDS_BETWEEN_REQUESTS:
        time.sleep(SECONDS_BETWEEN_REQUESTS - elapsed)
    _last_call = time.time()


def _safe_json(s: str) -> str:
    import re
    s = s.strip()
    if s.startswith("```json"):
        s = s.removeprefix("```json").removesuffix("```").strip()
    elif s.startswith("```"):
        s = s.removeprefix("```").removesuffix("```").strip()
    return s


def call_llm(
    system_prompt: str,
    user_prompt: str,
    model: str | None = None,
    max_tokens: int | None = None,
) -> str:
    _rate_limit()

    if not _api_key:
        raise ValueError(
            "OpenRouter API key is not set. "
            "Set it in the Streamlit sidebar or via the OPENROUTER_API_KEY environment variable."
        )

    resolved_model = model or OPENROUTER_MODEL
    resolved_max_tokens = max_tokens if max_tokens is not None else LLM_MAX_TOKENS_COMPLEX

    headers = {
        "Authorization": f"Bearer {_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://booksummirzer.streamlit.app",
        "X-Title": "BookSummirzer",
    }
    payload = {
        "model": resolved_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.3,
        "max_tokens": resolved_max_tokens,
    }

    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            with httpx.Client(timeout=180) as client:
                resp = client.post(
                    f"{OPENROUTER_BASE_URL}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()

                choices = data.get("choices", [])
                if not choices:
                    raise ValueError("LLM returned empty choices")
                message = choices[0].get("message", {})
                content = message.get("content", "")
                return content

        except httpx.HTTPStatusError as e:
            last_error = e
            logger.warning(f"LLM HTTP error (attempt {attempt+1}): {e.response.status_code} - {e.response.text[:200]}")
        except httpx.TimeoutException as e:
            last_error = e
            logger.warning(f"LLM timeout (attempt {attempt+1})")
        except Exception as e:
            last_error = e
            logger.warning(f"LLM error (attempt {attempt+1}): {e}")

        if attempt < MAX_RETRIES - 1:
            time.sleep(2 ** attempt)

    raise last_error or RuntimeError("LLM call failed after all retries")
