"""Rebuild the fictional fixture schema and seed violations (real, re-runnable).

Usage:
    python scripts/seed_fixtures.py [--dsn CHECKER_DATABASE_URL]

Drops and recreates the mock tables (companies/members/contacts/events/
registrations/orders/order_items/opportunities/opportunity_status_history/
opportunity_followups/allowed_status_transitions), inserts clean base rows
and exactly one deliberate violation per rule. Fictional data only.
"""
from __future__ import annotations

import argparse
import io
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

DROP_SQL = """DROP TABLE IF EXISTS opportunity_followups, opportunity_status_history,
    opportunities, order_items, orders, registrations, events, contacts,
    members, companies, allowed_status_transitions CASCADE"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="seed fictional consistency fixtures")
    parser.add_argument("--dsn", default=None)
    args = parser.parse_args(argv)

    import psycopg
    from tests.fixtures_seed import seed_base_rows, seed_schema, seed_violations

    dsn = args.dsn or os.environ.get("CHECKER_DATABASE_URL")
    if not dsn:
        raise SystemExit("database URL missing: pass --dsn or set CHECKER_DATABASE_URL")

    now = datetime.now(timezone.utc)
    with psycopg.connect(dsn) as conn:
        conn.execute(DROP_SQL)
        seed_schema(conn)
        ids = seed_base_rows(conn, now)
        violations = seed_violations(conn, now, ids)
    print(f"seeded violations: {len(violations)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
