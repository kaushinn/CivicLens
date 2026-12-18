import csv
import io
from datetime import date, timedelta

from flask import Blueprint, Response, abort, jsonify, request, send_file, session
from psycopg.errors import UniqueViolation
from werkzeug.security import check_password_hash, generate_password_hash

from assessment import PRIORITIES
import re
from .visual import distance as embedding_distance
from .assistance import visual_distance
from .auth import scope, staff
from .media import photograph
from .store import db, event
from .workflow import distance, metrics, transition

municipal = Blueprint("municipal",__name__,url_prefix="/api")
FIELDS = """r.id,r.created,r.category,r.note,r.impact,r.priority,r.status,r.description,r.analysis,
    r.suggested_priority,r.priority_reason,r.analysis_pending,r.lat,r.lon,r.capture_lat,r.capture_lon,
    r.capture_accuracy,r.capture_time,r.department_id,r.assignee,r.resolved_at,r.resolution,r.demo,
    r.version,d.name AS department,s.username AS officer"""
JOINS = " FROM reports r LEFT JOIN departments d ON r.department_id=d.id LEFT JOIN staff s ON r.assignee=s.id "


def one(c,user,rid,lock=False):
    where,args=scope(user)
    row=c.execute("SELECT "+FIELDS+JOINS+" WHERE r.id=%s AND "+where+(" FOR UPDATE OF r" if lock else ""),
                  (rid,*args)).fetchone()
    if not row:
        abort(404,"Case not found in your workspace.")
    return row


def filters(user,time_column):
    where,args=scope(user)
    clauses=[where]
    args=list(args)
    for key in ("category","priority","status","department_id"):
        if request.args.get(key):
            clauses.append("r."+key+"::text=%s")
            args.append(request.args[key])
    if request.args.get("q"):
        clauses.append("(r.id ILIKE %s OR r.note ILIKE %s OR r.category ILIKE %s)")
        args.extend(["%"+request.args["q"]+"%"]*3)
    for name,op in (("from",">="),("to","<")):
        if request.args.get(name):
            try:
                day=date.fromisoformat(request.args[name])
            except ValueError:
                abort(400,"Invalid date filter.")
            clauses.append(time_column+op+"%s")
            args.append(day+timedelta(days=name=="to"))
    return " AND ".join(clauses),args


def queue(c,user):
    where,args=filters(user,"r.created")
    return c.execute("SELECT "+FIELDS+JOINS+" WHERE "+where+
        " ORDER BY CASE r.priority WHEN 'Urgent' THEN 0 WHEN 'High' THEN 1 ELSE 2 END,r.created DESC",args).fetchall()


@municipal.post("/login")
def login():
    data=request.get_json()
    with db() as c:
        row=c.execute("SELECT * FROM staff WHERE username=%s AND active",
                      (str(data.get("username","admin")).strip().lower(),)).fetchone()
    if not row or not check_password_hash(row["password_hash"],str(data.get("password",""))):
        abort(401,"Incorrect username or password.")
    session.clear()
    session.update(uid=row["id"],version=row["session_version"])
    return jsonify(ok=True)


@municipal.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@municipal.get("/workspace")
def workspace():
    with db() as c:
        user=staff(c)
        return jsonify(user=user,departments=c.execute("SELECT * FROM departments ORDER BY name").fetchall(),
             officers=c.execute("""SELECT id,username,department_id,active FROM staff WHERE role='officer'
                 AND (%s OR department_id=%s) ORDER BY username""",(user["role"]=="admin",user["department_id"])).fetchall())


@municipal.post("/departments")
def departments():
    data=request.get_json()
    name=str(data.get("name","")).strip()
    if not 1<=len(name)<=80:
        abort(400,"Enter a department name (1–80 characters).")
    with db() as c:
        staff(c,True)
        try:
            if data.get("id"):
                if not c.execute("UPDATE departments SET name=%s WHERE id=%s",(name,data["id"])).rowcount:
                    abort(404)
            else:
                c.execute("INSERT INTO departments(name) VALUES (%s)",(name,))
        except UniqueViolation:
            abort(409,"Department already exists.")
    return jsonify(ok=True)


@municipal.post("/officers")
def officers():
    data=request.get_json()
    with db() as c:
        staff(c,True)
        username=str(data.get("username","")).strip().lower()
        password=data.get("password","")
        dep=data.get("department_id")
        if not username or len(username)>80 or not c.execute("SELECT id FROM departments WHERE id=%s",(dep,)).fetchone():
            abort(400,"Choose a department and username.")
        if (password or not data.get("id")) and len(password)<10:
            abort(400,"Use a password of at least 10 characters.")
        hashed=generate_password_hash(password) if password else None
        try:
            if data.get("id"):
                if not c.execute("""UPDATE staff SET username=%s,department_id=%s,active=%s,
                    password_hash=coalesce(%s,password_hash),session_version=session_version+1
                    WHERE id=%s AND role='officer'""",(username,dep,data.get("active",True),hashed,data["id"])).rowcount:
                    abort(404)
            else:
                c.execute("INSERT INTO staff(username,department_id,password_hash,role,active) VALUES (%s,%s,%s,'officer',%s)",
                          (username,dep,hashed,data.get('active',True)))
        except UniqueViolation:
            abort(409,"Username is already in use.")
    return jsonify(ok=True)


@municipal.get("/reports")
def reports():
    with db() as c:
        return jsonify(queue(c,staff(c)))


def candidates(c,user,row):
    if row["lat"] is None or row["lon"] is None:
        return []
    where,args=scope(user)
    matches=c.execute("""SELECT r.id,r.lat,r.lon,r.created,r.category,r.visual_key,r.visual_terms,r.embedding FROM reports r WHERE r.id<>%s
        AND r.lat IS NOT NULL AND r.lon IS NOT NULL AND r.category=%s AND r.created BETWEEN %s::timestamptz-interval '7 days'
        AND %s::timestamptz+interval '7 days' AND """+where,(row["id"],row["category"],row["created"],row["created"],*args)).fetchall()
    for m in matches:
        m["meters"]=round(distance(row,m))
    nearby=[m for m in matches if m["meters"]<=150]
    def words(text):
        return set(re.findall(r"[a-z]{3,}",text or ""))-{"the","and","with","photo","visible"}
    original=words(row.get("visual_terms"))
    for m in nearby:
        vector=m.pop("embedding")
        m["embedding_distance"]=embedding_distance(row["embedding"],vector) if row.get("embedding") and vector else None
        other=words(m.pop("visual_terms"))
        m["content_distance"]=1-len(original & other)/len(original | other) if original and other else None
        key=m.pop("visual_key")
        m["visual_distance"]=visual_distance(row["visual_key"],key) if row.get("visual_key") and key else None
    def rank(match):
        apple,ai,pixels=(match[k] for k in ("embedding_distance","content_distance","visual_distance"))
        if apple is not None:
            return (0,apple,match["meters"])
        if ai is not None:
            return (1,0.65*ai+0.35*(pixels if pixels is not None else ai),match["meters"])
        return (2,pixels if pixels is not None else 2,match["meters"])
    return sorted(nearby,key=rank)


@municipal.get("/reports/<rid>")
def detail(rid):
    with db() as c:
        user=staff(c)
        row=one(c,user,rid)
        row.update(c.execute("""SELECT suggested_team,team_reason,followup,citizen_answer,public_pair,repair_review,
            repair_pending,visual_key,visual_terms,embedding,completion_photo IS NOT NULL AS has_completion FROM reports WHERE id=%s""",(rid,)).fetchone())
        row["reporter"]=c.execute("""SELECT reporter_name AS name,reporter_phone AS phone,reporter_email AS email
            FROM reports WHERE id=%s""",(rid,)).fetchone()
        row["history"]=c.execute("""SELECT at,body,kind,public,username AS actor FROM events e
            LEFT JOIN staff s ON s.id=e.actor WHERE report_id=%s ORDER BY at,e.id""",(rid,)).fetchall()
        row["duplicates"]=candidates(c,user,row)
        row.pop("embedding",None);row.pop("visual_key",None)
        where,args=scope(user)
        row["links"]=[x["id"] for x in c.execute("""SELECT r.id FROM linked_reports l JOIN reports r
            ON r.id=CASE WHEN first_id=%s THEN second_id ELSE first_id END
            WHERE %s IN (first_id,second_id) AND """+where,(rid,rid,*args))]
        return jsonify(row)


@municipal.post("/reports/<rid>/link")
def link(rid):
    target=request.get_json().get("id")
    with db() as c:
        user=staff(c)
        row=one(c,user,rid)
        if target not in [m["id"] for m in candidates(c,user,row)]:
            abort(400,"Choose a suggested nearby report.")
        if c.execute("INSERT INTO linked_reports VALUES (%s,%s) ON CONFLICT DO NOTHING",sorted((rid,target))).rowcount:
            event(c,rid,"Linked to "+target,actor=user["id"])
            event(c,target,"Linked to "+rid,actor=user["id"])
    return jsonify(ok=True)


@municipal.post("/reports/<rid>/retry")
def retry(rid):
    with db() as c:
        user=staff(c)
        row=one(c,user,rid,True)
        if row["analysis_pending"] or not (row["analysis"] or "").startswith("Impact rule"):
            abort(409,"Only an unsuccessful AI review can be retried.")
        c.execute("UPDATE reports SET analysis_pending=true,analysis='AI review pending' WHERE id=%s",(rid,))
        event(c,rid,"Retried local AI analysis.",actor=user["id"])
    return jsonify(ok=True)


@municipal.get("/reports/<rid>/photo")
def photo(rid):
    with db() as c:
        one(c,staff(c),rid)
        data=c.execute("SELECT photo FROM reports WHERE id=%s",(rid,)).fetchone()["photo"]
    return send_file(io.BytesIO(data),mimetype="image/jpeg")


@municipal.patch("/reports/<rid>")
def update(rid):
    data=request.get_json() if request.is_json else request.form
    with db() as c:
        user=staff(c)
        row=one(c,user,rid,True)
        if str(data.get("version",row["version"]))!=str(row["version"]):
            abort(409,"This case changed. Refresh and review your update.")
        def ident(key):
            value=data.get(key,row[key])
            if value in (None,""):
                return None
            try:
                return int(value)
            except (TypeError,ValueError):
                abort(400,"Invalid assignment.")
        dep,assignee=ident("department_id"),ident("assignee")
        if user["role"]!="admin" and dep!=user["department_id"]:
            abort(403,"Department reassignment requires an administrator.")
        if dep and not c.execute("SELECT 1 FROM departments WHERE id=%s",(dep,)).fetchone():
            abort(400,"Unknown department.")
        if assignee and not c.execute("""SELECT 1 FROM staff WHERE id=%s AND department_id=%s
                AND role='officer' AND active""",(assignee,dep)).fetchone():
            abort(400,"Select an active officer in this department.")
        priority,status=data.get("priority",row["priority"]),data.get("status",row["status"])
        public=str(data.get("public_note","")).strip()[:2000]
        internal=str(data.get("internal_note","")).strip()[:2000]
        error=transition(row["status"],status,dep,assignee,public)
        if error or priority not in PRIORITIES:
            abort(400,error or "Unknown priority.")
        if status in ("Assigned","In progress") and (dep,assignee)!=(row["department_id"],row["assignee"]) and not (dep and assignee):
            abort(400,"An active assignment requires a department and officer.")
        closing=status=="Resolved" and row["status"]!="Resolved"
        reopening=row["status"]=="Resolved" and status!="Resolved"
        upload=request.files.get("completion")
        if upload and not closing:
            abort(400,"Add a completion photo when resolving a case.")
        image=photograph(upload) if upload else None
        c.execute("""UPDATE reports SET status=%s,priority=%s,department_id=%s,assignee=%s,
            officer_reviewed=officer_reviewed OR %s,version=version+1,
            resolved_at=CASE WHEN %s THEN now() WHEN %s THEN NULL ELSE resolved_at END,
            resolution=CASE WHEN %s THEN %s WHEN %s THEN NULL ELSE resolution END,
            completion_photo=CASE WHEN %s OR %s THEN %s ELSE completion_photo END WHERE id=%s""",
            (status,priority,dep,assignee,"priority" in data,closing,reopening,closing,public,reopening,closing,reopening,image,rid))
        if closing or reopening:
            c.execute("""UPDATE reports SET public_pair=%s,repair_pending=%s,repair_review=NULL WHERE id=%s""",
                      (bool(closing and image and data.get("approve_pair")=="yes"),bool(closing and image),rid))
        if row["status"]!=status:
            event(c,rid,"Status changed to "+status+".","resolution" if closing else "status",True,user["id"])
        if public:
            event(c,rid,public,"update",True,user["id"])
        if internal:
            event(c,rid,internal,"internal",False,user["id"])
        for field,value in (("department_id",dep),("assignee",assignee),("priority",priority)):
            if row[field]!=value:
                event(c,rid,f"{field}: {row[field]} → {value}","audit",False,user["id"])
    return jsonify(ok=True)


@municipal.get("/analytics")
def analytics():
    with db() as c:
        user=staff(c)
        rows=queue(c,user)
        where,args=filters(user,"e.at")
        closed=c.execute("SELECT e.at FROM events e JOIN reports r ON e.report_id=r.id WHERE e.kind='resolution' AND "+where,args).fetchall()
        return jsonify(metrics(rows,closed))


@municipal.get("/export")
def export():
    with db() as c:
        rows=queue(c,staff(c))
    selected=request.args.get("view")
    if selected=="Unassigned":
        rows=[r for r in rows if not r["assignee"] and r["status"]!="Resolved"]
    elif selected=="Urgent open":
        rows=[r for r in rows if r["priority"]=="Urgent" and r["status"]!="Resolved"]
    elif selected=="Resolved":
        rows=[r for r in rows if r["status"]=="Resolved"]
    out=io.StringIO()
    writer=csv.writer(out)
    keys=("id","demo","created","category","status","priority","department","officer","resolved_at")
    writer.writerow(keys)
    for row in rows:
        values=[str(row[k]) if row[k] is not None else "" for k in keys]
        writer.writerow(["'"+v if v.startswith(("=","+","-","@","\t","\r")) else v for v in values])
    return Response(out.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=civiclens-cases.csv"})


@municipal.delete("/reports/<rid>")
def delete_report(rid):
    with db() as c:
        user = staff(c, admin=True)
        one(c, user, rid, lock=True)
        confirmation = request.get_json(silent=True)
        if not isinstance(confirmation, dict) or confirmation.get("confirm_id") != rid:
            abort(400, "Enter the report's tracking ID to confirm deletion.")
        c.execute("DELETE FROM linked_reports WHERE first_id=%s OR second_id=%s", (rid, rid))
        c.execute("DELETE FROM events WHERE report_id=%s", (rid,))
        c.execute("DELETE FROM reports WHERE id=%s", (rid,))
    return jsonify(deleted=rid)


@municipal.get("/reports/<rid>/completion")
def private_completion(rid):
    with db() as c:
        one(c,staff(c),rid)
        row=c.execute("SELECT completion_photo FROM reports WHERE id=%s",(rid,)).fetchone()
    if not row["completion_photo"]:
        abort(404)
    return send_file(io.BytesIO(row["completion_photo"]),mimetype="image/jpeg")


@municipal.post("/reports/<rid>/assist")
def request_assistance(rid):
    data=request.get_json()
    with db() as c:
        user=staff(c)
        row=one(c,user,rid,True)
        kind=data.get("kind")
        if kind=="repair":
            updated=c.execute("""UPDATE reports SET repair_pending=true,repair_review=NULL,version=version+1
                WHERE id=%s AND status='Resolved' AND completion_photo IS NOT NULL AND NOT repair_pending""",(rid,))
            if not updated.rowcount:
                abort(409,"A completed repair photo is required.")
            return jsonify(ok=True)
        if kind not in ("draft","match"):
            abort(400,"Unknown assistance request.")
        target=data.get("related") if kind=="match" else None
        note=str(data.get("action","")).strip() if kind=="draft" else ""
        if kind=="draft" and not 1<=len(note)<=1500:
            abort(400,"Enter an officer action (up to 1500 characters).")
        if kind=="match" and target not in [r["id"] for r in candidates(c,user,row)]:
            abort(400,"Select a nearby report in your workspace.")
        pending=c.execute("""SELECT id,kind,instruction,related_id FROM staff_ai_requests WHERE actor=%s AND report_id=%s
            AND result IS NULL LIMIT 1""",(user["id"],rid)).fetchone()
        if pending:
            if (kind,note,target)==(pending["kind"],pending["instruction"],pending["related_id"]):
                return jsonify(id=pending["id"]),202
            abort(409,"Your previous request for this case is still processing.")
        job=c.execute("""INSERT INTO staff_ai_requests(report_id,actor,kind,instruction,related_id)
            VALUES (%s,%s,%s,%s,%s) RETURNING id""",(rid,user["id"],kind,note,target)).fetchone()
    return jsonify(job),202


@municipal.get("/reports/<rid>/assist/<int:job>")
def assistance_result(rid,job):
    with db() as c:
        user=staff(c)
        one(c,user,rid)
        result=c.execute("SELECT result,related_id FROM staff_ai_requests WHERE id=%s AND report_id=%s AND actor=%s",
                         (job,rid,user["id"])).fetchone()
        if not result:
            abort(404)
        if result["related_id"]:
            one(c,user,result["related_id"])
    return jsonify(result=result["result"])
