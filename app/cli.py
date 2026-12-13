"""Console entry point.

``careertwin`` starts the API with the project's configured logging. Reload mode
uses an import string because Uvicorn's reloader needs to re-import the app in a
fresh process.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

import uvicorn

from app.config import get_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="careertwin",
        description="Run the CareerTwin AI API server.",
    )
    parser.add_argument("--host", default=None, help="Bind address (default: settings.host).")
    parser.add_argument("--port", type=int, default=None, help="Port (default: settings.port).")
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Reload on source changes (development only).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of worker processes (ignored with --reload).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    host = args.host or settings.host
    port = args.port or settings.port

    if args.reload:
        uvicorn.run(
            "app.main:app",
            host=host,
            port=port,
            reload=True,
            log_config=None,
        )
        return

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        workers=max(1, args.workers),
        log_config=None,
    )


if __name__ == "__main__":  # pragma: no cover - manual entry point
    main()


__all__ = ["build_parser", "main"]
