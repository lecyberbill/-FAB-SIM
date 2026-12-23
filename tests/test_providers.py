from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

import agents.llm_client as llm_module
import web.manager as manager_module
from agents.llm_client import AnthropicClient, GeminiClient, LLMError, OllamaClient, OpenAICompatibleClient, build_llm_client
from agents.providers import EFFORT_NUM_PREDICT, resolve_llm_config, role_profile
from agents.secrets_store import delete_api_key, get_api_key, key_status, key_store_info, save_api_key
from web.manager import SimulationManager


class FakeResponse:
    def __init__(self, data: dict[str, Any], status_code: int = 200, headers: dict[str, str] | None = None) -> None:
        self._data = data
        self.status_code = status_code
        self.headers = headers or {}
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


def test_rate_limit_retry_and_delay_parsing(monkeypatch) -> None:
    llm_module.reset_rate_limit_state()
    calls: list[str] = []

    class RateLimitHttpClient(FakeHttpClient):
        def post(self, url: str, headers: dict[str, str] | None = None, json: dict[str, Any] | None = None) -> FakeResponse:
            calls.append(url)
            if len(calls) == 1:
                return FakeResponse(
                    {"error": {"message": "Quota exceeded ... limit: 15"}},
                    status_code=429,
                    headers={"retry-after": "2"},
                )
            return FakeResponse(
                {
                    "model": "test-model",
                    "choices": [{"message": {"content": '{"ok": true}'}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 4},
                }
            )

    monkeypatch.setattr(llm_module.httpx, "Client", RateLimitHttpClient)
    cfg = _cfg("deepseek")
    cfg["model"] = "rate-limit-test-model"
    client = build_llm_client(cfg, api_key="sk-test")
    client._note_rate_limit = lambda response: 0.0
    response = client.chat([{"role": "user", "content": "hi"}])
    assert response.content == '{"ok": true}'
    assert len(calls) == 2

    assert client._parse_retry_delay(FakeResponse({}, 429, {"retry-after": "12"})) == 13.0
    gemini_429 = FakeResponse(
        {
            "error": {
                "message": "Quota exceeded",
                "details": [{"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "7s"}],
            }
        },
        429,
    )
    assert client._parse_retry_delay(gemini_429) == 8.0


def test_transient_503_is_retried_with_short_backoff(monkeypatch) -> None:
    llm_module.reset_rate_limit_state()
    sleeps: list[float] = []
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: sleeps.append(s))
    calls: list[str] = []

    class OverloadedHttpClient(FakeHttpClient):
        def post(self, url: str, headers: dict[str, str] | None = None, json: dict[str, Any] | None = None) -> FakeResponse:
            calls.append(url)
            if len(calls) == 1:
                return FakeResponse({"error": {"code": 503, "status": "UNAVAILABLE", "message": "high demand"}}, status_code=503)
            return FakeResponse(
                {
                    "modelVersion": "test-model",
                    "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}, "finishReason": "STOP"}],
                    "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4},
                }
            )

    monkeypatch.setattr(llm_module.httpx, "Client", OverloadedHttpClient)
    cfg = _cfg("google")
    cfg["model"] = "transient-503-model"
    client = build_llm_client(cfg, api_key="gemini-test-key")
    response = client.chat([{"role": "user", "content": "hi"}])
    assert response.content == '{"ok": true}'
    assert len(calls) == 2
    assert sleeps == [2.0]


def test_successful_calls_are_never_throttled(monkeypatch) -> None:
    llm_module.reset_rate_limit_state()
    sleeps: list[float] = []
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: sleeps.append(s))
    FakeHttpClient.calls = []
    FakeHttpClient.response = FakeResponse(
        {
            "model": "test-model",
            "choices": [{"message": {"content": '{"ok": true}'}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 4},
        }
    )
    monkeypatch.setattr(llm_module.httpx, "Client", FakeHttpClient)
    cfg = _cfg("deepseek")
    cfg["model"] = "no-throttle-model"
    client = build_llm_client(cfg, api_key="sk-test")
    client.chat([{"role": "user", "content": "hi"}])
    client.chat([{"role": "user", "content": "hi again"}])
    assert len(FakeHttpClient.calls) == 2
    assert sleeps == []


def test_daily_quota_fails_fast_without_waiting(monkeypatch) -> None:
    llm_module.reset_rate_limit_state()
    sleeps: list[float] = []
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: sleeps.append(s))
    calls: list[str] = []

    class DailyQuotaHttpClient(FakeHttpClient):
        def post(self, url: str, headers: dict[str, str] | None = None, json: dict[str, Any] | None = None) -> FakeResponse:
            calls.append(url)
            return FakeResponse(
                {
                    "error": {
                        "code": 429,
                        "message": "Quota exceeded for requests per day limit exceeded.",
                    }
                },
                status_code=429,
            )

    monkeypatch.setattr(llm_module.httpx, "Client", DailyQuotaHttpClient)
    cfg = _cfg("google")
    cfg["model"] = "daily-quota-model"
    client = build_llm_client(cfg, api_key="gemini-test-key")
    with pytest.raises(LLMError, match="quota journalier"):
        client.chat([{"role": "user", "content": "hi"}])
    assert len(calls) == 1
    assert sleeps == []


def test_rate_limit_exhaustion_raises_clear_error(monkeypatch) -> None:
    llm_module.reset_rate_limit_state()

    class AlwaysRateLimited(FakeHttpClient):
        def post(self, url: str, headers: dict[str, str] | None = None, json: dict[str, Any] | None = None) -> FakeResponse:
            return FakeResponse({"error": {"message": "Quota exceeded ... limit: 15"}}, status_code=429)

    monkeypatch.setattr(llm_module.httpx, "Client", AlwaysRateLimited)
    cfg = _cfg("deepseek")
    cfg["model"] = "rate-limit-exhausted-model"
    client = build_llm_client(cfg, api_key="sk-test")
    client._note_rate_limit = lambda response: 0.0
    with pytest.raises(LLMError, match="limite de débit"):
        client.chat([{"role": "user", "content": "hi"}])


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


def test_resolve_llm_config_merges_role_profile_and_effort() -> None:
    llm_cfg = {
        "provider": "ollama",
        "model": "base-model",
        "base_url": "http://127.0.0.1:11434",
        "temperature": 0.4,
        "num_predict": 2400,
        "num_ctx": 8192,
        "roles": {
            "MJ": {
                "provider": "deepseek",
                "model": "deepseek-chat",
                "base_url": "https://api.deepseek.com/v1",
                "temperature": 0.9,
            },
            "KARIM": {"effort": "low", "num_ctx": 4096},
            "LUCAS": {"max_tokens": 1500},
        },
    }
    base = resolve_llm_config(llm_cfg)
    assert "roles" not in base
    assert base["model"] == "base-model"

    oracle = resolve_llm_config(llm_cfg, "MJ")
    assert oracle["provider"] == "deepseek"
    assert oracle["model"] == "deepseek-chat"
    assert oracle["temperature"] == 0.9
    assert oracle["num_predict"] == 2400

    karim = resolve_llm_config(llm_cfg, "KARIM")
    assert karim["provider"] == "ollama"
    assert karim["num_ctx"] == 4096
    assert karim["num_predict"] == EFFORT_NUM_PREDICT["low"]

    lucas = resolve_llm_config(llm_cfg, "LUCAS")
    assert lucas["num_predict"] == 1500

    assert resolve_llm_config(llm_cfg, "SOPHIE") == base
    assert role_profile(llm_cfg, "MJ") is not None
    assert role_profile(llm_cfg, "SOPHIE") is None


def _make_test_manager(tmp_path: Path, monkeypatch, llm_extra: dict[str, Any] | None = None) -> tuple[SimulationManager, Path]:
    monkeypatch.setenv("FAB_SIM_KEY_STORE_DIR", str(tmp_path / "user-secrets"))
    for name in ("FAB_SIM_API_KEY_OPENAI", "OPENAI_API_KEY", "FAB_SIM_API_KEY_GOOGLE", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    for attr, value in {
        "PROJECT_ROOT": tmp_path,
        "BENCHMARKS_DIR": tmp_path / "benchmarks",
        "BENCHMARK_LATEST_PATH": tmp_path / "benchmarks" / "latest.json",
        "HISTORY_PATH": tmp_path / "protocol_history.json",
        "MARATHON_ANALYSIS_PATH": tmp_path / "analyse_comparative.md",
        "MARATHON_SUMMARY_PATH": tmp_path / "marathon_last.json",
        "MARATHON_REPORTS_DIR": tmp_path / "rapports",
    }.items():
        monkeypatch.setattr(manager_module, attr, value)
    llm = {
        "provider": "ollama", "model": "mock-local", "base_url": "http://127.0.0.1:11434",
        "temperature": 0.1, "max_retries": 1, "num_predict": 500, "num_ctx": 2048, "think": False,
    }
    llm.update(llm_extra or {})
    config = {
        "simulation": {
            "protocol": "linear", "max_turns": 2, "event_probability": 0.0, "auto_delay_seconds": 0.0,
            "random_seed": 42,
            "hybrid": {"windows": [4, 5, 6], "max_signals_per_turn": 3, "max_signals_per_window": 1, "max_signals_per_agent_turn": 1},
            "event_driven": {"max_activations": 6, "max_calls_per_agent": 1, "mj_intervient": False, "mj_interval": 3, "mj_max_interventions": 0, "des": {"day_start_hour": 8, "day_length_minutes": 600, "initial_spacing_minutes": 10, "direct_message_delay_minutes": 5, "broadcast_message_delay_minutes": 10, "mj_regie_times_minutes": []}},
            "promo": {"enabled": False, "turns": [], "item_code": "ACIER", "discount_pct": 25, "max_units": 40},
        },
        "llm": llm,
        "web": {"host": "127.0.0.1", "port": 8000},
        "marathon": {"turns_per_mode": 1, "order": ["linear", "hybrid", "event_driven"], "pause_between_modes_seconds": 0.0},
        "benchmark": {"turns_per_run": 1, "seeds": [42], "protocols": ["linear", "hybrid", "event_driven"], "balanced_order": True, "mj_intervient": False, "pause_between_runs_seconds": 0.0},
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return SimulationManager(config_path=config_path, db_path=tmp_path / "main.db"), config_path


def test_manager_adds_provider_profile_and_keeps_it_without_reset(tmp_path: Path, monkeypatch) -> None:
    mgr, config_path = _make_test_manager(tmp_path, monkeypatch)
    sim_before = mgr.sim
    initial = mgr.get_settings_public()
    assert [p["provider"] for p in initial["llm"]["profiles"]] == ["ollama"]

    with pytest.raises(ValueError, match="Clé API requise"):
        mgr.save_provider_settings({
            "provider": "google", "model": "gemini-2.5-flash",
            "base_url": "https://generativelanguage.googleapis.com/v1beta",
        })

    settings = mgr.save_provider_settings({
        "provider": "google", "model": "gemini-2.5-flash",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "api_key": "gemini-secret-xyz", "temperature": 0.3,
        "num_predict": 4096, "num_ctx": 16384, "effort": "high",
    })
    profiles = {p["provider"]: p for p in settings["llm"]["profiles"]}
    assert set(profiles) == {"ollama", "google"}
    assert profiles["google"]["model"] == "gemini-2.5-flash"
    assert profiles["google"]["key_stored"] is True
    assert profiles["google"]["num_predict"] == 4096
    assert profiles["google"]["effort"] == "high"
    assert mgr.sim is sim_before
    assert mgr._config["llm"]["provider"] == "ollama"
    written = config_path.read_text(encoding="utf-8")
    assert "gemini-secret-xyz" not in written
    assert "gemini-2.5-flash" in written
    assert "google" in yaml.safe_load(written)["llm"]["providers"]

    snapshot = mgr.save_settings({
        "provider": "google", "model": "gemini-2.5-flash",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "temperature": 0.3, "num_predict": 4096, "num_ctx": 16384, "effort": "high",
        "protocol": "linear", "max_turns": 2,
        "roles": {role: None for role in ("DIRECTEUR", "COMPTABLE", "VENDEUR", "KARIM", "LUCAS", "SOPHIE", "MJ")},
    })
    assert snapshot["config"]["provider"] == "google"
    assert snapshot["config"]["model"] == "gemini-2.5-flash"
    assert snapshot["config"]["roles"]["DIRECTEUR"]["provider"] == "google"
    assert snapshot["config"]["roles"]["MJ"]["provider"] == "google"
    saved = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert set(saved["llm"]["providers"]) == {"ollama", "google"}
    assert "gemini-secret-xyz" not in json.dumps(mgr.get_settings_public())


def test_manager_deletes_provider_profile_and_blocks_if_used(tmp_path: Path, monkeypatch) -> None:
    mgr, config_path = _make_test_manager(tmp_path, monkeypatch)
    mgr.save_provider_settings({
        "provider": "google", "model": "gemini-2.5-flash",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "api_key": "gemini-secret-xyz",
    })
    settings = mgr.delete_provider_settings("google")
    assert "google" not in [p["provider"] for p in settings["llm"]["profiles"]]
    saved = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert "google" not in (saved["llm"].get("providers") or {})

    mgr.save_provider_settings({
        "provider": "google", "model": "gemini-2.5-flash",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
    })
    base_payload = {
        "provider": "ollama", "model": "mock-local", "base_url": "http://127.0.0.1:11434",
        "temperature": 0.1, "protocol": "linear", "max_turns": 2,
    }
    mgr.save_settings({
        **base_payload,
        "roles": {"MJ": {
            "provider": "google", "model": "gemini-2.5-flash",
            "base_url": "https://generativelanguage.googleapis.com/v1beta",
        }},
    })
    with pytest.raises(ValueError, match="utilisé par"):
        mgr.delete_provider_settings("google")

    mgr.save_settings({
        "provider": "google", "model": "gemini-2.5-flash",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "protocol": "linear", "max_turns": 2,
        "roles": {role: None for role in ("DIRECTEUR", "COMPTABLE", "VENDEUR", "KARIM", "LUCAS", "SOPHIE", "MJ")},
    })
    with pytest.raises(ValueError, match="global"):
        mgr.delete_provider_settings("google")


def test_manager_saves_role_wiring_to_config_and_builds_per_role_clients(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FAB_SIM_KEY_STORE_DIR", str(tmp_path / "user-secrets"))
    for name in ("FAB_SIM_API_KEY_OPENAI", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    for attr, value in {
        "PROJECT_ROOT": tmp_path,
        "BENCHMARKS_DIR": tmp_path / "benchmarks",
        "BENCHMARK_LATEST_PATH": tmp_path / "benchmarks" / "latest.json",
        "HISTORY_PATH": tmp_path / "protocol_history.json",
        "MARATHON_ANALYSIS_PATH": tmp_path / "analyse_comparative.md",
        "MARATHON_SUMMARY_PATH": tmp_path / "marathon_last.json",
        "MARATHON_REPORTS_DIR": tmp_path / "rapports",
    }.items():
        monkeypatch.setattr(manager_module, attr, value)
    config = {
        "simulation": {
            "protocol": "linear", "max_turns": 2, "event_probability": 0.0, "auto_delay_seconds": 0.0,
            "random_seed": 42,
            "hybrid": {"windows": [4, 5, 6], "max_signals_per_turn": 3, "max_signals_per_window": 1, "max_signals_per_agent_turn": 1},
            "event_driven": {"max_activations": 6, "max_calls_per_agent": 1, "mj_intervient": False, "mj_interval": 3, "mj_max_interventions": 0, "des": {"day_start_hour": 8, "day_length_minutes": 600, "initial_spacing_minutes": 10, "direct_message_delay_minutes": 5, "broadcast_message_delay_minutes": 10, "mj_regie_times_minutes": []}},
            "promo": {"enabled": False, "turns": [], "item_code": "ACIER", "discount_pct": 25, "max_units": 40},
        },
        "llm": {"provider": "ollama", "model": "mock-local", "base_url": "http://127.0.0.1:11434", "temperature": 0.1, "max_retries": 1, "num_predict": 500, "num_ctx": 2048, "think": False},
        "web": {"host": "127.0.0.1", "port": 8000},
        "marathon": {"turns_per_mode": 1, "order": ["linear", "hybrid", "event_driven"], "pause_between_modes_seconds": 0.0},
        "benchmark": {"turns_per_run": 1, "seeds": [42], "protocols": ["linear", "hybrid", "event_driven"], "balanced_order": True, "mj_intervient": False, "pause_between_runs_seconds": 0.0},
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8")
    mgr = SimulationManager(config_path=config_path, db_path=tmp_path / "main.db")

    base_payload = {
        "provider": "ollama", "model": "mock-local", "base_url": "http://127.0.0.1:11434",
        "temperature": 0.1, "protocol": "linear", "max_turns": 2,
    }
    with pytest.raises(ValueError, match="Clé API requise"):
        mgr.save_settings({
            **base_payload,
            "roles": {"MJ": {"provider": "openai", "model": "gpt-role", "base_url": "https://api.openai.com/v1"}},
        })

    snapshot = mgr.save_settings({
        **base_payload,
        "api_keys": {"openai": "sk-role-secret"},
        "roles": {
            "MJ": {
                "provider": "openai", "model": "gpt-role", "base_url": "https://api.openai.com/v1",
                "temperature": 0.0, "num_predict": 3000, "effort": "high",
            },
            "KARIM": {"provider": ""},
            "DIRECTEUR": None,
        },
    })
    assert snapshot["config"]["roles"]["MJ"]["provider"] == "openai"
    assert snapshot["config"]["roles"]["MJ"]["model"] == "gpt-role"
    assert snapshot["config"]["roles"]["KARIM"]["provider"] == "ollama"
    assert snapshot["config"]["roles"]["KARIM"]["model"] == "mock-local"
    assert mgr.sim.clients["MJ"].provider == "openai"
    assert mgr.sim.clients["MJ"].model == "gpt-role"
    assert mgr.sim.clients["KARIM"].provider == "ollama"
    assert mgr.sim.clients["KARIM"].model == "mock-local"

    written = config_path.read_text(encoding="utf-8")
    assert "sk-role-secret" not in written
    saved = yaml.safe_load(written)
    assert saved["llm"]["roles"]["MJ"]["provider"] == "openai"
    assert "KARIM" not in saved["llm"]["roles"]

    public = mgr.get_settings_public()
    assert public["llm"]["roles"]["MJ"]["configured"] is True
    assert public["llm"]["roles"]["MJ"]["provider"] == "openai"
    assert public["llm"]["roles"]["MJ"]["effort"] == "high"
    assert public["llm"]["roles"]["KARIM"]["configured"] is False
    assert public["llm"]["roles"]["KARIM"]["provider"] == "ollama"
    assert public["llm"]["role_order"][0] == "DIRECTEUR"
    assert "sk-role-secret" not in json.dumps(public)
