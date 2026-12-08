# Business Data Consistency Daily Checker (S4-GO-030)

Read-only daily reconciliation for the member space platform: a YAML catalogue
of 13 named rules (each one read-only SQL query), a checker that writes a
Markdown report with violation counts and the first 20 violating ids per rule,
and an optional webhook push to the on-call group.

All data is fictional; no real personal or enterprise information; no client
names. Configuration and secrets come exclusively from environment variables.
No third-party SDK that sends data to overseas servers is used. The checker
never writes to the database (session-level `default_transaction_read_only`
plus a fail-closed SQL guard on every rule).

## What is inside

| Path | Content |
|---|---|
| scripts/check_consistency.py | the daily checker (load → guard → run → report → optional push) |
| scripts/rules.yaml | the rule catalogue: 13 named rules, each one read-only SQL |
| tests/ | pytest suite with per-rule synthetic violation fixtures |
| evidence/ | sample report, query log, webhook drill log (generated on the delivery date) |
| verification_log.md | real commands with verbatim outputs, environment and versions |
| verify_gates.py | per-AC verification gates (runs a focused pytest subset per AC) |

## Rule catalogue (13 rules, ≥ 12 required)

| Rule id | Class |
|---|---|
| amount_nonnegative_int | money: non-negative integer cents |
| line_sum_matches_master | money: line items sum equals master amount |
| currency_allowed | money: currency within agreed values (CNY, USD) |
| registration_count_matches | counts: redundant counter equals valid registered rows |
| waitlist_count_matches | counts: waitlist counter equals waitlisted rows |
| remaining_slots_nonnegative | counts: remaining slots never negative |
| opportunity_status_allowed | status flow: status within the allowed set |
| transition_allowed | status flow: every transition in the allowed table |
| no_followup_after_close | status flow: no follow-up after close time |
| registration_refs_exist | referential: event and member exist, not deleted |
| opportunity_company_exists | referential: opportunity company exists |
| soft_deleted_contact_not_active | soft delete: contact of deleted company not active |
| created_before_updated_and_event_window | timestamps: created ≤ updated; event ends after it starts |

Disable a rule by setting `enabled: false` on its entry in
scripts/rules.yaml. Malformed YAML, duplicate/missing rule fields or an
empty enabled set fail closed with a non-zero exit — the checker never
silently runs everything.

## Integration points (S2-CRM dependency stubbed per order brief)

| Dependency | Stub shape | Swap point |
|---|---|---|
| S2-CRM core objects | mock schema in tests/fixtures_seed.py (companies, members, contacts) with the unified convention columns | point CHECKER_DATABASE_URL at the real S2-CRM schema and adjust rule SQL joins in scripts/rules.yaml |
| Platform business tables | events / registrations / orders / order_items / opportunities / opportunity_status_history / opportunity_followups / allowed_status_transitions | same: the rule catalogue is plain SQL and can be re-targeted per deployed schema |
| Webhook | POST JSON report payload; URL only from CONSISTENCY_WEBHOOK_URL | point the env var at the on-call group bot; no URL literal in the repo |

## Running

Prerequisites: Python 3.11+, PostgreSQL 16 with the fictional fixture schema
(tests/fixtures_seed.py builds it), PyYAML, psycopg, pytest.

```bash
export CHECKER_DATABASE_URL=postgresql://postgres@127.0.0.1:5433/consistency2964
export CONSISTENCY_WEBHOOK_URL=https://your-oncall-bot-endpoint  # optional

python -m pytest -q                                   # full test suite
python verify_gates.py                                # per-AC gates

# daily check (report to stdout and evidence/consistency_report.md)
python scripts/check_consistency.py --rules scripts/rules.yaml \
  --out evidence/consistency_report.md --json evidence/consistency_log.json

# with webhook push
python scripts/check_consistency.py --out evidence/consistency_report.md --push
```

Exit codes: 0 all enabled rules clean; 1 violations detected (report still
written); non-zero before any query runs on YAML/guard failures (fail-closed).
For scheduling, wire the command above into the platform's daily cron; the
script itself takes no deployment actions.

## Verification results

See verification_log.md: pytest 17 passed, per-AC gates all PASS, a real
check run against PostgreSQL 16.9 with per-rule seeded violations detected
(13/13), the disabled-rule drill (rule absent from query log and report),
and a webhook drill against a local HTTP server (payload captured, logs
recorded).
