"""HTTP server that exposes the Slack request handler."""

from __future__ import annotations

from fastapi import FastAPI, Request

from .settings import Settings
from .slack_app import build_request_handler, build_slack_app


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    slack_app, _brain = build_slack_app(settings)
    handler = build_request_handler(slack_app)

    app = FastAPI(title="Slack Facilitator", version="1.0.0")

    @app.get("/healthz")
    async def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(settings.slack_endpoint)
    async def slack_events(request: Request):
        return await handler.handle(request)

    return app


__all__ = ["create_app"]
