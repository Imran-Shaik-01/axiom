"""The providers Axiom supports. Seeded into MongoDB at startup.

This is real directory information, not mock data. Provider-specific connection tests
live in app/services/provider_check.py. Models listed here are descriptive only; the
model registry arrives in a later phase. Key prefixes are never validated, because
providers change key formats (Google now issues keys starting with "AQ." as well as "AIza").
"""

PROVIDERS = [
    {
        "id": "groq",
        "name": "Groq",
        "description": "Ultra-fast inference for open models, ideal for low-latency tasks.",
        "models": ["Llama 3.3 70B", "Mixtral 8x7B"],
        "key_url": "https://console.groq.com/keys",
        "key_placeholder": "gsk_...",
        "instructions": [
            "Sign in to the Groq console (the link below opens it).",
            "Go to API Keys and choose Create API Key.",
            "Copy the key straight away and paste it here. Many consoles show it only once.",
        ],
    },
    {
        "id": "gemini",
        "name": "Google Gemini",
        "description": "Google's multimodal models with very large context windows.",
        "models": ["Gemini 2.5 Pro", "Gemini 2.5 Flash"],
        "key_url": "https://aistudio.google.com/apikey",
        "key_placeholder": "AIza... or AQ...",
        "instructions": [
            "Sign in to Google AI Studio with your Google account.",
            "Open Get API key and create a key.",
            "Copy the key and paste it here.",
        ],
    },
    {
        "id": "openrouter",
        "name": "OpenRouter",
        "description": "One key that routes to hundreds of models from many labs.",
        "models": ["Auto router", "100+ models"],
        "key_url": "https://openrouter.ai/keys",
        "key_placeholder": "sk-or-...",
        "instructions": [
            "Sign in to OpenRouter.",
            "Open Keys and create a new key.",
            "Copy the key right away and paste it here.",
        ],
    },
    {
        "id": "openai",
        "name": "OpenAI",
        "description": "GPT models for chat, reasoning, coding and more.",
        "models": ["GPT-5", "GPT-5 mini"],
        "key_url": "https://platform.openai.com/api-keys",
        "key_placeholder": "sk-...",
        "instructions": [
            "Sign in to the OpenAI platform.",
            "Open API keys and create a new secret key.",
            "Copy the key right away and paste it here. It is shown only once.",
        ],
    },
    {
        "id": "anthropic",
        "name": "Anthropic",
        "description": "Claude models, strong at writing, analysis and long tasks.",
        "models": ["Claude Sonnet", "Claude Haiku"],
        "key_url": "https://console.anthropic.com/settings/keys",
        "key_placeholder": "sk-ant-...",
        "instructions": [
            "Sign in to the Anthropic Console.",
            "Open Settings, then API Keys, and create a key.",
            "Copy the key right away and paste it here. It is shown only once.",
        ],
    },
]
