from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _text(value: Any, default: str = "") -> str:
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (list, tuple)):
        return " ".join(_text(item) for item in value if item is not None).strip()
    if isinstance(value, dict):
        for key in ("text", "content", "message", "description", "motif", "raison"):
            if key in value:
                return _text(value[key], default)
        return str(value)
    return str(value).strip()


class AgentAction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    type: str
    params: dict[str, Any] = Field(default_factory=dict)


class AgentMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    to: str = "ALL"
    text: str = ""


class AgentSearch(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    entite: str = ""
    requete: str = ""

    @model_validator(mode="before")
    @classmethod
    def _normalize(cls, value: Any) -> Any:
        if isinstance(value, str):
            return {"requete": value}
        if not isinstance(value, dict):
            return {}
        data = dict(value)
        if "entite" not in data:
            for key in ("entity", "node", "noeud", "cible", "entite_id", "id"):
                if data.get(key):
                    data["entite"] = data[key]
                    break
        if "requete" not in data:
            for key in ("query", "question", "q", "recherche", "texte"):
                if data.get(key):
                    data["requete"] = data[key]
                    break
        return data

    @field_validator("entite", "requete", mode="before")
    @classmethod
    def _clean_text(cls, value: Any) -> str:
        return _text(value)


class AgentOutput(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    reflexion_interne: str = Field(default="", alias="reflection")
    actions: list[AgentAction] = Field(default_factory=list)
    messages: list[AgentMessage] = Field(default_factory=list)
    recherches: list[AgentSearch] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _normalize_root(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        data = dict(value)
        if "reflexion_interne" not in data:
            for key in ("reflexion", "reflection", "thought", "pensee", "pensée", "internal_thought"):
                if key in data:
                    data["reflexion_interne"] = data[key]
                    break
        if "actions" not in data:
            for key in ("action", "actions_json"):
                if key in data:
                    data["actions"] = data[key]
                    break
        if "messages" not in data:
            for key in ("message", "messages_json", "communications"):
                if key in data:
                    data["messages"] = data[key]
                    break
        if "recherches" not in data:
            for key in ("recherche", "recherches_documentaires", "searches", "queries", "requetes"):
                if key in data:
                    data["recherches"] = data[key]
                    break
        return data

    @field_validator("reflexion_interne", mode="before")
    @classmethod
    def _clean_thought(cls, value: Any) -> str:
        return _text(value)

    @field_validator("actions", mode="before")
    @classmethod
    def _clean_actions(cls, value: Any) -> list[dict[str, Any]]:
        if value is None:
            return []
        if isinstance(value, dict):
            value = [value]
        if not isinstance(value, (list, tuple)):
            return []
        cleaned: list[dict[str, Any]] = []
        for item in value:
            if isinstance(item, str):
                cleaned.append({"type": item, "params": {}})
                continue
            if not isinstance(item, dict):
                continue
            action_type = (
                item.get("type")
                or item.get("action")
                or item.get("action_type")
                or item.get("name")
                or item.get("nom")
                or ""
            )
            params = item.get("params")
            if params is None:
                params = item.get("parametres") or item.get("paramètres") or {}
            if not isinstance(params, dict):
                params = {}
            merged = dict(params)
            for key, val in item.items():
                if key not in {
                    "type",
                    "action",
                    "action_type",
                    "name",
                    "nom",
                    "params",
                    "parametres",
                    "paramètres",
                }:
                    merged.setdefault(key, val)
            cleaned.append({"type": _text(action_type), "params": merged})
        return cleaned

    @field_validator("recherches", mode="before")
    @classmethod
    def _clean_searches(cls, value: Any) -> list[Any]:
        if value is None:
            return []
        if isinstance(value, (str, dict)):
            return [value]
        if isinstance(value, (list, tuple)):
            return [item for item in value if isinstance(item, (str, dict))]
        return []

    @field_validator("messages", mode="before")
    @classmethod
    def _clean_messages(cls, value: Any) -> list[dict[str, Any]]:
        if value is None:
            return []
        if isinstance(value, dict):
            value = [value]
        if not isinstance(value, (list, tuple)):
            return []
        cleaned: list[dict[str, Any]] = []
        for item in value:
            if isinstance(item, str):
                cleaned.append({"to": "ALL", "text": item.strip()})
                continue
            if not isinstance(item, dict):
                continue
            recipient = item.get("to") or item.get("recipient") or item.get("destinataire") or item.get("dest") or "ALL"
            if isinstance(recipient, (list, tuple)):
                recipient = recipient[0] if recipient else "ALL"
            text = item.get("text") or item.get("content") or item.get("message") or item.get("contenu") or ""
            cleaned.append({"to": _text(recipient, "ALL") or "ALL", "text": _text(text)})
        return cleaned


class MJOrder(BaseModel):
    model_config = ConfigDict(extra="ignore")

    client_name: str = "Client Industriel"
    product_code: str
    quantity: int
    unit_price: float
    due_turn: int
    penalty_per_late_turn: float = 100.0

    @model_validator(mode="before")
    @classmethod
    def _normalize(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        data = dict(value)
        aliases = {
            "client_name": ("client_name", "client", "nom_client", "entreprise"),
            "product_code": ("product_code", "product", "produit", "code_produit"),
            "quantity": ("quantity", "qty", "quantite", "quantité"),
            "unit_price": ("unit_price", "price", "prix_unitaire", "prix", "prix_unitaire_eur"),
            "due_turn": ("due_turn", "due", "delai", "délai", "echeance", "échéance", "turn_due"),
            "penalty_per_late_turn": (
                "penalty_per_late_turn",
                "penalty",
                "penalite",
                "pénalité",
                "penalite_retard",
                "pénalité_retard",
            ),
        }
        for target, keys in aliases.items():
            if target in data and data[target] is not None:
                continue
            for key in keys:
                if key in data and data[key] is not None:
                    data[target] = data[key]
                    break
        return data

    @field_validator("client_name", mode="before")
    @classmethod
    def _clean_client(cls, value: Any) -> str:
        return _text(value, "Client Industriel") or "Client Industriel"

    @field_validator("product_code", mode="before")
    @classmethod
    def _clean_product(cls, value: Any) -> str:
        text = _text(value).upper()
        if text in ("V1", "G2", "T3"):
            return text
        # Les petits modèles renvoient parfois un produit combiné ("G2 | T3", "V1 + G2")
        # ou un libellé complet ("Vanne Thermique V1") : on retient le premier code valide.
        found = re.findall(r"V1|G2|T3", text)
        if found:
            return found[0]
        return text

    @field_validator("quantity", "due_turn", mode="before")
    @classmethod
    def _coerce_int(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("entier attendu")
        if isinstance(value, (int, float)):
            if isinstance(value, float) and not value.is_integer():
                raise ValueError("entier attendu")
            return int(value)
        if isinstance(value, str):
            match = re.search(r"[-+]?\d+(?:[.,]\d+)?", value.replace(" ", ""))
            if not match:
                raise ValueError("entier attendu")
            number = float(match.group(0).replace(",", "."))
            if not number.is_integer():
                raise ValueError("entier attendu")
            return int(number)
        return value

    @field_validator("unit_price", "penalty_per_late_turn", mode="before")
    @classmethod
    def _coerce_float(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("nombre attendu")
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            cleaned = value.strip().replace("€", "").replace(" ", "").replace(",", ".")
            match = re.search(r"[-+]?\d+(?:\.\d+)?", cleaned)
            if not match:
                raise ValueError("nombre attendu")
            try:
                return float(match.group(0))
            except ValueError as exc:
                raise ValueError("nombre attendu") from exc
        return value


class MJEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: str
    params: dict[str, Any] = Field(default_factory=dict)
    description: str = ""

    @model_validator(mode="before")
    @classmethod
    def _normalize(cls, value: Any) -> Any:
        if isinstance(value, str):
            return {"type": value, "params": {}, "description": ""}
        if not isinstance(value, dict):
            return value
        data = dict(value)
        if "type" not in data:
            for key in ("event_type", "event", "type_evenement", "evenement_type"):
                if key in data:
                    data["type"] = data[key]
                    break
        if "params" not in data:
            for key in ("parametres", "paramètres", "details", "data"):
                if key in data and isinstance(data[key], dict):
                    data["params"] = data[key]
                    break
            else:
                data["params"] = {}
        if "description" not in data:
            for key in ("desc", "texte", "message"):
                if key in data:
                    data["description"] = data[key]
                    break
        return data

    @field_validator("type", mode="before")
    @classmethod
    def _clean_type(cls, value: Any) -> str:
        return _text(value).upper().replace(" ", "_")

    @field_validator("params", mode="before")
    @classmethod
    def _clean_params(cls, value: Any) -> dict[str, Any]:
        return value if isinstance(value, dict) else {}

    @field_validator("description", mode="before")
    @classmethod
    def _clean_description(cls, value: Any) -> str:
        return _text(value)


class MJOrchestration(BaseModel):
    model_config = ConfigDict(extra="ignore")

    priorites: list[str] = Field(default_factory=list)
    commentaire: str = ""

    @model_validator(mode="before")
    @classmethod
    def _normalize(cls, value: Any) -> Any:
        if value is None:
            return {"priorites": [], "commentaire": ""}
        if isinstance(value, str):
            return {"priorites": [value], "commentaire": ""}
        if isinstance(value, (list, tuple)):
            return {"priorites": list(value), "commentaire": ""}
        if not isinstance(value, dict):
            return {"priorites": [], "commentaire": ""}
        data = dict(value)
        if "priorites" not in data:
            for key in ("priorités", "priorities", "ordre", "order", "roles", "prochains"):
                if key in data:
                    data["priorites"] = data[key]
                    break
        if "commentaire" not in data:
            for key in ("commentary", "comment", "raison", "reason", "note"):
                if key in data:
                    data["commentaire"] = data[key]
                    break
        return data

    @field_validator("priorites", mode="before")
    @classmethod
    def _clean_priorities(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, (list, tuple)):
            return []
        return [_text(item) for item in value if _text(item)]

    @field_validator("commentaire", mode="before")
    @classmethod
    def _clean_comment(cls, value: Any) -> str:
        return _text(value)


def _normalize_orchestration_root(data: dict[str, Any]) -> None:
    if "orchestration" not in data:
        for key in ("orchestration_initiale", "orchestration_initial", "ordre_activation", "priorites"):
            if key in data and data[key] is not None:
                data["orchestration"] = data[key]
                break
    if data.get("orchestration") in ("", "aucun", "AUCUN", "null", "None"):
        data["orchestration"] = None


class MJOutput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    reflexion_interne: str = ""
    nouveaux_ordres: list[MJOrder] = Field(default_factory=list)
    evenement: MJEvent | None = None
    orchestration: MJOrchestration | None = None

    @model_validator(mode="before")
    @classmethod
    def _normalize_root(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        data = dict(value)
        if "reflexion_interne" not in data:
            for key in ("reflexion", "reflection", "thought", "pensee", "pensée"):
                if key in data:
                    data["reflexion_interne"] = data[key]
                    break
        if "nouveaux_ordres" not in data:
            for key in ("orders", "ordres", "nouvelles_commandes", "new_orders", "demandes"):
                if key in data:
                    data["nouveaux_ordres"] = data[key]
                    break
        if "evenement" not in data:
            for key in ("event", "alea", "aléa", "evenement_monde", "événement"):
                if key in data:
                    data["evenement"] = data[key]
                    break
        if data.get("evenement") in ("", "aucun", "AUCUN", "null", "None"):
            data["evenement"] = None
        _normalize_orchestration_root(data)
        return data

    @field_validator("reflexion_interne", mode="before")
    @classmethod
    def _clean_thought(cls, value: Any) -> str:
        return _text(value)

    @field_validator("nouveaux_ordres", mode="before")
    @classmethod
    def _clean_orders(cls, value: Any) -> list[Any]:
        if value is None:
            return []
        if isinstance(value, dict):
            return [value]
        return value if isinstance(value, list) else []


class MJRegieOutput(AgentOutput):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    orchestration: MJOrchestration | None = None

    @model_validator(mode="before")
    @classmethod
    def _normalize_regie(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        data = dict(value)
        _normalize_orchestration_root(data)
        return data


class VetoDecision(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    reflexion_interne: str = ""
    decision: str = ""
    motif: str = ""

    @model_validator(mode="before")
    @classmethod
    def _normalize_veto(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        data = dict(value)
        if "decision" not in data:
            for key in ("verdict", "status", "action", "choix"):
                if key in data:
                    data["decision"] = data[key]
                    break
        if "motif" not in data:
            for key in ("reason", "raison", "justification", "explication"):
                if key in data:
                    data["motif"] = data[key]
                    break
        return data

    @field_validator("reflexion_interne", "decision", "motif", mode="before")
    @classmethod
    def _clean_fields(cls, value: Any) -> str:
        return _text(value)

