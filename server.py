import io
import math
import os
import re
import secrets
import uuid
from datetime import datetime

from flask import Flask, abort, jsonify, request, send_file
from werkzeug.exceptions import HTTPException

from assessment import IMPACTS
from backend.assistance import visual_key
from backend.media import coords, photograph
from backend.store import db, event, migrate
from backend.municipal import municipal
from backend.places import places

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ["SECRET_KEY"], MAX_CONTENT_LENGTH=10*1024*1024,
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict")
migrate()
app.register_blueprint(municipal)
app.register_blueprint(places)
CATEGORIES = ("Road damage","Electrical issue","Drainage","Waste","Streetlight","Other")


@app.errorhandler(HTTPException)
def error(exc):
    return jsonify(error=exc.description), exc.code


@app.after_request
def private(response):
    if request.path.startswith("/api/"):
        response.cache_control.no_store = True
    return response


@app.get("/")
@app.get("/municipal", strict_slashes=False)
@app.get("/citizen", strict_slashes=False)
def home():
    return app.send_static_file("index.html")


@app.get("/citizen-worker.js")
def citizen_worker():
    return app.send_static_file("citizen-worker.js")


@app.get("/api/health")
def health():
    with db() as c:
        c.execute("SELECT 1")
    return jsonify(ready=True)


def reporter_details(fields):
    if fields.get("share_details") != "yes":
        return None, None, None
    name, phone, email = (fields.get(k, "").strip() for k in
                          ("reporter_name", "reporter_phone", "reporter_email"))
    if not name or len(name) > 100:
        abort(400, "Enter your name or choose anonymous reporting.")
    if phone and (len(phone) > 32 or not re.fullmatch(r"\+?[0-9 ().-]+", phone)
                  or not 7 <= len(re.sub(r"\D", "", phone)) <= 15):
        abort(400, "Check your phone number, including the country code if needed.")
    if email and (len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)):
        abort(400, "Check your email address.")
    return name, phone or None, email or None


@app.post("/api/reports")
def submit():
    f = request.form
    category, impact = f.get("category"), f.get("impact")
    if category not in CATEGORIES or impact not in IMPACTS or "photo" not in request.files:
        abort(400,"Choose a category, impact and photo.")
    try:
        key = uuid.UUID(f["request_key"]) if f.get("request_key") else None
        accuracy = float(f["accuracy"]) if f.get("accuracy") else None
        if accuracy is not None and (not math.isfinite(accuracy) or accuracy < 0):
            raise ValueError()
        if f.get("capture_time"):
            datetime.fromisoformat(f["capture_time"].replace("Z","+00:00"))
    except ValueError:
        abort(400,"Invalid capture metadata.")
    lat,lon = coords(f.get("lat"),f.get("lon"))
    capture = (None,None)
    if f.get("capture_lat") or f.get("capture_lon"):
        capture = coords(f.get("capture_lat"),f.get("capture_lon"))
    reporter = reporter_details(f)
    photo = photograph(request.files["photo"])
    rid = "CL-"+secrets.token_hex(8).upper()
    with db() as c:
        saved = c.execute("""INSERT INTO reports(id,category,note,impact,priority,description,analysis,
            lat,lon,capture_lat,capture_lon,capture_time,photo,analysis_pending,request_key,capture_accuracy,reporter_name,reporter_phone,reporter_email)
            VALUES (%s,%s,%s,%s,%s,%s,'AI review pending',%s,%s,%s,%s,%s,%s,true,%s,%s,%s,%s,%s)
            ON CONFLICT(request_key) DO NOTHING RETURNING id""",
            (rid,category,f.get("note","")[:1500],impact,IMPACTS[impact],f"{category} reported.",
             lat,lon,*capture,f.get("capture_time","")[:40],photo,key,accuracy,*reporter)).fetchone()
        if not saved:
            return jsonify(c.execute("SELECT id FROM reports WHERE request_key=%s",(key,)).fetchone())
        c.execute("UPDATE reports SET visual_key=%s WHERE id=%s",(visual_key(photo),rid))
        event(c,rid,"Report received.","submission",True)
    return jsonify(id=rid),201


@app.get("/api/track/<rid>")
def track(rid):
    with db() as c:
        row = c.execute("""SELECT r.id,category,status,created,resolution,public_pair,CASE WHEN request_key::text=%s THEN followup END AS followup,citizen_answer IS NOT NULL AS answered,d.name AS department,demo,
            completion_photo IS NOT NULL AS has_photo FROM reports r LEFT JOIN departments d
            ON d.id=r.department_id WHERE r.id=%s""",(request.headers.get("X-Civic-Receipt",""),rid.upper())).fetchone()
        if not row:
            abort(404,"Tracking ID not found.")
        row["timeline"] = c.execute("""SELECT at,kind,body FROM events WHERE report_id=%s AND public
            ORDER BY at,id""",(rid.upper(),)).fetchall()
        if not any(e["kind"]=="submission" for e in row["timeline"]):
            row["timeline"].insert(0,dict(at=row["created"],kind="submission",body="Report received."))
    return jsonify(row)


@app.get("/api/track/<rid>/completion")
def completion(rid):
    with db() as c:
        row = c.execute("SELECT completion_photo FROM reports WHERE id=%s AND status='Resolved'",(rid.upper(),)).fetchone()
    if not row or not row["completion_photo"]:
        abort(404)
    return send_file(io.BytesIO(row["completion_photo"]),mimetype="image/jpeg")

@app.get("/api/track/<rid>/before")
def public_before(rid):
    with db() as c:
        row=c.execute("SELECT photo FROM reports WHERE id=%s AND public_pair AND status='Resolved' AND completion_photo IS NOT NULL",(rid.upper(),)).fetchone()
    if not row:
        abort(404)
    return send_file(io.BytesIO(row["photo"]),mimetype="image/jpeg")


@app.post("/api/track/<rid>/answer")
def answer(rid):
    data=request.get_json()
    answer=str(data.get("answer","")).strip()
    if not 1<=len(answer)<=500:
        abort(400,"Enter up to 500 characters.")
    try:
        key=uuid.UUID(str(data.get("receipt")))
    except ValueError:
        abort(403,"Use the device that submitted this report.")
    with db() as c:
        saved=c.execute("""UPDATE reports SET citizen_answer=%s,analysis_pending=true,analysis='AI review pending',
            version=version+1 WHERE id=%s AND request_key=%s AND followup<>'' AND citizen_answer IS NULL
            AND status<>'Resolved' RETURNING id""",(answer,rid.upper(),key)).fetchone()
        if not saved:
            abort(409,"This device cannot answer this question or it is already closed.")
        event(c,rid,"Citizen supplied additional impact information.","followup",False)
    return jsonify(ok=True)
