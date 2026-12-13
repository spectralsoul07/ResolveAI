import json
import sqlite3
from datetime import datetime
from pathlib import Path
import os
import pytest
from fastapi.testclient import TestClient
from sandbox.api import app
from sandbox.database import get_payment_rows, read_connection, seed_database
from sandbox.dialer import call_eligibility


def test_seed_is_idempotent():
    seed_database()
    assert len(get_payment_rows("2026-12-12", "north")) == 5


def test_read_connection_rejects_writes():
    with read_connection() as con:
        with pytest.raises(sqlite3.OperationalError):
            con.execute("DELETE FROM payments")


def test_health():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_dashboard_api_and_real_log():
    with TestClient(app) as client:
        response = client.get("/dashboard/collections", params={"day": "2026-12-12", "team": "north"})
    assert response.status_code == 200
    result = response.json()
    assert result["currency"] == "INR"
    event = json.loads(Path(os.environ["RESOLVEAI_LOG"]).read_text().splitlines()[-1])
    assert event["event"] == "dashboard.read"
    assert event["total_paise"] == result["total_paise"]


@pytest.mark.parametrize("at,allowed", [
    ("2026-12-12T08:59:00+05:30", False),
    ("2026-12-12T09:00:00+05:30", True),
    ("2026-12-12T18:59:59+05:30", True),
    ("2026-12-12T19:00:00+05:30", False),
    ("2026-12-12T13:30:00+00:00", False),
])
def test_policy_boundaries(at, allowed):
    assert call_eligibility(datetime.fromisoformat(at))["allowed"] is allowed


def test_dialer_api_rejects_naive_timestamp():
    with TestClient(app) as client:
        assert client.get("/dialer/eligibility", params={"at": "2026-12-12T19:00:00"}).status_code == 422
