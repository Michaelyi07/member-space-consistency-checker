"""Fictional fixture schema and seeded violations.

The schema mirrors the platform conventions (id UUID, org_id, site_id,
created_at, created_by, updated_at, deleted_at soft delete; money as integer
cents). Every rule gets at least one deliberate violation row so the test
suite proves each rule actually detects its error class.

This module is test/fixture infrastructure only; the checker itself never
writes.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS companies (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    company_id UUID,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS contacts (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    company_id UUID NOT NULL,
    name TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS events (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    title TEXT NOT NULL,
    starts_at TIMESTAMPTZ,
    ends_at TIMESTAMPTZ,
    capacity INTEGER,
    registration_count INTEGER NOT NULL DEFAULT 0,
    waitlist_count INTEGER NOT NULL DEFAULT 0,
    remaining_slots INTEGER NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'CNY'
);
CREATE TABLE IF NOT EXISTS registrations (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    event_id UUID NOT NULL,
    member_id UUID NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    event_id UUID,
    total_cents BIGINT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'CNY'
);
CREATE TABLE IF NOT EXISTS order_items (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    order_id UUID NOT NULL,
    amount_cents BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS opportunities (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    company_id UUID,
    status TEXT NOT NULL,
    closed_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS opportunity_status_history (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    opportunity_id UUID NOT NULL,
    from_status TEXT NOT NULL,
    to_status TEXT NOT NULL,
    changed_at TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS opportunity_followups (
    id UUID PRIMARY KEY,
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    created_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ,
    opportunity_id UUID NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    followed_at TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS allowed_status_transitions (
    from_status TEXT NOT NULL,
    to_status TEXT NOT NULL,
    PRIMARY KEY (from_status, to_status)
);
"""


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


def _base(now: datetime) -> dict:
    return {
        "org_id": _uuid(), "site_id": _uuid(),
        "created_at": now - timedelta(days=1),
        "created_by": _uuid(),
        "updated_at": now,
    }


def seed_schema(conn) -> None:
    conn.execute(SCHEMA_SQL)


def seed_base_rows(conn, now: datetime) -> dict:
    """Clean rows that satisfy every rule, plus lookup rows used by fixtures."""
    cur = conn.cursor()
    company = _uuid()
    member = _uuid()
    event = _uuid()
    cur.execute(
        "INSERT INTO companies (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, name)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s)",
        (company, *_base(now).values(), "company-ok"))
    cur.execute(
        "INSERT INTO members (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, company_id, name)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s)",
        (member, *_base(now).values(), company, "member-ok"))
    cur.execute(
        "INSERT INTO events (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
        " title, starts_at, ends_at, capacity, registration_count, waitlist_count, remaining_slots, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)",
        (event, *_base(now).values(), "event-ok",
         now + timedelta(days=7), now + timedelta(days=8),
         10, 0, 0, 10, "CNY"))
    cur.execute(
        "INSERT INTO allowed_status_transitions (from_status, to_status) VALUES"
        " ('new','contacted'),('contacted','proposal'),('proposal','won'),('proposal','lost')")
    conn.commit()
    return {"company": company, "member": member, "event": event}


def seed_violations(conn, now: datetime, ids: dict) -> dict:
    """Insert exactly one deliberate violation per rule (fictional data)."""
    cur = conn.cursor()
    out: dict[str, str] = {}

    vid = _uuid()  # amount_nonnegative_int: negative master amount
    cur.execute(
        "INSERT INTO orders (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, event_id, total_cents, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s)",
        (vid, *_base(now).values(), ids["event"], -500, "CNY"))
    out["amount_nonnegative_int"] = vid

    vid = _uuid()  # line_sum_matches_master: items sum != master
    order = _uuid()
    cur.execute(
        "INSERT INTO orders (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, event_id, total_cents, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s)",
        (order, *_base(now).values(), ids["event"], 10000, "CNY"))
    cur.execute(
        "INSERT INTO order_items (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, order_id, amount_cents)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s)",
        (_uuid(), *_base(now).values(), order, 7000))
    out["line_sum_matches_master"] = order

    vid = _uuid()  # currency_allowed: unagreed currency
    cur.execute(
        "INSERT INTO orders (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, event_id, total_cents, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s)",
        (vid, *_base(now).values(), ids["event"], 100, "EUR"))
    out["currency_allowed"] = vid

    vid = _uuid()  # registration_count_matches: counter says 3, real rows 0
    ev = _uuid()
    cur.execute(
        "INSERT INTO events (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
        " title, starts_at, ends_at, capacity, registration_count, waitlist_count, remaining_slots, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)",
        (ev, *_base(now).values(), "event-bad-count",
         now + timedelta(days=7), now + timedelta(days=8),
         10, 3, 0, 7, "CNY"))
    out["registration_count_matches"] = ev

    vid = _uuid()  # waitlist_count_matches: counter says 1, real rows 0
    ev = _uuid()
    cur.execute(
        "INSERT INTO events (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
        " title, starts_at, ends_at, capacity, registration_count, waitlist_count, remaining_slots, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)",
        (ev, *_base(now).values(), "event-bad-waitlist",
         now + timedelta(days=7), now + timedelta(days=8),
         10, 0, 1, 9, "CNY"))
    out["waitlist_count_matches"] = ev

    vid = _uuid()  # remaining_slots_nonnegative
    ev = _uuid()
    cur.execute(
        "INSERT INTO events (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
        " title, starts_at, ends_at, capacity, registration_count, waitlist_count, remaining_slots, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)",
        (ev, *_base(now).values(), "event-negative-slots",
         now + timedelta(days=7), now + timedelta(days=8),
         5, 0, 0, -1, "CNY"))
    out["remaining_slots_nonnegative"] = ev

    vid = _uuid()  # opportunity_status_allowed
    opp = _uuid()
    cur.execute(
        "INSERT INTO opportunities (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, company_id, status, closed_at)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,NULL)",
        (opp, *_base(now).values(), ids["company"], "frozen"))
    out["opportunity_status_allowed"] = opp

    vid = _uuid()  # transition_allowed: new->won not allowed
    hist = _uuid()
    cur.execute(
        "INSERT INTO opportunity_status_history (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
        " opportunity_id, from_status, to_status, changed_at)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s)",
        (hist, *_base(now).values(), opp, "new", "won", now))
    out["transition_allowed"] = hist

    vid = _uuid()  # no_followup_after_close
    fu = _uuid()
    closed_opp = _uuid()
    cur.execute(
        "INSERT INTO opportunities (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, company_id, status, closed_at)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s)",
        (closed_opp, *_base(now).values(), ids["company"], "won", now))
    cur.execute(
        "INSERT INTO opportunity_followups (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
        " opportunity_id, note, followed_at)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s)",
        (fu, *_base(now).values(), closed_opp, "post-close follow-up", now + timedelta(days=3)))
    out["no_followup_after_close"] = fu

    vid = _uuid()  # registration_refs_exist: dangling member on a dedicated event
    reg = _uuid()
    ref_ev = _uuid()  # dedicated, otherwise-clean event so no other rule cascades
    cur.execute(
        "INSERT INTO events (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
        " title, starts_at, ends_at, capacity, registration_count, waitlist_count, remaining_slots, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)",
        (ref_ev, *_base(now).values(), "event-refs-fixture",
         now + timedelta(days=7), now + timedelta(days=8),
         10, 1, 0, 9, "CNY"))  # counter matches its 1 registered row (no cascade)
    cur.execute(
        "INSERT INTO registrations (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, event_id, member_id, status)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s)",
        (reg, *_base(now).values(), ref_ev, _uuid(), "registered"))
    out["registration_refs_exist"] = reg

    vid = _uuid()  # opportunity_company_exists: dangling company
    opp2 = _uuid()
    cur.execute(
        "INSERT INTO opportunities (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, company_id, status, closed_at)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,NULL)",
        (opp2, *_base(now).values(), _uuid(), "new"))
    out["opportunity_company_exists"] = opp2

    vid = _uuid()  # soft_deleted_contact_not_active rule: active contact of deleted company
    dead_company = _uuid()
    contact = _uuid()
    cur.execute(
        "INSERT INTO companies (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, name)"
        " VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        (dead_company, *_base(now).values(), now - timedelta(hours=1), "company-deleted"))
    cur.execute(
        "INSERT INTO contacts (id, org_id, site_id, created_at, created_by, updated_at, deleted_at, company_id, name, is_active)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s)",
        (contact, *_base(now).values(), dead_company, "contact-active", True))
    out["soft_deleted_contact_not_active"] = contact

    vid = _uuid()  # created_before_updated_and_event_window: ends before starts
    ev = _uuid()
    cur.execute(
        "INSERT INTO events (id, org_id, site_id, created_at, created_by, updated_at, deleted_at,"
        " title, starts_at, ends_at, capacity, registration_count, waitlist_count, remaining_slots, currency)"
        " VALUES (%s,%s,%s,%s,%s,%s,NULL,%s,%s,%s,%s,%s,%s,%s,%s)",
        (ev, *_base(now).values(), "event-inverted-window",
         now + timedelta(days=8), now + timedelta(days=7),
         10, 0, 0, 10, "CNY"))
    out["created_before_updated_and_event_window"] = ev

    conn.commit()
    return out
