# -*- coding: utf-8 -*-
"""verify_gates.py — per-AC verification gates (pytest-subset mode).

Runs a focused pytest subset per acceptance criterion and reports the real
pytest summary line; exit 0 only when every gate passes.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PY = sys.executable
REPO_ROOT = Path(__file__).resolve().parent

AC1 = ("AC1: no fewer than 12 reconciliation rules, each a read-only SQL query, no INSERT/UPDATE/DELETE in the scripts", [
    "tests/test_rule_catalogue.py::test_at_least_twelve_rules_with_expected_names",
    "tests/test_rule_catalogue.py::test_rules_are_read_only_sql",
    "tests/test_rule_catalogue.py::test_guard_sql_fails_closed_on_dml",
    "tests/test_rule_catalogue.py::test_checker_source_has_no_dml_calls",
])
AC2 = ("AC2: each rule detects at least 1 synthetic violation sample; report shows counts and first 20 ids", [
    "tests/test_checker_rules.py::test_every_rule_detects_its_seeded_violation",
    "tests/test_checker_rules.py::test_report_preview_caps_at_twenty_ascending",
    "tests/test_checker_rules.py::test_soft_deleted_rows_excluded_from_counts",
])
AC3 = ("AC3: disabling a rule in YAML leaves it unexecuted; fail-closed validation covered", [
    "tests/test_disable_rule.py::test_disabled_rule_not_executed_others_still_run",
    "tests/test_disable_rule.py::test_empty_enabled_set_fails_closed",
    "tests/test_disable_rule.py::test_unknown_rule_id_and_malformed_yaml_fail_closed",
    "tests/test_disable_rule.py::test_dml_rule_fails_closed_before_execution",
])
AC4 = ("AC4: report pushable to a test webhook, URL from environment variable, logs included", [
    "tests/test_webhook.py::test_webhook_receives_report_payload",
    "tests/test_webhook.py::test_webhook_unset_env_skips_without_outbound_call",
    "tests/test_webhook.py::test_webhook_failure_logged_and_failed_status",
    "tests/test_webhook.py::test_no_webhook_url_literal_in_repo",
    "tests/test_webhook.py::test_redact_url_drops_path_and_query",
])


def main() -> None:
    ok_all = True
    for name, tests in [AC1, AC2, AC3, AC4]:
        nodeids = [str(REPO_ROOT / t) for t in tests]
        r = subprocess.run(
            [PY, "-m", "pytest", "-q", "--tb=short",
             "--rootdir", str(REPO_ROOT),
             "-c", str(REPO_ROOT / "pytest.ini"),
             *nodeids],
            capture_output=True, text=True, env={**__import__("os").environ,
                                                 "CHECKER_DATABASE_URL": __import__("os").environ.get(
                                                     "CHECKER_DATABASE_URL",
                                                     "postgresql://postgres@127.0.0.1:5433/consistency2964")})
        lines = (r.stdout or "").strip().splitlines()
        summary = lines[-1] if lines else "(no output)"
        ok = r.returncode == 0
        ok_all = ok_all and ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}\n       {summary}")
    print("=" * 60)
    print("ALL GATES:", "PASS" if ok_all else "FAIL")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
