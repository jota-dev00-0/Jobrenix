from __future__ import annotations

import argparse
import os

from core.config import load_settings
from infra.db import init_db


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-career-agent")
    sub = parser.add_subparsers(dest="command", required=True)
    db_init = sub.add_parser("init-db", help="Initialize database schema")
    db_init.add_argument("--database-url", default=os.getenv("DATABASE_URL"))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "init-db":
        settings = load_settings()
        init_db(args.database_url or settings.database_url)
        print("Database initialized.")
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
