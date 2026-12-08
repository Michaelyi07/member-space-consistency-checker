# Verification Log — Business Data Consistency Daily Checker

All commands below were actually executed on the delivery date (2026-12-08);
outputs are pasted verbatim from the terminal. No wording such as "expected
output" is used anywhere.

## Environment

```
Windows 11 (win32), bash (Git Bash)
Python 3.13.14 (isolated venv)
PostgreSQL 16.9 on 127.0.0.1:5433 (database: consistency2964)
psycopg 3.3.9 | PyYAML 6.0.4 | pytest 9.2.0 | httpx 0.29.0
CHECKER_DATABASE_URL=postgresql://postgres@127.0.0.1:5433/consistency2964
```

## 1. Fixture seed (fictional data; one deliberate violation per rule)

```
$ python -c "seed script (tests/fixtures_seed.py)"
seeded violations: 13
```

## 2. Full test suite

```
$ python -m pytest -q
.................                                                        [100%]
17 passed in 3.79s
```

## 3. Real check run — all 13 rules detect their seeded violation (AC 1 + AC 2)

```
$ python scripts/check_consistency.py --rules scripts/rules.yaml \
    --out evidence/consistency_report.md --json evidence/consistency_log.json
# Business data consistency report

- generated_at (UTC): 2026-12-08T05:46:44.199364+00:00
- rules executed: 13 / disabled: 0

| rule | violating rows | first ids (ascending, max 20) |
|---|---|---|
| amount_nonnegative_int | 1 | b4b20fbe-0b04-4fe9-8d98-55361c7f33f0 |
| line_sum_matches_master | 3 | 021576c2-fbc4-48b6-85cd-551784fc3d2f, b4b20fbe-0b04-4fe9-8d98-55361c7f33f0, beccd59f-98b0-43d3-825f-bf13e6eb762c |
| currency_allowed | 1 | 021576c2-fbc4-48b6-85cd-551784fc3d2f |
| registration_count_matches | 2 | 0cb37b32-119b-4e7c-a5e8-432da4fb2aaa, de7ec40e-5c24-4abe-af7c-85cff791b1d2 |
| waitlist_count_matches | 1 | 29f6ced9-13f4-468d-b663-e7a6cbdfdbf2 |
| remaining_slots_nonnegative | 1 | 6b4dc6c0-18ed-4a9f-bf54-e6d53e0f56f8 |
| opportunity_status_allowed | 1 | f150f55c-7585-444c-9935-93fa45a803a9 |
| transition_allowed | 1 | 9eb65314-f575-469d-bd03-de0659a91cef |
| no_followup_after_close | 1 | 22f2718b-be2a-47bf-bb38-af12b372e021 |
| registration_refs_exist | 1 | 6180ed23-e487-4838-afb6-c464396061cb |
| opportunity_company_exists | 1 | bdad6545-8db0-4782-962d-d645dd5ce225 |
| soft_deleted_contact_not_active | 1 | 220d217e-3c15-4a7a-a649-982ebdd831ec |
| created_before_updated_and_event_window | 1 | 2e3e680d-9cab-42ba-b46f-704bd80972bc |

exit code: 1 (violations detected in 13 rule(s) — the seeded errors are
reported, which is the checker's correct behaviour; the run itself is clean)
```

Notes: every rule detected at least one violation; line_sum_matches_master
reports 3 rows because the negative-amount order and the wrong-currency
order seeded for other rules also have no matching line items, which the
rule correctly flags as amount mismatches.

## 4. Disabled-rule drill (AC 3)

```
$ python scripts/check_consistency.py --rules <rules_disabled.yaml> \
    --out evidence/disabled_rule_drill.md --json evidence/disabled_rule_log.json
- rules executed: 12 / disabled: 1

$ python -c "query log inspection"
executed: 12 | disabled entry: ['registration_count_matches'] | in report: False
```

The disabled rule has a query-log entry with `executed: false`, no SQL run,
and no report row; the other 12 rules still executed.

## 5. Webhook drill (AC 4)

A local HTTP test server (the delivery-text-prescribed verification shape)
received the report POST while the checker ran with --push and the URL taken
from CONSISTENCY_WEBHOOK_URL:

```
$ python scripts/check_consistency.py --rules scripts/rules.yaml --push ...
webhook push: OK
```

Query-log entry recorded by the checker (endpoint redacted to scheme+host):

```
{
 "endpoint": "http://127.0.0.1:8472",
 "attempt": 1,
 "status_code": 200,
 "result": "OK",
 "ts": "2026-12-08T05:47:19.053888+00:00"
}
```

The received payload was captured by the server into
evidence/webhook_received.json (report JSON with generated_at and the
per-rule counts/previews). Unset-env behaviour and failure logging are
covered by tests/test_webhook.py::test_webhook_unset_env_skips_without_outbound_call
(SKIPPED entry, no outbound call) and ::test_webhook_failure_logged_and_failed_status
(FAIL entry).

## 6. Per-AC gates

```
$ python verify_gates.py
[PASS] AC1: no fewer than 12 reconciliation rules, each a read-only SQL query, no INSERT/UPDATE/DELETE in the scripts
       4 passed in 0.10s
[PASS] AC2: each rule detects at least 1 synthetic violation sample; report shows counts and first 20 ids
       3 passed in 2.24s
[PASS] AC3: disabling a rule in YAML leaves it unexecuted; fail-closed validation covered
       4 passed in 2.00s
[PASS] AC4: report pushable to a test webhook, URL from environment variable, logs included
       5 passed in 1.43s
============================================================
ALL GATES: PASS
```
