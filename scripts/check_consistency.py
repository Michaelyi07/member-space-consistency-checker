"""Business data consistency daily checker (read-only).

Loads a YAML catalogue of reconciliation rules (each rule = one read-only
SQL query), executes the enabled rules against PostgreSQL, and writes a
Markdown report with violation counts and the first 20 violating ids per
rule. The report can be pushed to an on-call webhook whose URL comes
exclusively from the environment variable CONSISTENCY_WEBHOOK_URL.

Fail-closed guarantees:
- malformed YAML, unknown rule ids or an empty enabled set exit non-zero
- every rule SQL is validated to start with SELECT/WITH and contain no DML
  token (INSERT / UPDATE / DELETE / MERGE / DROP / ALTER / CREATE / TRUNCATE
  / GRANT); a violation exits non-zero before any query runs

Usage:
    python scripts/check_consistency.py --rules scripts/rules.yaml \
        --out evidence/consistency_report.md
    python scripts/check_consistency.py --push   # also POST to the webhook
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

import yaml

# UTF-8 stdout/stderr (Windows GBK code page safety); reconfigure keeps the
# original stream objects intact so pytest capture keeps working.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))

DML_TOKEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|GRANT)\b", re.IGNORECASE)
PREVIEW_LIMIT = 20
WEBHOOK_ENV = "CONSISTENCY_WEBHOOK_URL"


@dataclass
class Rule:
    rule_id: str
    description: str
    sql: str
    enabled: bool = True


@dataclass
class RuleResult:
    rule_id: str
    violation_count: int = 0
    ids_preview: list[str] = field(default_factory=list)
    error: str | None = None


def load_rules(path: str) -> list[Rule]:
    """Parse and validate the YAML catalogue (fail-closed)."""
    with open(path, encoding="utf-8") as fh:
        try:
            doc = yaml.safe_load(fh)
        except yaml.YAMLError as exc:
            raise SystemExit(f"malformed rule YAML: {exc}")
    if not isinstance(doc, dict) or not isinstance(doc.get("rules"), list):
        raise SystemExit("malformed rule YAML: top-level 'rules' list missing")
    rules: list[Rule] = []
    seen: set[str] = set()
    for raw in doc["rules"]:
        if not isinstance(raw, dict) or "id" not in raw or "sql" not in raw:
            raise SystemExit("malformed rule YAML: every rule needs id and sql")
        rule_id = str(raw["id"])
        if rule_id in seen:
            raise SystemExit(f"malformed rule YAML: duplicate rule id {rule_id}")
        seen.add(rule_id)
        rules.append(Rule(
            rule_id=rule_id,
            description=str(raw.get("description", "")),
            sql=str(raw["sql"]).strip(),
            enabled=bool(raw.get("enabled", True)),
        ))
    return rules


def guard_sql(sql: str) -> None:
    """Fail closed on anything that is not a single read-only query."""
    if not re.match(r"^\s*(SELECT|WITH)\b", sql, re.IGNORECASE):
        raise SystemExit(f"read-only guard: SQL must start with SELECT or WITH")
    hit = DML_TOKEN.search(sql)
    if hit:
        raise SystemExit(f"read-only guard: DML token {hit.group(1)!r} forbidden")


def rule_ids(results: list[RuleResult]) -> list[str]:
    return [r.rule_id for r in results]


def run_rules(dsn: str, rules: list[Rule]) -> tuple[list[RuleResult], list[dict]]:
    """Execute enabled rules read-only. Returns (results, query_log rows)."""
    import psycopg

    results: list[RuleResult] = []
    log_rows: list[dict] = []
    enabled = [r for r in rules if r.enabled]
    if not enabled:
        raise SystemExit("empty enabled set: refusing to run (fail-closed)")
    with psycopg.connect(dsn, autocommit=True) as conn:
        # session-level read-only: the server itself rejects any write attempt
        conn.execute("SET default_transaction_read_only = on")
        for rule in rules:
            if not rule.enabled:
                log_rows.append({"rule_id": rule.rule_id, "enabled": False,
                                 "executed": False, "ts": _utcnow()})
                continue
            guard_sql(rule.sql)  # re-checked at execution time, fail-closed
            with conn.cursor() as cur:
                cur.execute(rule.sql)
                ids = sorted({str(row[0]) for row in cur.fetchall()})
            result = RuleResult(
                rule_id=rule.rule_id,
                violation_count=len(ids),
                ids_preview=ids[:PREVIEW_LIMIT],
            )
            results.append(result)
            log_rows.append({
                "rule_id": rule.rule_id, "enabled": True, "executed": True,
                "sql": " ".join(rule.sql.split()),
                "violation_count": result.violation_count, "ts": _utcnow(),
            })
    return results, log_rows


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def render_report(results: list[RuleResult], log_rows: list[dict]) -> str:
    lines = [
        "# Business data consistency report",
        "",
        f"- generated_at (UTC): {_utcnow()}",
        f"- rules executed: {sum(1 for r in log_rows if r.get('executed'))}"
        f" / disabled: {sum(1 for r in log_rows if not r.get('executed'))}",
        "",
        "| rule | violating rows | first ids (ascending, max 20) |",
        "|---|---|---|",
    ]
    for res in results:
        preview = ", ".join(res.ids_preview) if res.ids_preview else "-"
        lines.append(f"| {res.rule_id} | {res.violation_count} | {preview} |")
    return "\n".join(lines) + "\n"


def redact_url(url: str) -> str:
    """Keep scheme+host for logs, drop any path/query details."""
    m = re.match(r"^(https?://[^/]+)", url)
    return m.group(1) if m else "<unparseable>"


def push_webhook(payload: dict) -> tuple[str, list[dict]]:
    """POST the report payload to CONSISTENCY_WEBHOOK_URL. Returns (status, log rows)."""
    import httpx
    import os

    url = os.environ.get(WEBHOOK_ENV, "").strip()
    log_rows: list[dict] = []
    if not url:
        log_rows.append({"endpoint": None, "attempt": 1, "result": "SKIPPED",
                         "reason": f"{WEBHOOK_ENV} not set; no outbound call made",
                         "ts": _utcnow()})
        return "SKIPPED", log_rows
    try:
        resp = httpx.post(url, json=payload, timeout=15.0)
        ok = 200 <= resp.status_code < 300
        log_rows.append({"endpoint": redact_url(url), "attempt": 1,
                         "status_code": resp.status_code,
                         "result": "OK" if ok else "FAIL", "ts": _utcnow()})
        return ("OK" if ok else "FAIL"), log_rows
    except Exception as exc:  # noqa: BLE001 - logged and surfaced as FAIL
        log_rows.append({"endpoint": redact_url(url), "attempt": 1,
                         "result": "FAIL", "error": f"{type(exc).__name__}: {exc}"[:200],
                         "ts": _utcnow()})
        return "FAIL", log_rows


def main(argv: list[str] | None = None) -> int:
    import os

    parser = argparse.ArgumentParser(description="read-only consistency checker")
    parser.add_argument("--rules", default=str(__import__("pathlib").Path(__file__).resolve().parent / "rules.yaml"))
    parser.add_argument("--dsn", default=None, help="overrides CHECKER_DATABASE_URL env")
    parser.add_argument("--out", default=None, help="markdown report path")
    parser.add_argument("--push", action="store_true", help="push report to the webhook")
    parser.add_argument("--json", dest="json_out", default=None)
    args = parser.parse_args(argv)

    dsn = args.dsn or os.environ.get("CHECKER_DATABASE_URL")
    if not dsn:
        raise SystemExit("database URL missing: pass --dsn or set CHECKER_DATABASE_URL")

    rules = load_rules(args.rules)
    for rule in rules:
        if rule.enabled:
            guard_sql(rule.sql)
    results, log_rows = run_rules(dsn, rules)

    report = render_report(results, log_rows)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(report)
    print(report)
    if args.json_out:
        open(args.json_out, "w", encoding="utf-8").write(json.dumps(
            {"results": [vars(r) for r in results], "query_log": log_rows},
            indent=2, ensure_ascii=False) + "\n")

    push_status = "NOT_REQUESTED"
    if args.push:
        payload = {
            "generated_at": _utcnow(),
            "rules": [{"rule_id": r.rule_id, "violation_count": r.violation_count,
                       "ids_preview": r.ids_preview} for r in results],
        }
        push_status, push_log = push_webhook(payload)
        log_rows.extend(push_log)
        print(f"webhook push: {push_status}")
        if args.json_out:
            open(args.json_out, "w", encoding="utf-8").write(json.dumps(
                {"results": [vars(r) for r in results], "query_log": log_rows},
                indent=2, ensure_ascii=False) + "\n")

    bad = [r for r in results if r.violation_count > 0 or r.error]
    if bad:
        print(f"violations detected in {len(bad)} rule(s); exit non-zero", file=sys.stderr)
        return 1
    if push_status == "FAIL":
        # a failed push must not look like a clean handoff (proposal boundary)
        print("webhook push FAILED; exit non-zero", file=sys.stderr)
        return 5
    return 0


if __name__ == "__main__":
    sys.exit(main())
