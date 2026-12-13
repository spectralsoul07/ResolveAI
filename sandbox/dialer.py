"""A functioning policy-controlled dialer, not a bug."""
import json
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo


def load_policy():
    return json.loads(Path(__file__).with_name("policies.json").read_text(encoding="utf-8"))


def call_eligibility(at: datetime) -> dict:
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone offset.")
    policy = load_policy()
    local = at.astimezone(ZoneInfo(policy["timezone"]))
    start = time.fromisoformat(policy["start_inclusive"])
    end = time.fromisoformat(policy["end_exclusive"])
    allowed = start <= local.time() < end
    return {
        "allowed": allowed,
        "policy_id": policy["policy_id"],
        "policy_version": policy["version"],
        "local_time": local.isoformat(),
        "reason": "Within approved calling hours" if allowed else "Outside approved calling hours",
    }
