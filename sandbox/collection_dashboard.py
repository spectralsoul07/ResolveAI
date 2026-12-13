"""Collection dashboard business logic (intentionally contains a seeded defect)."""
from sandbox.database import read_connection


def collection_total(day: str, team: str) -> int:
    """Return the reported total in integer paise for a team and business date."""
    with read_connection() as con:
        result = con.execute(
            """SELECT COALESCE(SUM(amount_paise), 0)
               FROM payments WHERE business_date = ? AND team = ?""",
            (day, team),
        ).fetchone()
    return int(result[0])
