from __future__ import annotations

import asyncio
import json
import re
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from web.manager import SimulationManager

STATIC_DIR = Path(__file__).resolve().parent / "static"

manager = SimulationManager()


def create_app() -> FastAPI:
    app = FastAPI(title="FAB-SIM", version="1.0.0", docs_url="/api/docs", redoc_url=None)
    static_dir = STATIC_DIR
    static_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/", include_in_schema=False)
    async def index() -> Response:
        html = (static_dir / "index.html").read_text(encoding="utf-8")
        mtimes = []
        for asset in ("app.js", "styles.css"):
            asset_path = static_dir / asset
            if asset_path.exists():
                mtimes.append(int(asset_path.stat().st_mtime))
        version = str(max(mtimes)) if mtimes else str(int(time.time()))
        html = re.sub(r"\?v=\d+", f"?v={version}", html)
        return Response(
            content=html,
            media_type="text/html; charset=utf-8",
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
        )

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon() -> Response:
        icon = static_dir / "favicon.svg"
        if icon.exists():
            return FileResponse(icon, media_type="image/svg+xml")
        return Response(status_code=204)

    @app.get("/api/state")
    async def api_state() -> JSONResponse:
        return JSONResponse(manager.get_snapshot())

    @app.get("/api/health")
    async def api_health(force: bool = True) -> JSONResponse:
        health = await run_in_threadpool(manager.check_health, force)
        return JSONResponse(health)

    @app.get("/api/settings")
    async def api_settings_get() -> JSONResponse:
        return JSONResponse(manager.get_settings_public())

    @app.post("/api/settings/test")
    async def api_settings_test(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            inline_profile = body.get("profile") if isinstance(body.get("profile"), dict) else None
            health = await run_in_threadpool(
                manager.test_provider_settings,
                body.get("provider"),
                body.get("model"),
                body.get("base_url"),
                body.get("api_key"),
                inline_profile,
                body.get("role"),
            )
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse({"ok": True, "health": health})

    @app.post("/api/settings")
    async def api_settings_save(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            snapshot = manager.save_settings(body)
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse({"ok": True, "snapshot": snapshot, "settings": manager.get_settings_public()})

    @app.post("/api/models/apply")
    async def api_models_apply(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            snapshot = manager.apply_model_settings(body)
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse({"ok": True, "snapshot": snapshot, "settings": manager.get_settings_public()})

    @app.post("/api/providers/delete")
    async def api_providers_delete(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            settings = manager.delete_provider_settings(body.get("provider"))
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse({"ok": True, "settings": settings})

    @app.post("/api/providers")
    async def api_providers_save(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            settings = manager.save_provider_settings(body)
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse({"ok": True, "settings": settings})

    @app.post("/api/run/start")
    async def api_run_start(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            result = manager.start_auto(body.get("delay_seconds"))
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        return JSONResponse(result)

    @app.post("/api/run/step")
    async def api_run_step() -> JSONResponse:
        try:
            result = manager.start_single()
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        return JSONResponse(result)

    @app.post("/api/run/pause")
    async def api_run_pause() -> JSONResponse:
        return JSONResponse(manager.pause())

    @app.post("/api/reset")
    async def api_reset(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            snapshot = manager.reset(body or None)
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse({"ok": True, "snapshot": snapshot})

    @app.get("/api/history")
    async def api_history() -> JSONResponse:
        return JSONResponse({"runs": manager.get_history(), "marathon": manager.get_marathon_public()})

    @app.get("/api/marathon/status")
    async def api_marathon_status() -> JSONResponse:
        return JSONResponse(manager.get_marathon_public())

    @app.post("/api/marathon/start")
    async def api_marathon_start(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            result = manager.start_marathon(
                turns_per_mode=body.get("turns_per_mode"),
                mj_intervient=body.get("mj_intervient"),
                order=body.get("order"),
                delay_seconds=body.get("delay_seconds"),
            )
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse(result)

    @app.post("/api/marathon/resume")
    async def api_marathon_resume(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            result = manager.resume_marathon(delay_seconds=body.get("delay_seconds"))
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse(result)

    @app.get("/api/benchmark/status")
    async def api_benchmark_status() -> JSONResponse:
        return JSONResponse(manager.get_benchmark_public())

    @app.get("/api/benchmark/aggregate")
    async def api_benchmark_aggregate() -> JSONResponse:
        aggregate = manager.get_benchmark_aggregate()
        if aggregate is None:
            return JSONResponse({"ok": False, "error": "Aucun agrégat de benchmark disponible."}, status_code=404)
        return JSONResponse(aggregate)

    @app.post("/api/benchmark/start")
    async def api_benchmark_start(request: Request) -> JSONResponse:
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
        except Exception:
            body = {}
        try:
            result = manager.start_benchmark(
                turns_per_run=body.get("turns_per_run"),
                seeds=body.get("seeds"),
                protocols=body.get("protocols"),
                balanced_order=body.get("balanced_order"),
                mj_intervient=body.get("mj_intervient"),
                delay_seconds=body.get("delay_seconds"),
            )
        except ValueError as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=400)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, status_code=500)
        return JSONResponse(result)

    @app.get("/api/benchmark/analysis")
    async def api_benchmark_analysis(download: bool = False) -> Response:
        markdown = manager.get_benchmark_analysis()
        if markdown is None:
            return JSONResponse({"ok": False, "error": "Aucune analyse de benchmark disponible."}, status_code=404)
        headers = {"Cache-Control": "no-store"}
        if download:
            headers["Content-Disposition"] = 'attachment; filename="benchmark_analysis.md"'
        return PlainTextResponse(markdown, media_type="text/markdown; charset=utf-8", headers=headers)

    @app.get("/api/benchmark/technical-report")
    async def api_benchmark_technical_report(download: bool = False) -> Response:
        markdown = manager.get_benchmark_technical_report()
        if markdown is None:
            return JSONResponse({"ok": False, "error": "Aucun rapport technique de benchmark disponible."}, status_code=404)
        headers = {"Cache-Control": "no-store"}
        if download:
            headers["Content-Disposition"] = 'attachment; filename="technical_report.md"'
        return PlainTextResponse(markdown, media_type="text/markdown; charset=utf-8", headers=headers)

    @app.get("/api/marathon/analysis")
    async def api_marathon_analysis(download: bool = False) -> Response:
        markdown = manager.get_marathon_analysis()
        if markdown is None:
            return JSONResponse({"ok": False, "error": "Aucune analyse comparative disponible."}, status_code=404)
        headers = {"Cache-Control": "no-store"}
        if download:
            headers["Content-Disposition"] = 'attachment; filename="analyse_comparative.md"'
        return PlainTextResponse(markdown, media_type="text/markdown; charset=utf-8", headers=headers)

    @app.get("/api/report")
    async def api_report(download: bool = False) -> Response:
        try:
            markdown = await run_in_threadpool(manager.get_report)
        except Exception as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=500)
        headers = {"Cache-Control": "no-store"}
        if download:
            headers["Content-Disposition"] = f'attachment; filename="{manager.get_report_filename()}"'
        return PlainTextResponse(markdown, media_type="text/markdown; charset=utf-8", headers=headers)

    @app.get("/api/events")
    async def api_events(request: Request) -> StreamingResponse:
        loop = asyncio.get_running_loop()
        manager.set_loop(loop)
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=200)
        manager.subscribe(queue)

        async def event_stream():
            try:
                hello = {"seq": 0, "type": "connected", "payload": {}, "ts": time.time()}
                yield f"data: {json.dumps(hello)}\n\n"
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        event = await asyncio.wait_for(queue.get(), timeout=12.0)
                    except asyncio.TimeoutError:
                        yield ": ping\n\n"
                        continue
                    yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            except asyncio.CancelledError:
                raise
            finally:
                manager.unsubscribe(queue)

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache, no-transform",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    return app


app = create_app()
