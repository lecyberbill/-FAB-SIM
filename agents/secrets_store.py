from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from .providers import PROVIDERS, get_provider, normalize_provider


def _store_dir() -> Path:
    override = os.environ.get("FAB_SIM_KEY_STORE_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return (Path.home() / ".fab-sim").resolve()


def key_store_file() -> Path:
    return _store_dir() / ".env"


def _harden(path: Path, is_dir: bool = False) -> None:
    try:
        os.chmod(path, 0o700 if is_dir else 0o600)
    except Exception:
        pass
    if os.name == "nt":
        try:
            user = os.environ.get("USERNAME") or os.getlogin()
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.run(
                ["icacls", str(path), "/inheritance:r", "/grant:r", f"{user}:F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                creationflags=flags,
                check=False,
            )
        except Exception:
            pass


def _read_file() -> dict[str, str]:
    path = key_store_file()
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            values[key.strip()] = value
    except Exception:
        return {}
    return values


def _write_file(values: dict[str, str]) -> None:
    directory = _store_dir()
    directory.mkdir(parents=True, exist_ok=True)
    _harden(directory, is_dir=True)
    path = key_store_file()
    payload = "\n".join(f"{key}={values[key]}" for key in sorted(values) if values[key]) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".env.", dir=str(directory))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
        tmp_path = Path(tmp_name)
        _harden(tmp_path, is_dir=False)
        os.replace(tmp_path, path)
        _harden(path, is_dir=False)
    finally:
        try:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
        except Exception:
            pass


def _env_names(provider: str) -> list[str]:
    info = get_provider(provider)
    names: list[str] = []
    for key in ("env_key", "fallback_env"):
        name = info.get(key)
        if name and name not in names:
            names.append(str(name))
    return names


def get_api_key(provider: str) -> str | None:
    normalized = normalize_provider(provider)
    if normalized not in PROVIDERS:
        return None
    names = _env_names(normalized)
    if not names:
        return None
    for name in names:
        value = os.environ.get(name)
        if value and value.strip():
            return value.strip()
    stored = _read_file()
    for name in names:
        value = stored.get(name)
        if value and value.strip():
            return value.strip()
    return None


def save_api_key(provider: str, api_key: str) -> None:
    normalized = normalize_provider(provider)
    info = get_provider(normalized)
    env_key = info.get("env_key")
    if not env_key:
        raise ValueError(f"Le fournisseur {info['label']} n'utilise pas de clé API.")
    key = str(api_key or "").strip()
    if not key:
        raise ValueError("La clé API est vide.")
    if "\n" in key or "\r" in key:
        raise ValueError("La clé API ne doit pas contenir de retour à la ligne.")
    values = _read_file()
    values[str(env_key)] = key
    _write_file(values)


def delete_api_key(provider: str) -> None:
    normalized = normalize_provider(provider)
    info = get_provider(normalized)
    env_key = info.get("env_key")
    if not env_key:
        return
    values = _read_file()
    if str(env_key) in values:
        del values[str(env_key)]
        _write_file(values)


def key_status() -> dict[str, bool]:
    status: dict[str, bool] = {}
    for provider in PROVIDERS:
        status[provider] = bool(get_api_key(provider))
    return status


def key_store_info() -> dict[str, object]:
    path = key_store_file()
    return {
        "path": str(path),
        "directory": str(_store_dir()),
        "exists": path.exists(),
        "permissions": "restreintes au compte courant (meilleur effort)",
        "note": "Les clés sont stockées hors du dépôt, dans le dossier utilisateur. Elles ne sont jamais renvoyées par l'API ni écrites dans config.yaml.",
    }
