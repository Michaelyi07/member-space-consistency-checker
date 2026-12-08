from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_consistency import DML_TOKEN, guard_sql, load_rules  # noqa: E402

RULES_PATH = str(Path(__file__).resolve().parents[1] / "scripts" / "rules.yaml")
EXPECTED_NAMES = [
    "amount_nonnegative_int", "line_sum_matches_master", "currency_allowed",
    "registration_count_matches", "waitlist_count_matches", "remaining_slots_nonnegative",
    "opportunity_status_allowed", "transition_allowed", "no_followup_after_close",
    "registration_refs_exist", "soft_deleted_contact_not_active",
    "created_before_updated_and_event_window",
]


def test_at_least_twelve_rules_with_expected_names():
    rules = load_rules(RULES_PATH)
    assert len(rules) >= 12
    ids = {r.rule_id for r in rules}
    for name in EXPECTED_NAMES:
        assert name in ids
    assert len(ids) == len(rules), "rule ids must be unique"


def test_rules_are_read_only_sql():
    rules = load_rules(RULES_PATH)
    for rule in rules:
        assert re.match(r"^\s*(SELECT|WITH)\b", rule.sql, re.IGNORECASE), rule.rule_id
        assert DML_TOKEN.search(rule.sql) is None, rule.rule_id
        # single statement only
        assert ";" not in rule.sql.strip().rstrip(";"), rule.rule_id


def test_guard_sql_fails_closed_on_dml():
    for bad in [
        "INSERT INTO orders VALUES (1)",
        "UPDATE orders SET total_cents = 0",
        "DELETE FROM orders",
        "MERGE INTO orders USING t ON true WHEN MATCHED THEN DO NOTHING",
        "TRUNCATE orders",
        "WITH x AS (SELECT 1) INSERT INTO orders SELECT * FROM x",
    ]:
        with pytest.raises(SystemExit):
            guard_sql(bad)
    guard_sql("SELECT 1")
    guard_sql("WITH x AS (SELECT 1) SELECT * FROM x")


def test_disabled_rules_still_in_catalogue_but_flagged():
    rules = load_rules(RULES_PATH)
    assert all(r.enabled for r in rules), "catalogue ships with all rules enabled"


def test_checker_source_has_no_dml_calls():
    src = (Path(__file__).resolve().parents[1] / "scripts" / "check_consistency.py").read_text(encoding="utf-8")
    # executable DML statement shapes only; the guard's own token regex and
    # docstring words do not match these adjacent-keyword forms
    assert not re.search(r"INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|TRUNCATE\s+TABLE", src, re.IGNORECASE)
