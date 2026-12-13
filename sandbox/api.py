"""Local-only sample application: genuine HTTP endpoints, DB and event logs."""
from contextlib import asynccontextmanager
from datetime import date, datetime
from fastapi import FastAPI, HTTPException, Query
from sandbox.audit import log_event
from sandbox.collection_dashboard import collection_total
from sandbox.database import seed_database
from sandbox.dialer import call_eligibility


@asynccontextmanager
async def lifespan(app):
    seed_database()
    yield


app = FastAPI(title="ResolveAI | Collection Operations Sandbox", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/dashboard/collections")
def dashboard(day: date, team: str = Query(min_length=1, max_length=40)):
    total = collection_total(day.isoformat(), team)
    result = {"day": day.isoformat(), "team": team, "currency": "INR", "total_paise": total, "total_inr": total / 100}
    log_event("dashboard.read", day=day.isoformat(), team=team, total_paise=total)
    return result


@app.get("/dialer/eligibility")
def eligibility(at: datetime):
    try:
        result = call_eligibility(at)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    log_event("dialer.eligibility", **result)
    return result
