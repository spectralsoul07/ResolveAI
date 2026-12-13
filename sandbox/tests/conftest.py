import pytest
from sandbox.database import seed_database


@pytest.fixture(autouse=True)
def isolated_sandbox(tmp_path, monkeypatch):
    monkeypatch.setenv("RESOLVEAI_DB", str(tmp_path / "payments.sqlite3"))
    monkeypatch.setenv("RESOLVEAI_LOG", str(tmp_path / "app.jsonl"))
    seed_database()
