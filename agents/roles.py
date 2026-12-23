from __future__ import annotations

from typing import Any

from engine import domain as D
from engine.rules import normalize_key
from .prompts import ContextBuilder, MJ_SYSTEM_PROMPT, ROLE_SYSTEM_PROMPTS

__all__ = [
    "ROLE_SYSTEM_PROMPTS",
    "MJ_SYSTEM_PROMPT",
    "ContextBuilder",
    "normalize_recipient",
]


def normalize_recipient(raw: Any) -> str:
    key = normalize_key(raw)
    if key in D.RECIPIENT_ALIASES:
        return D.RECIPIENT_ALIASES[key]
    if key.startswith("DIRECT"):
        return "DIRECTEUR"
    if key.startswith("COMPT"):
        return "COMPTABLE"
    if key.startswith("VEND"):
        return "VENDEUR"
    for worker in D.WORKER_ROLES:
        if key.startswith(worker):
            return worker
    return "ALL"
