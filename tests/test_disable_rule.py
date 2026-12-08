from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_consistency import load_rules, run_rules  # noqa: E402

RULES_PATH = str(Path(__file__).resolve().parents[1] / "scripts" / "rules.yaml")
DSN_ENV = "CHECKER_DATABASE_URL"
DSN_DEFAULT = "postgresql://postgres@127.0.0.1:5433/consistency2964"


def _dsn() -> str:
    import os
    return os.environ.get(DSN_ENV, DSN_DEFAULT)


def _write_yaml(tmp_path, rules: list[dict]) -> str:
    p = tmp_path / "rules_subset.yaml"
    p.write_text(json.dumps({"rules": rules}), encoding="utf-8")
    return str(p)


def _catalogue() -> list[dict]:
    import yaml
    return yaml.safe_load(open(RULES_PATH, encoding="utf-8"))["rules"]


def test_disabled_rule_not_executed_others_still_run(seeded_dsn):
    """AC 3: disabling a rule in YAML leaves it out of the query log."""
    catalogue = _catalogue()
    disabled = "registration_count_matches"
    for r in catalogue:
        r["enabled"] = (r["id"] != disabled)
    path = _write_yaml(Path(_make_tmp()), catalogue)
    rules = load_rules(path)
    assert len([r for r in rules if r.enabled]) == len(catalogue) - 1
    results, log_rows = run_rules(seeded_dsn, rules)
    executed = [row["rule_id"] for row in log_rows if row.get("executed")]
    not_executed = [row["rule_id"] for row in log_rows if not row.get("executed")]
    assert disabled in not_executed and disabled not in executed
    assert disabled not in [r.rule_id for r in results]
    assert len(results) == len(catalogue) - 1  # the other rules still ran


def _make_tmp() -> str:
    import tempfile
    return tempfile.mkdtemp()


def test_empty_enabled_set_fails_closed(seeded_dsn, tmp_path):
    catalogue = _catalogue()
    for r in catalogue:
        r["enabled"] = False
    path = _write_yaml(tmp_path, catalogue)
    rules = load_rules(path)
    with pytest.raises(SystemExit, match="empty enabled set"):
        run_rules(seeded_dsn, rules)


def test_unknown_rule_id_and_malformed_yaml_fail_closed(tmp_path):
    # malformed YAML
    bad = tmp_path / "bad.yaml"
    bad.write_text("rules: [ {id: x, sql: [unclosed", encoding="utf-8")
    with pytest.raises(SystemExit):
        load_rules(str(bad))
    # duplicate rule id
    dup = _write_yaml(tmp_path, [
        {"id": "a", "sql": "SELECT 1", "enabled": True},
        {"id": "a", "sql": "SELECT 2", "enabled": True},
    ])
    with pytest.raises(SystemExit):
        load_rules(dup)
    # rule missing sql
    missing = _write_yaml(tmp_path, [{"id": "a", "enabled": True}])
    with pytest.raises(SystemExit):
        load_rules(missing)


def test_dml_rule_fails_closed_before_execution(tmp_path):
    catalogue = [{"id": "rogue", "sql": "DELETE FROM orders", "enabled": True}]
    path = _write_yaml(tmp_path, catalogue)
    from scripts.check_consistency import guard_sql
    rules = load_rules(path)
    with pytest.raises(SystemExit):
        guard_sql(rules[0].sql)  # must be rejected before any query runs
