from __future__ import annotations

import argparse
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn
import yaml

ROOT = Path(__file__).resolve().parent


def load_web_config() -> dict:
    path = ROOT / "config.yaml"
    if not path.exists():
        return {}
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def main() -> None:
    config = load_web_config()
    web_cfg = config.get("web", {}) or {}
    parser = argparse.ArgumentParser(description="FAB-SIM — simulateur de gouvernance multi-agent")
    parser.add_argument("--host", default=str(web_cfg.get("host", "127.0.0.1")), help="Adresse d'écoute du serveur web")
    parser.add_argument("--port", type=int, default=int(web_cfg.get("port", 8000)), help="Port du serveur web")
    parser.add_argument("--no-browser", action="store_true", help="Ne pas ouvrir automatiquement le navigateur")
    parser.add_argument("--log-level", default="info", help="Niveau de log uvicorn (info, warning, error)")
    args = parser.parse_args()

    url_host = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    url = f"http://{url_host}:{args.port}"
    if not args.no_browser:
        def _open() -> None:
            time.sleep(1.4)
            try:
                webbrowser.open(url)
            except Exception:
                pass

        threading.Thread(target=_open, daemon=True).start()

    print(f"FAB-SIM démarre sur {url}")
    uvicorn.run(
        "web.app:app",
        host=args.host,
        port=args.port,
        log_level=args.log_level,
        access_log=False,
    )


if __name__ == "__main__":
    main()
