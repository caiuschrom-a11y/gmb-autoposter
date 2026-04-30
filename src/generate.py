"""Generate a daily Google Business Profile post via local Qwen.

Post types (Google's spec):
  STANDARD       — generic update with text + media + CTA
  EVENT          — date-bounded event
  OFFER          — coupon/promo with optional code
  PRODUCT        — single product spotlight
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "qwen3-30b"


@dataclass
class GeneratedPost:
    type: str
    summary: str          # the body text Google calls "summary" (max 1500 chars)
    cta_label: str | None
    cta_url: str | None


PROMPT = """You write Google Business Profile posts for a small local business.

Output STRICT JSON:
{
  "type": "STANDARD|EVENT|OFFER|PRODUCT",
  "summary": "post body, 100-300 chars, friendly local tone",
  "cta_label": "BOOK|ORDER|LEARN_MORE|SIGN_UP|CALL|null",
  "cta_url": "URL or null"
}

Rules:
- DO NOT use hashtags. Google deprioritizes them.
- DO NOT all-caps. Sounds spammy.
- DO use the specific business detail provided (today's special, recent
  service, season, weather context). Generic posts get zero engagement.
- 100-300 chars. Hard limit.
- Always include a CTA when there's a useful URL.
- Pick STANDARD unless a clear event/offer/product context exists.

Today's date: {today}
"""


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=4))
def generate(*, business_name: str, business_type: str, hint: str = "", booking_url: str | None = None,
             client: OpenAI | None = None) -> GeneratedPost:
    c = client or OpenAI(base_url=DEFAULT_BASE_URL, api_key="lm-studio")

    user = f"""Business: {business_name} ({business_type})
Today's hint: {hint or '(no specific event/promo today)'}
Booking URL: {booking_url or 'none configured'}

Write today's post."""

    resp = c.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": PROMPT.format(today=date.today().isoformat())},
            {"role": "user", "content": user},
        ],
        max_tokens=400, temperature=0.7,
        response_format={"type": "json_object"},
    )

    text = (resp.choices[0].message.content or "").strip()
    if text.startswith("```"):
        text = text.strip("`").lstrip("json").strip()
    data = json.loads(text)
    return GeneratedPost(
        type=str(data.get("type", "STANDARD")),
        summary=str(data.get("summary", ""))[:1500],
        cta_label=data.get("cta_label"),
        cta_url=data.get("cta_url") or booking_url,
    )
