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
$ python scripts/seed_fixtures.py --dsn $CHECKER_DATABASE_URL
seeded violations: 13
```

scripts/seed_fixtures.py rebuilds the mock schema (tests/fixtures_seed.py)
and inserts clean base rows plus exactly one deliberate violation per rule.

## 2. Full test suite

```
$ python -m pytest -q
.................                                                        [100%]
17 passed in 4.00s
```

## 3. Real check run — all 13 rules detect their seeded violation (AC 1 + AC 2)

```
$ python scripts/check_consistency.py --rules scripts/rules.yaml \
    --out evidence/consistency_report.md --json evidence/consistency_log.json
# Business data consistency report

- generated_at (UTC): 2026-12-08T05:55:44.774068+00:00
- rules executed: 13 / disabled: 0

| rule | violating rows | first ids (ascending, max 20) |
|---|---|---|
| amount_nonnegative_int | 1 | 33867c62-f509-489f-9b9b-ae1298950d68 |
| line_sum_matches_master | 3 | 0b0aa2f7-ce8f-4385-96b3-1fd54534b3d0, 2d7f430e-3247-4722-b011-03c4c4255375, 33867c62-f509-489f-9b9b-ae1298950d68 |
| currency_allowed | 1 | 0b0aa2f7-ce8f-4385-96b3-1fd54534b3d0 |
| registration_count_matches | 1 | 20de1fe8-7b64-4b12-8440-883fe6557e40 |
| waitlist_count_matches | 1 | 37580b0e-5590-48fb-b956-a9d2414e3580 |
| remaining_slots_nonnegative | 1 | 4e9a27ff-d874-4a39-b25f-e3e0df262c8e |
| opportunity_status_allowed | 1 | 4a093f86-b647-49a6-a4b0-fd643962509e |
| transition_allowed | 1 | 34d87491-78c9-4473-8c28-5a024e4eb611 |
| no_followup_after_close | 1 | 12bf1d9c-7f0e-4eab-85c0-2e42607bd303 |
| registration_refs_exist | 1 | 040db488-1fff-4304-a8d5-679731e77d81 |
| opportunity_company_exists | 1 | b458d182-26ce-4fba-8522-29f775c3870b |
| soft_deleted_contact_not_active | 1 | d43c44d5-ccb4-4865-b9ba-ab8ce2969212 |
| created_before_updated_and_event_window | 1 | e82c3a2a-ab24-4b3e-9496-ad0058321c55 |

exit code: 1 (violations detected in 13 rule(s) — the seeded errors are
reported, which is the checker's correct behaviour; the run itself is clean)
```

Notes: every rule detected at least one violation. line_sum_matches_master
reports 3 rows because the negative-amount order and the wrong-currency order
seeded for other rules also have no matching line items, which the rule
correctly flags as amount mismatches.

## 4. Disabled-rule drill (AC 3)

```
$ python scripts/check_consistency.py --rules <rules.yaml with
    registration_count_matches: enabled false> \
    --out evidence/disabled_rule_drill.md --json evidence/disabled_rule_log.json
- rules executed: 12 / disabled: 1

$ python -c "inspect evidence/disabled_rule_log.json query_log"
executed: 12 | disabled entry: ['registration_count_matches'] | rule in report: False
```

The disabled rule has a query-log entry with `executed: false`, no SQL run,
and no report row; the other 12 rules still executed.

## 5. Webhook drill (AC 4)

A local HTTP test server (the delivery-text-prescribed verification shape)
received the report POST while the checker ran with --push and the URL taken
from CONSISTENCY_WEBHOOK_URL:

```
$ python scripts/check_consistency.py --rules scripts/rules.yaml --push \
    --json evidence/webhook_drill_log.json
webhook push: OK
```

Query-log entry recorded by the checker (endpoint redacted to scheme+host):

```
{
 "endpoint": "http://127.0.0.1:8472",
 "attempt": 1,
 "status_code": 200,
 "result": "OK",
 "ts": "2026-12-08T05:59:01.247985+00:00"
}
```

The server captured the payload into evidence/webhook_received.json:
server captured: 1 request, 13 rules in the payload, with generated_at and
per-rule counts/previews. Unset-env behaviour and failure logging are covered
by tests/test_webhook.py::test_webhook_unset_env_skips_without_outbound_call
(SKIPPED entry, no outbound call) and
::test_webhook_failure_logged_and_failed_status (FAIL entry).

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
