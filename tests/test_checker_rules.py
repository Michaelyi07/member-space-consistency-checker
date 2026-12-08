from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_consistency import load_rules, run_rules  # noqa: E402

RULES_PATH = str(Path(__file__).resolve().parents[1] / "scripts" / "rules.yaml")
# seeded_dsn comes from tests/conftest.py (session-scoped schema rebuild)


def test_every_rule_detects_its_seeded_violation(seeded_dsn):
    rules = load_rules(RULES_PATH)
    results, _ = run_rules(seeded_dsn, rules)
    assert len(results) >= 12
    for res in results:
        assert res.violation_count >= 1, f"rule {res.rule_id} must detect >=1 seeded violation"
        assert res.error is None


def test_report_preview_caps_at_twenty_ascending(seeded_dsn):
    import psycopg
    import uuid as uuid_mod
    from datetime import timedelta

    now = datetime.now(timezone.utc)
    rules = load_rules(RULES_PATH)
    # seed 25 violations for remaining_slots_nonnegative
    with psycopg.connect(seeded_dsn, autocommit=True) as conn:
        for _ in range(25):
            conn.execute(
                "INSERT INTO events (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
                " title, starts_at, ends_at, capacity, registration_count, waitlist_count, remaining_slots, currency)"
                " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)",
                (uuid_mod.uuid4(), uuid_mod.uuid4(), uuid_mod.uuid4(),
                 now - timedelta(days=1), uuid_mod.uuid4(), now,
                 "event-neg-25", now + timedelta(days=7), now + timedelta(days=8),
                 1, 0, 0, -5, "CNY"))
    results, _ = run_rules(seeded_dsn, rules)
    res = next(r for r in results if r.rule_id == "remaining_slots_nonnegative")
    assert res.violation_count == 26  # 25 new + 1 from the per-rule fixture
    assert len(res.ids_preview) == 20
    assert res.ids_preview == sorted(res.ids_preview)
    assert len(set(res.ids_preview)) == 20


def test_soft_deleted_rows_excluded_from_counts(seeded_dsn):
    """registration_count_matches must not count soft-deleted registrations."""
    import psycopg
    import uuid as uuid_mod
    from datetime import timedelta

    now = datetime.now(timezone.utc)
    rules = load_rules(RULES_PATH)
    with psycopg.connect(seeded_dsn, autocommit=True) as conn:
        row = conn.execute(
            "SELECT id, registration_count FROM events WHERE title = 'event-ok'").fetchone()
        ev = row[0]
        # a soft-deleted registered row must NOT satisfy the counter mismatch
        conn.execute(
            "INSERT INTO registrations (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
            " event_id, member_id, status)"
            " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,"
            " (SELECT id FROM members WHERE name = 'member-ok'), 'registered')",
            (uuid_mod.uuid4(), uuid_mod.uuid4(), uuid_mod.uuid4(),
             now - timedelta(days=1), uuid_mod.uuid4(), now,
             now - timedelta(hours=2), ev))
        # recompute events.registration_count from valid rows only
        conn.execute(
            "UPDATE events SET registration_count = sub.c FROM"
            " (SELECT COUNT(*) AS c FROM registrations r WHERE r.event_id = %s"
            "  AND r.status = 'registered' AND r.deleted_at IS NULL) sub"
            " WHERE events.id = %s", (ev, ev))
    results, _ = run_rules(seeded_dsn, rules)
    res = next(r for r in results if r.rule_id == "registration_count_matches")
    # the original bad-count event is still flagged, but event-ok must be clean
    ids = res.ids_preview
    with psycopg.connect(seeded_dsn, autocommit=True) as conn:
        ok_id = str(conn.execute(
            "SELECT id FROM events WHERE title = 'event-ok'").fetchone()[0])
    assert ok_id not in ids
