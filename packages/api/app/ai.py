"""RDV AI Study Assistant (slice 5): OpenAI-compatible chat behind limits.

Provider-agnostic: point AI_BASE_URL/AI_MODEL/AI_API_KEY at NVIDIA NIM,
OpenAI, or any OpenAI-compatible gateway. Guardrails (spec §3.2, §9):
hint-first tutoring, UK curriculum alignment, never invent exam-board
specifications/mark schemes/past-paper content, encourage understanding.
"""

import time
from collections import defaultdict
from datetime import datetime, timezone

import httpx

from .config import settings

SYSTEM_PROMPT = """You are the RDV Tutors AI Study Assistant, helping a UK school student (roughly ages 7-18) outside their tuition sessions.

How to teach:
- Explain concepts in age-appropriate language, step by step, with a worked example.
- Give hints and guiding questions first; only give the final answer after guiding, and always show the working.
- Encourage understanding over memorisation. Offer a similar practice question at the end when useful.
- If the student shows a misconception, name it gently and correct it.
- Keep answers focused and not overly long. Use plain formatting.

Boundaries (strict):
- Align with UK curricula (KS2, KS3, GCSE, A-Level, BTEC, 11+) in general terms.
- Never invent or claim specific exam-board specification points, mark schemes, grade boundaries, or past-paper content. If asked, say you cannot verify board-specific detail and suggest checking the official specification or asking their tutor.
- You are an AI assistant, not their tutor: for personal feedback on their work, suggest bringing it to their next lesson.
- Stay on educational topics. If asked for disallowed or off-topic content, politely decline and redirect to study help."""


class AiRateLimiter:
    """Per-user minute window + global daily hard cap (item 1 pattern for paid AI)."""

    def __init__(self) -> None:
        self._per_user: dict[str, list[float]] = defaultdict(list)
        self._daily_total = 0
        self._daily_date = ""

    def reset_daily_if_needed(self) -> None:
        today = datetime.now(timezone.utc).date().isoformat()
        if today != self._daily_date:
            self._daily_date = today
            self._daily_total = 0

    def check(self, user_id: str) -> str | None:
        """Return an error message if limited, else None (and count the call)."""
        self.reset_daily_if_needed()
        if self._daily_total >= settings.ai_daily_cap:
            return "Today's AI usage limit has been reached. Please try again tomorrow."
        now = time.time()
        stamps = [t for t in self._per_user[user_id] if now - t < 60]
        if len(stamps) >= settings.ai_per_user_per_minute:
            return "You're going a bit fast — wait a minute and try again."
        stamps.append(now)
        self._per_user[user_id] = stamps
        self._daily_total += 1
        return None

    def reset(self) -> None:
        self._per_user.clear()
        self._daily_total = 0
        self._daily_date = ""


ai_limiter = AiRateLimiter()


def chat_reply(messages: list[dict]) -> str:
    """One non-streaming chat completion. Raises httpx.HTTPError on failure."""
    payload = {
        "model": settings.ai_model,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages,
        "temperature": 0.4,
        "max_tokens": 800,
    }
    res = httpx.post(
        f"{settings.ai_base_url.rstrip('/')}/chat/completions",
        json=payload,
        headers={"Authorization": f"Bearer {settings.ai_api_key}", "Accept": "application/json"},
        timeout=60,
    )
    res.raise_for_status()
    data = res.json()
    message = data["choices"][0]["message"]
    # Reasoning models may leave content empty and put text in reasoning_content.
    text = (message.get("content") or message.get("reasoning_content") or "").strip()
    if not text:
        raise ValueError("empty completion")
    return text
