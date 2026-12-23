from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

import agents.llm_client as llm_module
import web.manager as manager_module
from agents.llm_client import AnthropicClient, GeminiClient, LLMError, OllamaClient, OpenAICompatibleClient, build_llm_client
from agents.secrets_store import delete_api_key, get_api_key, key_status, key_store_info, save_api_key
from web.manager import SimulationManager


class FakeResponse:
    def __init__(self, data: dict[str, Any], status_code: int = 200) -> None:
        self._data = data
        self.status_code = status_code
        self.text = json.dumps(data)

    def json(self) -> dict[str, Any]:
        return self._data


class FakeHttpClient:
    response: FakeResponse = FakeResponse({})
    calls: list[dict[str, Any]] = []

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    def __enter__(self) -> "FakeHttpClient":
        return self

    def __exit__(self, *args: Any) -> None:
        return None

    def post(self, url: str, headers: dict[str, str] | None = None, json: dict[str, Any] | None = None) -> FakeResponse:
        FakeHttpClient.calls.append({"url": url, "headers": headers or {}, "json": json or {}})
        return FakeHttpClient.response

    def get(self, url: str, headers: dict[str, str] | None = None) -> FakeResponse:
        FakeHttpClient.calls.append({"url": url, "headers": headers or {}})
        return FakeHttpClient.response


def _cfg(provider: str) -> dict[str, Any]:
    return {
        "provider": provider,
        "model": "test-model",
        "base_url": "https://example.invalid/v1",
        "temperature": 0.1,
        "timeout_seconds": 30,
        "num_predict": 500,
        "num_ctx": 4096,
        "think": False,
    }


def test_secret_store_stores_outside_project_and_never_exposes_key(tmp_path: Path, monkeypatch) -> None:
    store = tmp_path / "user-home" / ".fab-sim"
    monkeypatch.setenv("FAB_SIM_KEY_STORE_DIR", str(store))
    for name in ("FAB_SIM_API_KEY_OPENAI", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    assert get_api_key("openai") is None
    save_api_key("openai", "sk-test-secret-123")
    assert get_api_key("openai") == "sk-test-secret-123"
    assert key_status()["openai"] is True

    info = key_store_info()
    assert info["path"] == str(store / ".env")
    assert "sk-test-secret" not in json.dumps(info)
    content = (store / ".env").read_text(encoding="utf-8")
    assert "FAB_SIM_API_KEY_OPENAI=sk-test-secret-123" in content

    delete_api_key("openai")
    assert get_api_key("openai") is None
    assert key_status()["openai"] is False


def test_factory_builds_each_provider_and_requires_keys(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAB_SIM_KEY_STORE_DIR", str(tmp_path / "keys"))
    monkeypatch.setattr(llm_module.httpx, "Client", FakeHttpClient)
    expected = {
        "ollama": OllamaClient,
        "openai": OpenAICompatibleClient,
        "deepseek": OpenAICompatibleClient,
        "anthropic": AnthropicClient,
        "google": GeminiClient,
        "openrouter": OpenAICompatibleClient,
        "mistral": OpenAICompatibleClient,
        "xai": OpenAICompatibleClient,
        "custom": OpenAICompatibleClient,
    }
    for provider, cls in expected.items():
        client = build_llm_client(_cfg(provider), api_key="test-key")
        assert isinstance(client, cls)
        assert client.provider == provider

    for provider in ("openai", "deepseek", "anthropic", "google", "openrouter", "mistral", "xai"):
        client = build_llm_client(_cfg(provider), api_key="")
        health = client.health()
        assert health["online"] is False
        assert health["model_available"] is False
        assert "manquante" in (health["error"] or "").lower()
        with pytest.raises(LLMError, match="Clé API manquante"):
            client.chat([{"role": "user", "content": "{}"}])

    # custom sans clé reste autorisé (serveur local compatible OpenAI).
    custom = build_llm_client(_cfg("custom"), api_key="")
    assert custom.requires_key is False


def test_openai_compatible_chat_payload_and_usage(monkeypatch) -> None:
    FakeHttpClient.calls = []
    FakeHttpClient.response = FakeResponse(
        {
            "model": "test-model",
            "choices": [{"message": {"content": '{"ok": true}', "reasoning_content": "réflexion"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 123, "completion_tokens": 45},
        }
    )
    monkeypatch.setattr(llm_module.httpx, "Client", FakeHttpClient)
    client = build_llm_client(_cfg("deepseek"), api_key="sk-deepseek-test")
    response = client.chat([{"role": "system", "content": "sys"}, {"role": "user", "content": "user"}])
    assert response.content == '{"ok": true}'
    assert response.thinking == "réflexion"
    assert response.prompt_eval_count == 123 and response.eval_count == 45
    call = FakeHttpClient.calls[0]
    assert call["url"] == "https://example.invalid/v1/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer sk-deepseek-test"
    assert call["json"]["messages"][0]["role"] == "system"
    assert call["json"]["response_format"] == {"type": "json_object"}


def test_openai_compatible_falls_back_to_v1_when_custom_url_lacks_it(monkeypatch) -> None:
    calls: list[str] = []

    class FallbackHttpClient(FakeHttpClient):
        def post(self, url: str, headers: dict[str, str] | None = None, json: dict[str, Any] | None = None) -> FakeResponse:
            calls.append(url)
            if len(calls) == 1:
                # LM Studio / proxys peuvent renvoyer ce message sans /v1.
                return FakeResponse({"error": "Unexpected endpoint or method. (POST /chat/completions)"}, status_code=200)
            return FakeResponse(
                {
                    "model": "test-model",
                    "choices": [{"message": {"content": '{"ok": true}'}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 4},
                }
            )

    monkeypatch.setattr(llm_module.httpx, "Client", FallbackHttpClient)
    cfg = _cfg("custom")
    cfg["base_url"] = "http://localhost:1234"
    client = build_llm_client(cfg, api_key="")
    response = client.chat([{"role": "user", "content": "user"}])
    assert response.content == '{"ok": true}'
    assert calls == [
        "http://localhost:1234/chat/completions",
        "http://localhost:1234/v1/chat/completions",
    ]
    # Le fournisseur personnalisé propose désormais /v1 par défaut (LM Studio).
    from agents.providers import get_provider
    assert get_provider("custom")["default_base_url"] == "http://localhost:1234/v1"


def test_anthropic_chat_payload_and_usage(monkeypatch) -> None:
    FakeHttpClient.calls = []
    FakeHttpClient.response = FakeResponse(
        {
            "model": "test-model",
            "content": [
                {"type": "thinking", "thinking": "réflexion interne"},
                {"type": "text", "text": '{"ok": true}'},
            ],
            "stop_reason": "end_turn",
            "usage": {"input_tokens": 77, "output_tokens": 12},
        }
    )
    monkeypatch.setattr(llm_module.httpx, "Client", FakeHttpClient)
    client = build_llm_client(_cfg("anthropic"), api_key="sk-ant-test")
    response = client.chat([{"role": "system", "content": "sys"}, {"role": "user", "content": "user"}])
    assert response.content == '{"ok": true}'
    assert response.thinking == "réflexion interne"
    assert response.prompt_eval_count == 77 and response.eval_count == 12
    call = FakeHttpClient.calls[0]
    assert call["url"] == "https://example.invalid/v1/messages"
    assert call["headers"]["x-api-key"] == "sk-ant-test"
    assert call["headers"]["anthropic-version"] == "2023-06-01"
    assert call["json"]["system"] == "sys"
    assert all(message["role"] != "system" for message in call["json"]["messages"])


def test_gemini_chat_payload_and_usage(monkeypatch) -> None:
    FakeHttpClient.calls = []
    FakeHttpClient.response = FakeResponse(
        {
            "modelVersion": "test-model",
            "candidates": [
                {
                    "content": {"parts": [{"text": "réflexion", "thought": True}, {"text": '{"ok": true}'}]},
                    "finishReason": "STOP",
                }
            ],
            "usageMetadata": {"promptTokenCount": 88, "candidatesTokenCount": 21},
        }
    )
    monkeypatch.setattr(llm_module.httpx, "Client", FakeHttpClient)
    client = build_llm_client(_cfg("google"), api_key="gemini-test-key")
    response = client.chat([{"role": "system", "content": "sys"}, {"role": "user", "content": "user"}])
    assert response.content == '{"ok": true}'
    assert response.thinking == "réflexion"
    assert response.prompt_eval_count == 88 and response.eval_count == 21
    call = FakeHttpClient.calls[0]
    assert call["url"] == "https://example.invalid/v1/models/test-model:generateContent"
    assert call["headers"]["x-goog-api-key"] == "gemini-test-key"
    assert call["json"]["generationConfig"]["responseMimeType"] == "application/json"
    assert call["json"]["systemInstruction"]["parts"][0]["text"] == "sys"


def test_manager_settings_saves_key_outside_repo_and_not_in_config(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAB_SIM_KEY_STORE_DIR", str(tmp_path / "user-secrets"))
    for name in ("FAB_SIM_API_KEY_OPENAI", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(manager_module, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(manager_module, "BENCHMARKS_DIR", tmp_path / "benchmarks")
    monkeypatch.setattr(manager_module, "BENCHMARK_LATEST_PATH", tmp_path / "benchmarks" / "latest.json")
    monkeypatch.setattr(manager_module, "HISTORY_PATH", tmp_path / "protocol_history.json")
    monkeypatch.setattr(manager_module, "MARATHON_ANALYSIS_PATH", tmp_path / "analyse_comparative.md")
    monkeypatch.setattr(manager_module, "MARATHON_SUMMARY_PATH", tmp_path / "marathon_last.json")
    monkeypatch.setattr(manager_module, "MARATHON_REPORTS_DIR", tmp_path / "rapports")

    config = {
        "simulation": {
            "protocol": "linear", "max_turns": 2, "event_probability": 0.0, "auto_delay_seconds": 0.0,
            "random_seed": 42,
            "hybrid": {"windows": [4, 5, 6], "max_signals_per_turn": 3, "max_signals_per_window": 1, "max_signals_per_agent_turn": 1},
            "event_driven": {"max_activations": 6, "max_calls_per_agent": 1, "mj_intervient": False, "mj_interval": 3, "mj_max_interventions": 0, "des": {"day_start_hour": 8, "day_length_minutes": 600, "initial_spacing_minutes": 10, "direct_message_delay_minutes": 5, "broadcast_message_delay_minutes": 10, "mj_regie_times_minutes": []}},
            "promo": {"enabled": False, "turns": [], "item_code": "ACIER", "discount_pct": 25, "max_units": 40},
        },
        "llm": {"provider": "ollama", "model": "mock", "base_url": "http://127.0.0.1:11434", "temperature": 0.1, "max_retries": 1, "num_predict": 500, "num_ctx": 2048, "think": False},
        "web": {"host": "127.0.0.1", "port": 8000},
        "marathon": {"turns_per_mode": 1, "order": ["linear", "hybrid", "event_driven"], "pause_between_modes_seconds": 0.0},
        "benchmark": {"turns_per_run": 1, "seeds": [42], "protocols": ["linear", "hybrid", "event_driven"], "balanced_order": True, "mj_intervient": False, "pause_between_runs_seconds": 0.0},
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8")
    mgr = SimulationManager(config_path=config_path, db_path=tmp_path / "main.db")

    with pytest.raises(ValueError, match="Clé API requise"):
        mgr.save_settings({"provider": "openai", "model": "gpt-test", "base_url": "https://api.openai.com/v1"})

    snapshot = mgr.save_settings(
        {
            "provider": "openai", "model": "gpt-test", "base_url": "https://api.openai.com/v1",
            "temperature": 0.2, "max_turns": 3, "protocol": "linear", "mj_intervient": True,
            "api_key": "sk-manager-secret-xyz",
        }
    )
    assert snapshot["config"]["provider"] == "openai"
    assert snapshot["config"]["model"] == "gpt-test"
    written = config_path.read_text(encoding="utf-8")
    assert "sk-manager-secret-xyz" not in written
    assert "api_key" not in written
    store_file = tmp_path / "user-secrets" / ".env"
    assert store_file.exists()
    assert "sk-manager-secret-xyz" in store_file.read_text(encoding="utf-8")
    public = mgr.get_settings_public()
    assert "sk-manager-secret-xyz" not in json.dumps(public)
    assert public["keys"]["openai"] is True
    assert public["llm"]["provider"] == "openai"
