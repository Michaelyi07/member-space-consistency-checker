from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

DSN_ENV = "CHECKER_DATABASE_URL"
DSN_DEFAULT = "postgresql://postgres@127.0.0.1:5433/consistency2964"


@pytest.fixture(scope="session")
def seeded_dsn():
    """Rebuild the fictional schema once per test session and seed
    exactly one violation per rule (plus clean base rows)."""
    import psycopg
    from tests.fixtures_seed import seed_base_rows, seed_schema, seed_violations

    dsn = os.environ.get(DSN_ENV, DSN_DEFAULT)
    now = datetime.now(timezone.utc)
    with psycopg.connect(dsn, autocommit=False) as conn:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS opportunity_followups, opportunity_status_history,"
                    " opportunities, order_items, orders, registrations, events, contacts,"
                    " members, companies, allowed_status_transitions CASCADE")
        seed_schema(conn)
        ids = seed_base_rows(conn, now)
        seed_violations(conn, now, ids)
    return dsn
