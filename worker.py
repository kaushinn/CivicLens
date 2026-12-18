import time

from assessment import assess
from backend.visual import index_next
from backend.assistance import local_assist, draft_from_actions
from backend.store import db, migrate


FOLLOWUP_BY_CATEGORY = {
    "Road damage":"Can vehicles and pedestrians still pass the damaged section?",
    "Electrical issue":"From where you are, is the damaged equipment obstructing a public route?",
    "Drainage":"Does the water block access to a building, lane or crossing?",
    "Waste":"Does the waste obstruct a path or entrance?",
    "Streetlight":"Is one lamp affected or is the entire stretch dark?"
}


def followup_question(report, review):
    if report["citizen_answer"]:
        return ""
    if review.question:
        return review.question
    if not (report["note"] or "").strip():
        return FOLLOWUP_BY_CATEGORY.get(report["category"],"What access or activity is affected at this location?")
    return ""


def review_next(conn):
    report = conn.execute("""SELECT id,photo,category,impact,note,citizen_answer FROM reports
        WHERE analysis_pending ORDER BY created,id LIMIT 1""").fetchone()
    if not report:
        return False
    teams = [r["name"] for r in conn.execute("SELECT name FROM departments ORDER BY name")]
    note = report["note"] or ""
    if report["citizen_answer"]:
        note += "\nCitizen follow-up: " + report["citizen_answer"]
    review = assess(report["photo"], report["category"], report["impact"], note, teams)
    conn.execute("""UPDATE reports SET description=%s,analysis=%s,suggested_priority=%s,
        visual_terms=%s,suggested_team=%s,team_reason=%s,followup=CASE WHEN citizen_answer IS NULL THEN %s ELSE followup END,priority_reason=%s,priority=CASE WHEN officer_reviewed THEN priority ELSE %s END,
        analysis_pending=false,version=version+1 WHERE id=%s AND analysis_pending""",
        (review.description, review.source, review.priority, review.visual_terms, review.department, review.team_reason, followup_question(report, review), review.reason, review.priority, report["id"]))
    return True


def assist_next(conn):
    job = conn.execute("""SELECT j.id,j.kind,j.instruction,r.photo AS original,b.photo AS related
        FROM staff_ai_requests j JOIN reports r ON r.id=j.report_id
        LEFT JOIN reports b ON b.id=j.related_id WHERE j.result IS NULL ORDER BY j.id LIMIT 1""").fetchone()
    if not job:
        return False
    photos = [job["original"],job["related"]] if job["kind"]=="match" else []
    result = draft_from_actions(job["instruction"]) if job["kind"]=="draft" else local_assist("match",photos=photos)
    conn.execute("UPDATE staff_ai_requests SET result=%s WHERE id=%s",(result,job["id"]))
    return True


def repair_next(conn):
    row=conn.execute("""SELECT id,photo,completion_photo,resolved_at FROM reports
        WHERE repair_pending AND status='Resolved' ORDER BY resolved_at LIMIT 1""").fetchone()
    if not row:
        return False
    result=local_assist("repair",photos=[row["photo"],row["completion_photo"]])
    conn.execute("""UPDATE reports SET repair_review=%s,repair_pending=false,version=version+1
        WHERE id=%s AND resolved_at=%s AND repair_pending""",(result,row["id"],row["resolved_at"]))
    return True


if __name__ == "__main__":
    migrate()
    with db() as conn:
        conn.autocommit = True
        # Only one model job at a time, including during worker restarts.
        conn.execute("SELECT pg_advisory_lock(184322)")
        while True:
            worked = [process(conn) for process in (review_next, assist_next, repair_next, index_next)]
            if not any(worked):
                time.sleep(2)
