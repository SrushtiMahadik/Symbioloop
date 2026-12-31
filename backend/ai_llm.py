import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
load_dotenv(APP_DIR / ".env")  # reads backend/.env when present

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"


class LLMNotConfiguredError(RuntimeError):
    """Raised when no LLM/Groq API key is configured in the environment."""


class LLMRequestError(RuntimeError):
    """Raised when the upstream LLM API returns an error or cannot be reached."""


def get_config() -> tuple[str, str, str]:
    base_url = (os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URL).strip().rstrip("/")
    model = (os.getenv("LLM_MODEL") or DEFAULT_MODEL).strip()
    api_key = (os.getenv("LLM_API_KEY") or os.getenv("GROQ_API_KEY") or "").strip()
    return base_url, model, api_key


def is_configured() -> bool:
    _, _, api_key = get_config()
    return bool(api_key)


def _sanitize_error(text: str, api_key: str) -> str:
    if api_key:
        text = text.replace(api_key, "[REDACTED]")
    return text.strip()


def chat(
    system_prompt: str,
    user_prompt: str,
    *,
    temperature: float = 0.1,
    timeout: int = 45,
) -> str:
    base_url, model, api_key = get_config()
    if not api_key:
        raise LLMNotConfiguredError(
            "Groq API key is missing. Set LLM_API_KEY (or GROQ_API_KEY) in backend/.env and restart the backend."
        )

    body = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "SymbioLoop/1.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            raw = exc.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                err = parsed.get("error")
                if isinstance(err, dict):
                    detail = str(err.get("message") or "")
                elif err:
                    detail = str(err)
        except Exception:
            detail = ""
        detail = _sanitize_error(detail, api_key)
        suffix = f": {detail}" if detail else ""
        if exc.code == 401:
            raise LLMRequestError(f"Groq API authentication failed (HTTP 401){suffix}. Check your API key.") from exc
        if exc.code == 429:
            raise LLMRequestError(f"Groq API rate limit reached (HTTP 429){suffix}. Please try again shortly.") from exc
        raise LLMRequestError(f"Groq API request failed (HTTP {exc.code}){suffix}.") from exc
    except urllib.error.URLError as exc:
        reason = _sanitize_error(str(exc.reason), api_key)
        raise LLMRequestError(f"Could not reach the Groq API ({reason}).") from exc
    except TimeoutError as exc:
        raise LLMRequestError("The Groq API request timed out. Please try again.") from exc
    except (json.JSONDecodeError, ValueError) as exc:
        raise LLMRequestError("Received an invalid JSON response from the Groq API.") from exc

    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMRequestError("Received an unexpected response format from the Groq API.") from exc

    if not isinstance(content, str) or not content.strip():
        raise LLMRequestError("The Groq API returned an empty answer.")
    return content.strip()


def ask(question: str) -> str:
    return chat(
        "You are SymbioAI, a helper for rubber waste reuse. Be brief.",
        question,
    )


if __name__ == "__main__":  # quick key and model check when run directly
    base_url, model, api_key = get_config()
    print(f"Base URL: {base_url}")
    print(f"Model: {model}")
    print(f"API key configured: {'yes' if api_key else 'no'}")
    print(ask("How can NBR rubber scrap be reused?"))
