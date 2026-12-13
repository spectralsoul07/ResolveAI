"""Seed the sandbox and print a reproducible investigation baseline."""
import json
from datetime import datetime
from sandbox.database import seed_database, get_payment_rows
from sandbox.collection_dashboard import collection_total
from sandbox.dialer import call_eligibility
from sandbox.audit import log_event


def main():
    path = seed_database()
    day, team = "2026-12-12", "north"
    rows = get_payment_rows(day, team)
    expected = sum(row["amount_paise"] for row in rows if row["status"] == "settled")
    actual = collection_total(day, team)
    dialer = call_eligibility(datetime.fromisoformat("2026-12-12T19:30:00+05:30"))
    log_event("dashboard.reproduction", day=day, team=team, reported_paise=actual, ledger_settled_paise=expected)
    log_event("dialer.reproduction", **dialer)
    print(f"Database: {path}")
    print(f"Dashboard reported: INR {actual / 100:,.2f}")
    print(f"Ledger settled:     INR {expected / 100:,.2f}")
    print(f"Difference:         INR {(actual - expected) / 100:,.2f}")
    print("Dialer after 7 PM:", json.dumps(dialer))


if __name__ == "__main__":
    main()
