"""Temporary sample data.

Everything here is fake. In a later phase this module is replaced by real
database queries; the routes that import from it should not need to change.
"""

import math
from datetime import date, timedelta

PROVIDER_KEYS = [
    ("groq", "Groq"),
    ("gemini", "Gemini"),
    ("openrouter", "OpenRouter"),
    ("openai", "OpenAI"),
    ("anthropic", "Anthropic"),
]

# Per-provider quota usage (percent) and today's totals
PROVIDER_HEALTH = [
    {"name": "Groq", "used": 100, "status": "limited", "label": "Rate limited"},
    {"name": "Google Gemini", "used": 42, "status": "healthy", "label": "Active"},
    {"name": "OpenRouter", "used": 78, "status": "warning", "label": "Near limit"},
    {"name": "OpenAI", "used": 18, "status": "healthy", "label": "Standby"},
    {"name": "Anthropic", "used": 9, "status": "healthy", "label": "Standby"},
]

PROVIDER_TOTALS = {
    "Groq": {"tokens": "412K", "requests": 310},
    "Google Gemini": {"tokens": "366K", "requests": 244},
    "OpenRouter": {"tokens": "251K", "requests": 160},
    "OpenAI": {"tokens": "142K", "requests": 82},
    "Anthropic": {"tokens": "69K", "requests": 46},
}

OVERVIEW_STATS = [
    {"label": "Tokens today", "value": "1.24M", "change": "+12.4%", "positive": True},
    {"label": "Connected providers", "value": "5", "change": "All keys valid", "positive": True},
    {"label": "Fallbacks this week", "value": "12", "change": "+3 vs last week", "positive": False},
    {"label": "Requests today", "value": "842", "change": "+8.1%", "positive": True},
]

RECENT_ACTIVITY = [
    {
        "id": 1,
        "type": "fallback",
        "title": "Switched from Groq to Gemini",
        "detail": "Rate limit reached during “Quarterly report summary”",
        "time": "12 min ago",
    },
    {
        "id": 2,
        "type": "warning",
        "title": "OpenRouter is at 78% of its limit",
        "detail": "Consider adding another key or enabling fallback",
        "time": "1 hr ago",
    },
    {
        "id": 3,
        "type": "connected",
        "title": "Anthropic key connected",
        "detail": "Connection test passed",
        "time": "Yesterday",
    },
    {
        "id": 4,
        "type": "error",
        "title": "OpenAI request timed out",
        "detail": "Retried automatically and succeeded",
        "time": "Yesterday",
    },
]

ALERTS = [
    {
        "id": 1,
        "severity": "fallback",
        "title": "Switched from Groq to Gemini",
        "detail": "Groq rate limit was reached during “Quarterly report summary”. Context was preserved.",
        "provider": "Groq",
        "time": "12 min ago",
        "read": False,
    },
    {
        "id": 2,
        "severity": "error",
        "title": "Groq rate limit reached",
        "detail": "Requests are temporarily blocked. Limit resets in about 45 minutes.",
        "provider": "Groq",
        "time": "14 min ago",
        "read": False,
    },
    {
        "id": 3,
        "severity": "warning",
        "title": "OpenRouter at 78% of quota",
        "detail": "You may reach the limit soon. Consider enabling fallback or adding another key.",
        "provider": "OpenRouter",
        "time": "1 hr ago",
        "read": False,
    },
    {
        "id": 4,
        "severity": "error",
        "title": "OpenAI request timed out",
        "detail": "The request was retried automatically and succeeded.",
        "provider": "OpenAI",
        "time": "Yesterday",
        "read": True,
    },
    {
        "id": 5,
        "severity": "info",
        "title": "Anthropic key connected",
        "detail": "Connection test passed. 2 models are now available.",
        "provider": "Anthropic",
        "time": "Yesterday",
        "read": True,
    },
    {
        "id": 6,
        "severity": "warning",
        "title": "Gemini usage crossed 40%",
        "detail": "Usage is healthy. This is just an early heads-up.",
        "provider": "Google Gemini",
        "time": "2 days ago",
        "read": True,
    },
]


def generate_usage(days: int) -> list[dict]:
    """Deterministic fake usage (thousands of tokens per provider per day)."""
    today = date.today()
    points = []
    for i in range(days):
        d = today - timedelta(days=days - 1 - i)
        values = {
            key: round(60 + (k + 1) * 18 + 35 * math.sin(i * 0.7 + k * 1.3) + (i % 5) * 6)
            for k, (key, _) in enumerate(PROVIDER_KEYS)
        }
        points.append({"date": f"{d.strftime('%b')} {d.day}", "values": values})
    return points
