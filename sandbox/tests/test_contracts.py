"""Business requirements. Two failures are intentional before the bug is fixed."""
from fastapi.testclient import TestClient
from sandbox.api import app
from sandbox.collection_dashboard import collection_total


def test_north_only_settled_including_refund():
    # INR 1000 + 500 - 200; pending and failed must be excluded.
    assert collection_total("2026-12-12", "north") == 130000


def test_south_api_only_settled():
    with TestClient(app) as client:
        result = client.get("/dashboard/collections", params={"day": "2026-12-12", "team": "south"}).json()
    assert result["total_paise"] == 80000


def test_previous_day_isolated():
    assert collection_total("2026-12-11", "north") == 20000


def test_empty_day_returns_zero():
    assert collection_total("2026-12-10", "north") == 0
