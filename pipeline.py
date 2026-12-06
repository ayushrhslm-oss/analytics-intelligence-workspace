"""Reproducible fictional service operations pipeline: raw -> validate -> SQL mart."""
from __future__ import annotations

import argparse
import csv
import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

SERVICES = ("Analytics", "Cloud workspace", "Service support")
REGIONS = ("North", "Central", "South")
MONTHS = tuple(f"2026-{m:02d}" for m in range(1, 7))
SLA_DAYS = 3
FIELDS = ("request_id", "opened", "closed", "service", "region", "status", "cost_units")


def generate(seed=42):
    rng = random.Random(seed)
    records = []
    for i in range(360):
        start = date(2026, 1 + i // 60, rng.randint(1, 24))
        service, region = rng.choice(SERVICES), rng.choice(REGIONS)
        status = "Resolved" if rng.random() < 0.84 else "Open"
        days = rng.randint(1, 7) if service == "Cloud workspace" else rng.randint(1, 5)
        records.append({"request_id": f"REQ{i+1:04d}", "opened": start.isoformat(),
                        "closed": (start + timedelta(days=days)).isoformat() if status == "Resolved" else "",
                        "service": service, "region": region, "status": status,
                        "cost_units": rng.randint(10, 90)})
    records += [dict(records[0]), dict(records[1], request_id="BAD01", cost_units=-1),
                dict(records[2], request_id="BAD02", opened="invalid"),
                dict(records[3], request_id="BAD03", status="Unknown"),
                dict(records[4], request_id="BAD04", status="Resolved", closed="")]
    return records


def validate(rows):
    accepted, rejected, seen = [], [], set()
    for row in rows:
        reason = None
        request_id = str(row.get("request_id", ""))
        if not request_id or request_id in seen:
            reason = "missing or duplicate request id"
        elif row.get("service") not in SERVICES or row.get("region") not in REGIONS:
            reason = "invalid dimension"
        elif row.get("status") not in ("Open", "Resolved"):
            reason = "invalid status"
        else:
            try:
                opened = date.fromisoformat(row["opened"])
                closed = date.fromisoformat(row["closed"]) if row["closed"] else None
                cost = int(row["cost_units"])
                if cost < 0:
                    reason = "negative cost"
                elif closed and closed < opened:
                    reason = "invalid date ordering"
                elif (row["status"] == "Resolved") != bool(closed):
                    reason = "status and closure mismatch"
                elif not MONTHS[0] <= opened.strftime("%Y-%m") <= MONTHS[-1]:
                    reason = "outside reporting period"
            except (KeyError, TypeError, ValueError):
                reason = "invalid date or amount"
        if reason:
            rejected.append({"record": request_id, "reason": reason})
        else:
            seen.add(request_id)
            accepted.append((request_id, opened.isoformat(), closed.isoformat() if closed else None,
                             row["service"], row["region"], row["status"], cost))
    return accepted, rejected


CREATE_SQL = """
CREATE TABLE IF NOT EXISTS requests (
  request_id TEXT PRIMARY KEY, opened TEXT NOT NULL, closed TEXT,
  service TEXT NOT NULL, region TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('Open','Resolved')),
  cost_units INTEGER NOT NULL CHECK(cost_units >= 0)
);
"""
MART_SQL = """
SELECT substr(opened,1,7) AS month, region, service,
       COUNT(*) AS total,
       SUM(CASE WHEN status='Resolved' THEN 1 ELSE 0 END) AS resolved,
       SUM(CASE WHEN status='Open' THEN 1 ELSE 0 END) AS open,
       SUM(CASE WHEN status='Resolved' THEN julianday(closed)-julianday(opened) ELSE 0 END) AS resolution_days,
       SUM(CASE WHEN status='Resolved' AND julianday(closed)-julianday(opened)>? THEN 1 ELSE 0 END) AS breached,
       SUM(cost_units) AS cost_units
FROM requests GROUP BY month,region,service ORDER BY month,region,service;
"""


def run(seed=42):
    rows = generate(seed)
    accepted, rejected = validate(rows)
    with sqlite3.connect(":memory:") as con:
        con.row_factory = sqlite3.Row
        con.executescript(CREATE_SQL)
        con.executemany("INSERT INTO requests VALUES(?,?,?,?,?,?,?)", accepted)
        groups = [dict(row) for row in con.execute(MART_SQL, (SLA_DAYS,))]
    assert sum(g["total"] for g in groups) == len(accepted)
    return {"seed": seed, "sla_days": SLA_DAYS, "months": MONTHS, "services": SERVICES,
            "regions": REGIONS, "quality": {"raw": len(rows), "accepted": len(accepted),
                                                "rejected": len(rejected), "reconciliation": len(rows)==len(accepted)+len(rejected)},
            "rejects": rejected, "groups": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="output")
    args = parser.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    report = run()
    (out / "analytics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with (out / "raw_requests.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader(); writer.writerows(generate())
    print(json.dumps(report["quality"]))


if __name__ == "__main__":
    main()
