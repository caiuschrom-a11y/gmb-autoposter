"""Publish to Google Business Profile via the GBP API.

NOTE: GBP requires an OAuth-authorized user account that owns or manages
the location. The OAuth flow is one-time per business. Tokens are stored
per-customer in the operator's secrets store (out of scope for v0).

v0 wires the API call shape; the operator wires OAuth via their own
google-auth-oauthlib flow.
"""

from __future__ import annotations

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

GBP_API = "https://mybusiness.googleapis.com/v4"


@retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
def publish_post(*, account_id: str, location_id: str, oauth_token: str,
                 summary: str, cta_label: str | None = None, cta_url: str | None = None,
                 topic_type: str = "STANDARD") -> dict:
    """Create a localPost on a Business Profile location."""
    payload = {
        "languageCode": "en-US",
        "summary": summary,
        "topicType": topic_type,
    }
    if cta_label and cta_url:
        payload["callToAction"] = {"actionType": cta_label, "url": cta_url}

    with httpx.Client(timeout=30.0) as c:
        r = c.post(
            f"{GBP_API}/accounts/{account_id}/locations/{location_id}/localPosts",
            headers={"Authorization": f"Bearer {oauth_token}", "Content-Type": "application/json"},
            json=payload,
        )
        r.raise_for_status()
        return r.json()
