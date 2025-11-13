"""Entry point for running uv run facilitator."""

from __future__ import annotations

import uvicorn

from .server import create_app
from .settings import Settings


def main() -> None:
    settings = Settings()
    app = create_app(settings)
    uvicorn.run(app, host=settings.app_host, port=settings.app_port, log_level="info")


if __name__ == "__main__":
    main()
