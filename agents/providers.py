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


ROLE_IDS: tuple[str, ...] = ("DIRECTEUR", "COMPTABLE", "VENDEUR", "KARIM", "LUCAS", "SOPHIE", "MJ")
EFFORTS: tuple[tuple[str, str], ...] = (("low", "Faible"), ("medium", "Moyen"), ("high", "Élevé"))
EFFORT_ALIASES: dict[str, str] = {
    "low": "low", "faible": "low", "bas": "low", "min": "low", "0": "low",
    "medium": "medium", "moyen": "medium", "normal": "medium", "med": "medium", "1": "medium",
    "high": "high", "eleve": "high", "élevé": "high", "haut": "high", "max": "high", "2": "high",
}
EFFORT_NUM_PREDICT: dict[str, int] = {"low": 1024, "medium": 2400, "high": 8192}
PROFILE_KEYS: tuple[str, ...] = (
    "provider", "model", "base_url", "temperature", "max_tokens", "num_predict",
    "effort", "num_ctx", "think", "timeout_seconds",
)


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


def normalize_effort(value: Any) -> str:
    key = str(value or "medium").strip().lower()
    return EFFORT_ALIASES.get(key, "medium")


def resolve_llm_config(llm_cfg: dict[str, Any] | None, role: str | None = None) -> dict[str, Any]:
    """Fusionne le fournisseur par défaut et le profil optionnel d'un rôle."""
    cfg = {key: value for key, value in (llm_cfg or {}).items() if key != "roles"}
    if not role:
        return cfg
    roles = (llm_cfg or {}).get("roles")
    profile = roles.get(role) if isinstance(roles, dict) else None
    if not isinstance(profile, dict):
        return cfg
    for key in PROFILE_KEYS:
        if key in ("max_tokens", "effort"):
            continue
        value = profile.get(key)
        if value is not None and value != "":
            cfg[key] = value
    max_tokens = profile.get("max_tokens")
    if max_tokens is not None and max_tokens != "" and not profile.get("num_predict"):
        cfg["num_predict"] = max_tokens
    effort = profile.get("effort")
    if effort is not None and str(effort).strip():
        normalized_effort = normalize_effort(effort)
        cfg["effort"] = normalized_effort
        if not profile.get("num_predict") and (max_tokens is None or max_tokens == ""):
            cfg["num_predict"] = EFFORT_NUM_PREDICT[normalized_effort]
    return cfg


def role_profile(llm_cfg: dict[str, Any] | None, role: str) -> dict[str, Any] | None:
    """Retourne le profil explicite d'un rôle, ou None s'il hérite du réglage global."""
    roles = (llm_cfg or {}).get("roles")
    if not isinstance(roles, dict):
        return None
    profile = roles.get(role)
    return dict(profile) if isinstance(profile, dict) and profile else None
