from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from typing import Any

import httpx

from .providers import get_provider, normalize_provider
from .secrets_store import get_api_key

RATE_LIMIT_MAX_ATTEMPTS = 4
RATE_LIMIT_MAX_WAIT_SECONDS = 120.0
TRANSIENT_HTTP_STATUSES = (429, 500, 502, 503, 504, 529)
_RATE_LIMIT_LOCK = threading.Lock()
_RATE_LIMIT_STATE: dict[str, dict[str, float]] = {}


def _rate_limit_key(provider: str, base_url: str, model: str) -> str:
    return f"{provider}|{base_url}|{model}"


def reset_rate_limit_state() -> None:
    with _RATE_LIMIT_LOCK:
        _RATE_LIMIT_STATE.clear()


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResponse:
    content: str
    thinking: str
    latency_ms: int
    eval_count: int = 0
    prompt_eval_count: int = 0
    done_reason: str | None = None
    model: str = ""
    raw: dict[str, Any] | None = None


class BaseLLMClient:
    provider = "unknown"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "",
        temperature: float = 0.65,
        timeout: float = 240.0,
        num_predict: int = 2400,
        num_ctx: int = 8192,
        think: bool = False,
        requires_key: bool = False,
        label: str = "",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._api_key = api_key or ""
        self.temperature = float(temperature)
        self.timeout = float(timeout)
        self.num_predict = int(num_predict)
        self.num_ctx = int(num_ctx)
        self.think = bool(think)
        self.requires_key = bool(requires_key)
        self.label = label or self.provider

    def _require_key(self) -> None:
        if self.requires_key and not self._api_key:
            raise LLMError(f"Clé API manquante pour {self.label}. Renseignez-la dans Réglages.")

    def _timeout(self) -> httpx.Timeout:
        return httpx.Timeout(self.timeout, connect=10.0)

    def _auth_error(self, response: httpx.Response) -> LLMError:
        detail = ""
        try:
            body = response.json()
            detail = str((body.get("error") or {}).get("message") or body.get("error") or "")[:300]
        except Exception:
            detail = response.text[:300]
        return LLMError(f"{self.label} — clé API refusée (HTTP {response.status_code}) : {detail}")

    def _wait_for_rate_slot(self) -> None:
        key = _rate_limit_key(self.provider, self.base_url, self.model)
        while True:
            with _RATE_LIMIT_LOCK:
                state = _RATE_LIMIT_STATE.setdefault(
                    key, {"cooldown_until": 0.0, "next_allowed": 0.0, "min_interval": 0.0, "min_interval_until": 0.0}
                )
                now = time.monotonic()
                interval_active = state["min_interval"] > 0 and now < state["min_interval_until"]
                wait = state["cooldown_until"] - now
                if interval_active:
                    wait = max(wait, state["next_allowed"] - now)
                if wait <= 0:
                    if interval_active:
                        state["next_allowed"] = now + state["min_interval"]
                    return
            time.sleep(min(max(wait, 0.05), 1.0))

    @staticmethod
    def _parse_retry_delay(response: httpx.Response) -> float:
        delay = 0.0
        header = response.headers.get("retry-after") or response.headers.get("Retry-After")
        if header:
            try:
                delay = float(str(header).strip().rstrip("s"))
            except ValueError:
                delay = 0.0
        text = response.text or ""
        if delay <= 0:
            try:
                body = response.json()
            except ValueError:
                body = None
            if isinstance(body, dict):
                error = body.get("error") if isinstance(body.get("error"), dict) else body
                if isinstance(error, dict):
                    for detail in error.get("details") or []:
                        if isinstance(detail, dict) and detail.get("retryDelay"):
                            raw_delay = str(detail.get("retryDelay") or "")
                            try:
                                delay = float(raw_delay.rstrip("s"))
                            except ValueError:
                                pass
                            if delay > 0:
                                break
                    if delay <= 0:
                        message = str(error.get("message") or "")
                        match = re.search(r"retry in ([\d.]+)s", message, re.I)
                        if match:
                            delay = float(match.group(1))
        if delay <= 0:
            match = re.search(r"retry(?:Delay|\s+after)?[:\s\"]+([\d.]+)s", text, re.I)
            if match:
                delay = float(match.group(1))
        if delay <= 0:
            delay = 5.0
        return max(1.0, min(delay + 1.0, RATE_LIMIT_MAX_WAIT_SECONDS))

    @staticmethod
    def _is_daily_quota(response: httpx.Response) -> bool:
        text = (response.text or "").lower()
        return any(
            token in text
            for token in ("per day", "perday", "per_day", "daily limit", "requests per day")
        )

    def _note_rate_limit(self, response: httpx.Response) -> float:
        delay = self._parse_retry_delay(response)
        text = response.text or ""
        rpm = 0.0
        match = re.search(r"limit:\s*(\d+)", text, re.I)
        if match:
            try:
                rpm = float(match.group(1))
            except ValueError:
                rpm = 0.0
        key = _rate_limit_key(self.provider, self.base_url, self.model)
        now = time.monotonic()
        with _RATE_LIMIT_LOCK:
            state = _RATE_LIMIT_STATE.setdefault(
                key, {"cooldown_until": 0.0, "next_allowed": 0.0, "min_interval": 0.0, "min_interval_until": 0.0}
            )
            state["cooldown_until"] = max(state["cooldown_until"], now + delay)
            if rpm > 0:
                interval = max((60.0 / rpm) * 1.05, 1.0)
                state["min_interval"] = interval
                state["min_interval_until"] = max(state["min_interval_until"], now + 300.0)
                state["next_allowed"] = max(state["next_allowed"], now + delay)
        return delay

    def _post_with_retry(self, post_fn: Any, max_attempts: int = RATE_LIMIT_MAX_ATTEMPTS) -> httpx.Response:
        last_response: httpx.Response | None = None
        rate_limit_failures = 0
        for attempt in range(max_attempts):
            self._wait_for_rate_slot()
            response = post_fn()
            last_response = response
            status = response.status_code
            if status not in TRANSIENT_HTTP_STATUSES:
                return response
            if status == 429:
                if self._is_daily_quota(response):
                    raise LLMError(
                        f"{self.label} ({self.model}) — quota journalier épuisé (HTTP 429). "
                        "Basculez sur un autre modèle/fournisseur ou réessayez après réinitialisation du quota. "
                        f"Détail : {(response.text or '')[:300]}"
                    )
                rate_limit_failures += 1
                delay = self._note_rate_limit(response)
                if rate_limit_failures >= 2 or attempt + 1 >= max_attempts:
                    raise LLMError(
                        f"{self.label} ({self.model}) — limite de débit atteinte (HTTP 429). "
                        f"Nouvelle tentative possible dans ~{delay:.0f} s. "
                        "Réduisez le nombre d'appels, choisissez un autre modèle/fournisseur ou activez un plan payant. "
                        f"Détail : {(response.text or '')[:300]}"
                    )
                time.sleep(delay)
                continue
            if attempt + 1 >= max_attempts:
                raise LLMError(
                    f"{self.label} ({self.model}) — service temporairement indisponible (HTTP {status}) "
                    f"après {max_attempts} tentatives. Détail : {(response.text or '')[:300]}"
                )
            delay = min(2.0 * (2 ** attempt), 15.0)
            time.sleep(delay)
        assert last_response is not None
        return last_response

    def chat(self, messages: list[dict[str, str]]) -> LLMResponse:
        raise NotImplementedError

    def health(self, timeout: float = 6.0) -> dict[str, Any]:
        return {
            "online": False,
            "model_available": False,
            "models": [],
            "error": "Health check non implémenté.",
            "provider": self.provider,
        }


class OllamaClient(BaseLLMClient):
    provider = "ollama"

    def __init__(
        self,
        base_url: str,
        model: str,
        temperature: float = 0.65,
        timeout: float = 240.0,
        num_predict: int = 2400,
        num_ctx: int = 8192,
        think: bool = False,
        api_key: str = "",
        requires_key: bool = False,
        label: str = "Ollama (local)",
    ) -> None:
        super().__init__(
            base_url=base_url,
            model=model,
            api_key=api_key,
            temperature=temperature,
            timeout=timeout,
            num_predict=num_predict,
            num_ctx=num_ctx,
            think=think,
            requires_key=False,
            label=label,
        )

    def _payload(self, messages: list[dict[str, str]], include_think: bool = True) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "keep_alive": "15m",
            "options": {
                "temperature": self.temperature,
                "num_predict": self.num_predict,
                "num_ctx": self.num_ctx,
                "top_p": 0.9,
            },
        }
        if include_think:
            payload["think"] = self.think
        return payload

    def chat(self, messages: list[dict[str, str]]) -> LLMResponse:
        started = time.perf_counter()
        url = f"{self.base_url}/api/chat"
        try:
            with httpx.Client(timeout=self._timeout()) as client:
                response = self._post_with_retry(
                    lambda: client.post(url, json=self._payload(messages, include_think=True))
                )
                if response.status_code == 400 and "think" in response.text.lower():
                    response = self._post_with_retry(
                        lambda: client.post(url, json=self._payload(messages, include_think=False))
                    )
        except httpx.TimeoutException as exc:
            raise LLMError(f"Délai dépassé ({self.timeout:.0f} s) en appelant {url}") from exc
        except httpx.HTTPError as exc:
            raise LLMError(f"Erreur réseau vers {url} : {exc}") from exc

        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise LLMError(f"Ollama HTTP {response.status_code} : {response.text[:400]}")

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMError(f"Réponse Ollama non JSON : {response.text[:300]}") from exc

        message = data.get("message") or {}
        content = (message.get("content") or "").strip()
        thinking = (message.get("thinking") or "").strip()
        done_reason = data.get("done_reason")
        if not content:
            raise LLMError(
                f"Réponse vide du modèle (done_reason={done_reason}, eval_count={data.get('eval_count')}). "
                "Le budget de tokens est peut-être épuisé par le raisonnement."
            )
        return LLMResponse(
            content=content,
            thinking=thinking,
            latency_ms=latency_ms,
            eval_count=int(data.get("eval_count") or 0),
            prompt_eval_count=int(data.get("prompt_eval_count") or 0),
            done_reason=done_reason,
            model=str(data.get("model") or self.model),
            raw=data,
        )

    def health(self, timeout: float = 6.0) -> dict[str, Any]:
        url = f"{self.base_url}/api/tags"
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.get(url)
                response.raise_for_status()
                data = response.json()
            models = [str(item.get("name") or item.get("model") or "") for item in data.get("models", [])]
            available = self.model in models or f"{self.model}:latest" in models or any(
                m.split(":")[0] == self.model.split(":")[0] for m in models
            )
            return {
                "online": True,
                "model_available": available,
                "models": models,
                "error": None,
                "provider": self.provider,
            }
        except Exception as exc:
            return {
                "online": False,
                "model_available": False,
                "models": [],
                "error": str(exc),
                "provider": self.provider,
            }


def _extract_models_openai(data: Any) -> list[str]:
    models: list[str] = []
    if isinstance(data, dict):
        for item in data.get("data") or []:
            if isinstance(item, dict):
                value = item.get("id") or item.get("name")
                if value:
                    models.append(str(value))
    return models


def _model_matches(models: list[str], model: str, provider: str = "") -> bool:
    if not models:
        return True
    wanted = model.strip()
    for candidate in models:
        if candidate == wanted:
            return True
        if provider == "openrouter" and candidate.endswith("/" + wanted):
            return True
        if candidate.split(":")[0] == wanted.split(":")[0]:
            return True
    return False


class OpenAICompatibleClient(BaseLLMClient):
    provider = "openai"

    def __init__(self, *args: Any, provider: str = "openai", reasoning_effort: str = "", **kwargs: Any) -> None:
        self.provider = provider
        self.reasoning_effort = str(reasoning_effort or "").strip().lower()
        super().__init__(*args, **kwargs)

    def _base_candidates(self) -> list[str]:
        base = self.base_url.rstrip("/")
        if base.endswith("/v1"):
            return [base]
        return [base, f"{base}/v1"]

    def _base_hint(self) -> str:
        if self.provider == "custom":
            return " Vérifiez l'URL de base : pour LM Studio, activez le serveur local et utilisez http://localhost:1234/v1 (avec /v1)."
        return " Vérifiez l'URL de base de l'API (elle se termine généralement par /v1)."

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def _post(
        self,
        client: httpx.Client,
        base_url: str,
        messages: list[dict[str, str]],
        use_response_format: bool,
    ) -> httpx.Response:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.num_predict,
        }
        if use_response_format:
            payload["response_format"] = {"type": "json_object"}
        if self.provider == "deepseek" and not self.think:
            payload["thinking"] = {"type": "disabled"}
        if self.reasoning_effort:
            payload["reasoning_effort"] = self.reasoning_effort
        return client.post(f"{base_url}/chat/completions", headers=self._headers(), json=payload)

    def _looks_like_missing_endpoint(self, text: str) -> bool:
        lowered = (text or "").lower()
        return any(
            token in lowered
            for token in ("unexpected endpoint", "not found", "no route", "404", "unknown endpoint")
        )

    def chat(self, messages: list[dict[str, str]]) -> LLMResponse:
        self._require_key()
        started = time.perf_counter()
        bases = self._base_candidates()
        last_error = ""
        for index, base_url in enumerate(bases):
            url = f"{base_url}/chat/completions"
            try:
                with httpx.Client(timeout=self._timeout()) as client:
                    response = self._post_with_retry(
                        lambda: self._post(client, base_url, messages, use_response_format=True)
                    )
                    if response.status_code == 400 and any(
                        token in response.text.lower() for token in ("response_format", "json_object", "json mode")
                    ):
                        response = self._post_with_retry(
                            lambda: self._post(client, base_url, messages, use_response_format=False)
                        )
            except httpx.TimeoutException as exc:
                raise LLMError(f"Délai dépassé ({self.timeout:.0f} s) en appelant {url}") from exc
            except httpx.HTTPError as exc:
                raise LLMError(f"Erreur réseau vers {url} : {exc}") from exc

            if response.status_code == 404 and index + 1 < len(bases):
                last_error = response.text[:400]
                continue
            if response.status_code in (401, 403):
                raise self._auth_error(response)
            if response.status_code >= 400:
                raise LLMError(f"{self.label} HTTP {response.status_code} : {response.text[:500]}{self._base_hint()}")
            try:
                data = response.json()
            except ValueError as exc:
                raise LLMError(f"Réponse {self.label} non JSON : {response.text[:300]}") from exc

            choices = data.get("choices") or []
            if not choices:
                error = str(data.get("error") or data)
                if index + 1 < len(bases) and self._looks_like_missing_endpoint(error):
                    last_error = error[:400]
                    continue
                raise LLMError(f"{self.label} n'a renvoyé aucun choix : {error[:400]}{self._base_hint()}")

            latency_ms = int((time.perf_counter() - started) * 1000)
            choice = choices[0] or {}
            message = choice.get("message") or {}
            content = message.get("content")
            if isinstance(content, list):
                content = "".join(str(part.get("text") or "") for part in content if isinstance(part, dict))
            content = (content or "").strip()
            thinking = str(message.get("reasoning_content") or message.get("reasoning") or "").strip()
            if not content:
                raise LLMError(
                    f"Réponse vide de {self.label} (finish_reason={choice.get('finish_reason')}). "
                    "Le budget de tokens est peut-être épuisé par le raisonnement."
                )
            usage = data.get("usage") or {}
            prompt_tokens = int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
            completion_tokens = int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)
            return LLMResponse(
                content=content,
                thinking=thinking,
                latency_ms=latency_ms,
                eval_count=completion_tokens,
                prompt_eval_count=prompt_tokens,
                done_reason=str(choice.get("finish_reason") or ""),
                model=str(data.get("model") or self.model),
                raw=data,
            )
        raise LLMError(f"{self.label} — endpoint introuvable sur {self.base_url} : {last_error}{self._base_hint()}")

    def health(self, timeout: float = 6.0) -> dict[str, Any]:
        if self.requires_key and not self._api_key:
            return {
                "online": False,
                "model_available": False,
                "models": [],
                "error": f"Clé API manquante pour {self.label}.",
                "provider": self.provider,
                "key_required": True,
            }
        bases = self._base_candidates()
        last_error = ""
        for index, base_url in enumerate(bases):
            url = f"{base_url}/models"
            try:
                with httpx.Client(timeout=timeout) as client:
                    response = client.get(url, headers=self._headers())
            except Exception as exc:
                return {
                    "online": False,
                    "model_available": False,
                    "models": [],
                    "error": f"{exc}{self._base_hint()}",
                    "provider": self.provider,
                }
            if response.status_code in (401, 403):
                return {
                    "online": True,
                    "model_available": False,
                    "models": [],
                    "error": f"Clé API refusée (HTTP {response.status_code}).",
                    "provider": self.provider,
                }
            if response.status_code == 404 and index + 1 < len(bases):
                last_error = response.text[:200]
                continue
            if response.status_code >= 400:
                return {
                    "online": False,
                    "model_available": False,
                    "models": [],
                    "error": f"HTTP {response.status_code} : {response.text[:200]}{self._base_hint()}",
                    "provider": self.provider,
                }
            models = _extract_models_openai(response.json())
            return {
                "online": True,
                "model_available": _model_matches(models, self.model, self.provider),
                "models": models[:80],
                "error": None,
                "provider": self.provider,
            }
        return {
            "online": False,
            "model_available": False,
            "models": [],
            "error": f"Endpoint /models introuvable sur {self.base_url} : {last_error}{self._base_hint()}",
            "provider": self.provider,
        }


class AnthropicClient(BaseLLMClient):
    provider = "anthropic"

    ANTHROPIC_VERSION = "2023-06-01"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "anthropic-version": self.ANTHROPIC_VERSION}
        if self._api_key:
            headers["x-api-key"] = self._api_key
        return headers

    def chat(self, messages: list[dict[str, str]]) -> LLMResponse:
        self._require_key()
        started = time.perf_counter()
        url = f"{self.base_url}/messages"
        system_parts = [m.get("content", "") for m in messages if m.get("role") == "system"]
        conversation = [
            {"role": m.get("role", "user"), "content": m.get("content", "")}
            for m in messages
            if m.get("role") in ("user", "assistant")
        ]
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.num_predict,
            "temperature": self.temperature,
            "messages": conversation,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)
        try:
            with httpx.Client(timeout=self._timeout()) as client:
                response = self._post_with_retry(
                    lambda: client.post(url, headers=self._headers(), json=payload)
                )
        except httpx.TimeoutException as exc:
            raise LLMError(f"Délai dépassé ({self.timeout:.0f} s) en appelant {url}") from exc
        except httpx.HTTPError as exc:
            raise LLMError(f"Erreur réseau vers {url} : {exc}") from exc

        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code in (401, 403):
            raise self._auth_error(response)
        if response.status_code >= 400:
            raise LLMError(f"{self.label} HTTP {response.status_code} : {response.text[:500]}")
        try:
            data = response.json()
        except ValueError as exc:
            raise LLMError(f"Réponse {self.label} non JSON : {response.text[:300]}") from exc

        text_parts: list[str] = []
        thinking_parts: list[str] = []
        for block in data.get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                text_parts.append(str(block.get("text") or ""))
            elif block.get("type") in ("thinking", "reasoning"):
                thinking_parts.append(str(block.get("thinking") or block.get("text") or ""))
        content = "".join(text_parts).strip()
        if not content:
            raise LLMError(
                f"Réponse vide de {self.label} (stop_reason={data.get('stop_reason')}). "
                "Le budget de tokens est peut-être épuisé par le raisonnement."
            )
        usage = data.get("usage") or {}
        return LLMResponse(
            content=content,
            thinking="".join(thinking_parts).strip(),
            latency_ms=latency_ms,
            eval_count=int(usage.get("output_tokens") or 0),
            prompt_eval_count=int(usage.get("input_tokens") or 0),
            done_reason=str(data.get("stop_reason") or ""),
            model=str(data.get("model") or self.model),
            raw=data,
        )

    def health(self, timeout: float = 6.0) -> dict[str, Any]:
        if self.requires_key and not self._api_key:
            return {
                "online": False,
                "model_available": False,
                "models": [],
                "error": f"Clé API manquante pour {self.label}.",
                "provider": self.provider,
                "key_required": True,
            }
        url = f"{self.base_url}/models"
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.get(url, headers=self._headers())
            if response.status_code in (401, 403):
                return {
                    "online": True,
                    "model_available": False,
                    "models": [],
                    "error": f"Clé API refusée (HTTP {response.status_code}).",
                    "provider": self.provider,
                }
            if response.status_code >= 400:
                return {
                    "online": False,
                    "model_available": False,
                    "models": [],
                    "error": f"HTTP {response.status_code} : {response.text[:200]}",
                    "provider": self.provider,
                }
            models = _extract_models_openai(response.json())
            return {
                "online": True,
                "model_available": _model_matches(models, self.model, self.provider),
                "models": models[:80],
                "error": None,
                "provider": self.provider,
            }
        except Exception as exc:
            return {
                "online": False,
                "model_available": False,
                "models": [],
                "error": str(exc),
                "provider": self.provider,
            }


class GeminiClient(BaseLLMClient):
    provider = "google"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["x-goog-api-key"] = self._api_key
        return headers

    def _post(self, client: httpx.Client, payload: dict[str, Any]) -> httpx.Response:
        model_path = self.model.strip()
        if model_path.startswith("models/"):
            model_path = model_path[len("models/"):]
        url = f"{self.base_url}/models/{model_path}:generateContent"
        return client.post(url, headers=self._headers(), json=payload)

    def chat(self, messages: list[dict[str, str]]) -> LLMResponse:
        self._require_key()
        started = time.perf_counter()
        system_parts = [m.get("content", "") for m in messages if m.get("role") == "system"]
        contents = [
            {
                "role": "user" if m.get("role") == "user" else "model",
                "parts": [{"text": m.get("content", "")}],
            }
            for m in messages
            if m.get("role") in ("user", "assistant")
        ]
        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": self.temperature,
                "maxOutputTokens": self.num_predict,
                "responseMimeType": "application/json",
            },
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}
        model_path = self.model.strip()
        if model_path.startswith("models/"):
            model_path = model_path[len("models/"):]
        url = f"{self.base_url}/models/{model_path}:generateContent"
        try:
            with httpx.Client(timeout=self._timeout()) as client:
                response = self._post_with_retry(lambda: self._post(client, payload))
                if response.status_code == 400 and "responsemimetype" in response.text.lower():
                    payload["generationConfig"].pop("responseMimeType", None)
                    response = self._post_with_retry(lambda: self._post(client, payload))
        except httpx.TimeoutException as exc:
            raise LLMError(f"Délai dépassé ({self.timeout:.0f} s) en appelant {url}") from exc
        except httpx.HTTPError as exc:
            raise LLMError(f"Erreur réseau vers {url} : {exc}") from exc

        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code in (401, 403):
            raise self._auth_error(response)
        if response.status_code >= 400:
            raise LLMError(f"{self.label} HTTP {response.status_code} : {response.text[:500]}")
        try:
            data = response.json()
        except ValueError as exc:
            raise LLMError(f"Réponse {self.label} non JSON : {response.text[:300]}") from exc

        candidates = data.get("candidates") or []
        if not candidates:
            feedback = data.get("promptFeedback") or {}
            raise LLMError(f"{self.label} n'a renvoyé aucun candidat : {str(feedback or data)[:400]}")
        parts = (((candidates[0] or {}).get("content") or {}).get("parts") or [])
        text_parts: list[str] = []
        thinking_parts: list[str] = []
        for part in parts:
            if not isinstance(part, dict):
                continue
            text = str(part.get("text") or "")
            if part.get("thought"):
                thinking_parts.append(text)
            else:
                text_parts.append(text)
        content = "".join(text_parts).strip()
        if not content:
            raise LLMError(
                f"Réponse vide de {self.label} (finishReason={candidates[0].get('finishReason')}). "
                "Le budget de tokens est peut-être épuisé par le raisonnement."
            )
        usage = data.get("usageMetadata") or {}
        return LLMResponse(
            content=content,
            thinking="".join(thinking_parts).strip(),
            latency_ms=latency_ms,
            eval_count=int(usage.get("candidatesTokenCount") or 0),
            prompt_eval_count=int(usage.get("promptTokenCount") or 0),
            done_reason=str(candidates[0].get("finishReason") or ""),
            model=str(data.get("modelVersion") or self.model),
            raw=data,
        )

    def health(self, timeout: float = 6.0) -> dict[str, Any]:
        if self.requires_key and not self._api_key:
            return {
                "online": False,
                "model_available": False,
                "models": [],
                "error": f"Clé API manquante pour {self.label}.",
                "provider": self.provider,
                "key_required": True,
            }
        url = f"{self.base_url}/models"
        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.get(url, headers=self._headers())
            if response.status_code in (401, 403):
                return {
                    "online": True,
                    "model_available": False,
                    "models": [],
                    "error": f"Clé API refusée (HTTP {response.status_code}).",
                    "provider": self.provider,
                }
            if response.status_code >= 400:
                return {
                    "online": False,
                    "model_available": False,
                    "models": [],
                    "error": f"HTTP {response.status_code} : {response.text[:200]}",
                    "provider": self.provider,
                }
            models = []
            for item in response.json().get("models") or []:
                name = str(item.get("name") or "")
                if name.startswith("models/"):
                    name = name[len("models/"):]
                if name:
                    models.append(name)
            return {
                "online": True,
                "model_available": _model_matches(models, self.model.strip().removeprefix("models/"), self.provider),
                "models": models[:80],
                "error": None,
                "provider": self.provider,
            }
        except Exception as exc:
            return {
                "online": False,
                "model_available": False,
                "models": [],
                "error": str(exc),
                "provider": self.provider,
            }


def build_llm_client(llm_cfg: dict[str, Any] | None, api_key: str | None = None) -> BaseLLMClient:
    cfg = llm_cfg or {}
    provider = normalize_provider(cfg.get("provider", "ollama"))
    info = get_provider(provider)
    base_url = str(cfg.get("base_url") or info["default_base_url"]).rstrip("/")
    model = str(cfg.get("model") or info["default_model"])
    if api_key is None:
        key = get_api_key(provider) or ""
    else:
        key = str(api_key or "")
    common: dict[str, Any] = {
        "base_url": base_url,
        "model": model,
        "api_key": key,
        "temperature": float(cfg.get("temperature", 0.65)),
        "timeout": float(cfg.get("timeout_seconds", 240)),
        "num_predict": int(cfg.get("num_predict", 2400)),
        "num_ctx": int(cfg.get("num_ctx", 8192)),
        "think": bool(cfg.get("think", False)),
        "requires_key": bool(info["requires_key"]),
        "label": str(info["label"]),
    }
    style = info["api_style"]
    if style == "ollama":
        return OllamaClient(**common)
    if style == "anthropic":
        return AnthropicClient(**common)
    if style == "gemini":
        return GeminiClient(**common)
    reasoning_effort = str(cfg.get("reasoning_effort") or "").strip().lower()
    return OpenAICompatibleClient(provider=provider, reasoning_effort=reasoning_effort, **common)


# Alias de compatibilité pour les imports existants.
LLMClient = OllamaClient
