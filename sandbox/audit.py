"""Append-only application telemetry for local diagnosis (not tamper-proof)."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from sandbox.database import ROOT


def log_event(event, **fields):
    path = Path(os.environ.get("RESOLVEAI_LOG", str(ROOT / "runtime" / "application.jsonl")))
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"timestamp": datetime.now(timezone.utc).isoformat(), "event": event, **fields}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
