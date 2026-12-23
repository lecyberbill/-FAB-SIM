from __future__ import annotations

from typing import Any

PROVIDERS: dict[str, dict[str, Any]] = {
    "ollama": {
        "id": "ollama",
        "label": "Ollama (local)",
        "api_style": "ollama",
        "requires_key": False,
        "default_base_url": "http://127.0.0.1:11434",
        "default_model": "llama3.1:8b",
        "env_key": None,
        "fallback_env": None,
        "description": "Serveur Ollama local ou distant. Aucune clé API requise.",
        "key_hint": "",
    },
    "openai": {
        "id": "openai",
        "label": "OpenAI (ChatGPT)",
        "api_style": "openai",
        "requires_key": True,
        "default_base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "env_key": "FAB_SIM_API_KEY_OPENAI",
        "fallback_env": "OPENAI_API_KEY",
        "description": "API OpenAI (Chat Completions). Clé de la forme sk-...",
        "key_hint": "Clé API OpenAI",
    },
    "deepseek": {
        "id": "deepseek",
        "label": "DeepSeek",
        "api_style": "openai",
        "requires_key": True,
        "default_base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat",
        "env_key": "FAB_SIM_API_KEY_DEEPSEEK",
        "fallback_env": "DEEPSEEK_API_KEY",
        "description": "API DeepSeek (compatible OpenAI). Modèles : deepseek-chat, deepseek-reasoner.",
        "key_hint": "Clé API DeepSeek",
    },
    "anthropic": {
        "id": "anthropic",
        "label": "Anthropic (Claude)",
        "api_style": "anthropic",
        "requires_key": True,
        "default_base_url": "https://api.anthropic.com/v1",
        "default_model": "claude-3-5-sonnet-latest",
        "env_key": "FAB_SIM_API_KEY_ANTHROPIC",
        "fallback_env": "ANTHROPIC_API_KEY",
        "description": "API Messages d'Anthropic (Claude).",
        "key_hint": "Clé API Anthropic (sk-ant-...)",
    },
    "google": {
        "id": "google",
        "label": "Google Gemini",
        "api_style": "gemini",
        "requires_key": True,
        "default_base_url": "https://generativelanguage.googleapis.com/v1beta",
        "default_model": "gemini-2.5-flash",
        "env_key": "FAB_SIM_API_KEY_GOOGLE",
        "fallback_env": "GEMINI_API_KEY",
        "description": "API Google Gemini (generateContent).",
        "key_hint": "Clé API Google AI Studio",
    },
    "openrouter": {
        "id": "openrouter",
        "label": "OpenRouter",
        "api_style": "openai",
        "requires_key": True,
        "default_base_url": "https://openrouter.ai/api/v1",
        "default_model": "openai/gpt-4o-mini",
        "env_key": "FAB_SIM_API_KEY_OPENROUTER",
        "fallback_env": "OPENROUTER_API_KEY",
        "description": "Passerelle OpenRouter (compatible OpenAI), accès à de nombreux modèles.",
        "key_hint": "Clé API OpenRouter (sk-or-...)",
    },
    "mistral": {
        "id": "mistral",
        "label": "Mistral AI",
        "api_style": "openai",
        "requires_key": True,
        "default_base_url": "https://api.mistral.ai/v1",
        "default_model": "mistral-large-latest",
        "env_key": "FAB_SIM_API_KEY_MISTRAL",
        "fallback_env": "MISTRAL_API_KEY",
        "description": "API Mistral AI (compatible OpenAI).",
        "key_hint": "Clé API Mistral",
    },
    "xai": {
        "id": "xai",
        "label": "xAI (Grok)",
        "api_style": "openai",
        "requires_key": True,
        "default_base_url": "https://api.x.ai/v1",
        "default_model": "grok-2-latest",
        "env_key": "FAB_SIM_API_KEY_XAI",
        "fallback_env": "XAI_API_KEY",
        "description": "API xAI (compatible OpenAI).",
        "key_hint": "Clé API xAI",
    },
    "custom": {
        "id": "custom",
        "label": "OpenAI-compatible (personnalisé)",
        "api_style": "openai",
        "requires_key": False,
        "default_base_url": "http://localhost:1234/v1",
        "default_model": "",
        "env_key": "FAB_SIM_API_KEY_CUSTOM",
        "fallback_env": "OPENAI_API_KEY",
        "description": "Tout serveur compatible OpenAI (vLLM, LM Studio, LiteLLM, proxy interne...). Pour LM Studio, activez le serveur local et utilisez http://localhost:1234/v1 (avec /v1). Clé optionnelle.",
        "key_hint": "Clé API (optionnelle)",
    },
}

PROVIDER_ALIASES: dict[str, str] = {
    "ollama": "ollama",
    "local": "ollama",
    "openai": "openai",
    "chatgpt": "openai",
    "gpt": "openai",
    "deepseek": "deepseek",
    "anthropic": "anthropic",
    "claude": "anthropic",
    "google": "google",
    "gemini": "google",
    "openrouter": "openrouter",
    "mistral": "mistral",
    "xai": "xai",
    "grok": "xai",
    "custom": "custom",
    "openai_compatible": "custom",
    "openai-compatible": "custom",
}


def normalize_provider(value: Any) -> str:
    key = str(value or "ollama").strip().lower().replace(" ", "_")
    return PROVIDER_ALIASES.get(key, key)


def get_provider(provider: Any) -> dict[str, Any]:
    normalized = normalize_provider(provider)
    if normalized not in PROVIDERS:
        raise ValueError(f"Fournisseur de modèle inconnu : {provider!r}")
    return PROVIDERS[normalized]


def provider_list() -> list[dict[str, Any]]:
    return [dict(PROVIDERS[key]) for key in PROVIDERS]
