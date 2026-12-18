"""Run via test.command in an isolated schema in the existing PostgreSQL service."""
import io
import os
import unittest
import uuid
from unittest.mock import patch
from PIL import Image

class Lifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql
        cls.schema="civic_test_"+uuid.uuid4().hex
        cls.original_options=os.environ.get("PGOPTIONS")
        with psycopg.connect() as c:
            c.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(cls.schema)))
        os.environ["PGOPTIONS"]="-c search_path="+cls.schema
        # Reproduce the earliest stored report layout before applying the real migration.
        with psycopg.connect() as c:
            c.execute("""CREATE TABLE reports (
                id text PRIMARY KEY, created timestamptz DEFAULT now(), category text NOT NULL,
                note text, impact text, priority text, status text DEFAULT 'Submitted',
                description text, analysis text, lat float8,lon float8,capture_lat float8,
                capture_lon float8,capture_time text,photo bytea NOT NULL)""")
            c.execute("INSERT INTO reports(id,category,priority,photo) VALUES ('LEGACY','Other','High',%s)",(b"old-photo",))
        from server import app
        from backend.store import migrate
        migrate()
        cls.app=app
        picture=Image.new("RGB",(24,24),"teal");out=io.BytesIO();picture.save(out,"JPEG");cls.jpeg=out.getvalue()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql
        if cls.original_options is None:
            os.environ.pop("PGOPTIONS",None)
        else:
            os.environ["PGOPTIONS"]=cls.original_options
        with psycopg.connect() as c:
            c.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(cls.schema)))

    def test_migrated_record(self):
        from backend.store import db
        self.assertEqual(self.app.test_client().get("/api/track/LEGACY").json["category"],"Other")
        with db() as c:
            row=c.execute("SELECT photo,priority,analysis_pending FROM reports WHERE id='LEGACY'").fetchone()
            self.assertEqual(bytes(row["photo"]),b"old-photo")
            self.assertEqual(row["priority"],"High")
            self.assertFalse(row["analysis_pending"])

    def test_lifecycle(self):
        from backend.store import db,migrate
        from assessment import Assessment
        from worker import review_next
        anon=self.app.test_client();admin=self.app.test_client()
        key=str(uuid.uuid4())
        def submit(key):
            return anon.post("/api/reports",data=dict(photo=(io.BytesIO(self.jpeg),"road.jpg"),
                request_key=key,category="Road damage",impact="Local inconvenience",lat="21.192",lon="81.34",
                capture_lat="21.191",capture_lon="81.339",accuracy="6",note="Only entrance blocked."))
        first=submit(key)
        self.assertEqual(first.status_code,201)
        rid=first.json["id"];root="/api/reports/"+rid
        self.assertEqual(submit(key).json["id"],rid)
        self.assertEqual(anon.get(root+"/photo").status_code,401)
        self.assertEqual(admin.post("/api/login",json=dict(username="admin",password=os.environ["OFFICER_PASSWORD"])).status_code,200)
        meta=admin.get("/api/workspace").json
        dep=meta["departments"][0]["id"];other=meta["departments"][1]["id"]
        for username,department in [("agent",dep),("outside",other)]:
            self.assertEqual(admin.post("/api/officers",json=dict(username=username,password="example-password",department_id=department)).status_code,200)
        accounts=admin.get("/api/workspace").json["officers"]
        uid=next(u["id"] for u in accounts if u["username"]=="agent")
        row=admin.get(root).json
        self.assertTrue(row["analysis_pending"])
        self.assertEqual((row["lat"],row["capture_lat"],row["capture_accuracy"]),(21.192,21.191,6))
        def update(client,**values):
            return client.patch(root,json=values)
        self.assertEqual(update(admin,status="Under review",priority="Urgent",internal_note="PRIVATE",department_id=dep).status_code,200)
        with db() as c, patch("worker.assess",return_value=Assessment("Pothole","Local AI recommendation","High","Citizen reports blocked access.")):
            self.assertTrue(review_next(c))
        row=admin.get(root).json
        self.assertEqual((row["priority"],row["suggested_priority"]),("Urgent","High"))
        agent=self.app.test_client();outsider=self.app.test_client()
        for client,name in [(agent,"agent"),(outsider,"outside")]:
            client.post("/api/login",json=dict(username=name,password="example-password"))
        self.assertEqual(outsider.get(root+"/photo").status_code,404)
        self.assertEqual(outsider.get("/api/reports").json,[])
        self.assertEqual(agent.post("/api/departments",json={"name":"New"}).status_code,403)
        self.assertEqual(update(agent,status="Assigned",assignee=uid).status_code,200)
        self.assertEqual(update(agent,status="In progress",public_note="Crew on site").status_code,200)
        self.assertEqual(update(agent,status="Resolved").status_code,400)
        self.assertEqual(agent.patch(root,data={"status":"Resolved","public_note":"Road repaired","completion":(io.BytesIO(self.jpeg),"after.jpg")}).status_code,200)
        public=anon.get("/api/track/"+rid)
        self.assertNotIn(b"PRIVATE",public.data);self.assertEqual(public.json["resolution"],"Road repaired")
        self.assertEqual(anon.get("/api/track/"+rid+"/completion").mimetype,"image/jpeg")
        self.assertEqual(update(agent,status="Under review",public_note="Surface cracked again").status_code,200)
        self.assertEqual(anon.get("/api/track/"+rid+"/completion").status_code,404)
        other_id=submit(str(uuid.uuid4())).json["id"]
        self.assertEqual(admin.post(root+"/link",json={"id":other_id}).status_code,200)
        self.assertIn(other_id,admin.get(root).json["links"])
        with db() as c, patch("worker.assess",return_value=Assessment("Road damage","Impact rule · AI unavailable","Normal","Citizen impact.")):
            review_next(c)
        self.assertEqual(admin.post("/api/reports/"+other_id+"/retry").status_code,200)
        migrate()
        self.assertEqual(self.app.test_client().get("/api/track/"+rid).json["id"],rid)
        with db() as c:
            c.execute("INSERT INTO reports(id,category,status,photo) VALUES ('OLD','Waste','Submitted',%s)",(self.jpeg,))
        self.assertEqual(anon.get("/api/track/OLD").json["timeline"][0]["kind"],"submission")
        self.assertEqual(admin.get("/api/export?category=Waste").status_code,200)
        self.assertEqual(admin.get("/api/analytics?category=Waste").json["open"],1)

    def test_optional_demo(self):
        from seed import seed
        seed()
        seed()
        admin=self.app.test_client()
        admin.post("/api/login",json=dict(username="admin",password=os.environ["OFFICER_PASSWORD"]))
        demo=admin.get("/api/reports?q=DEMO-CL-").json
        self.assertEqual(len(demo),6)
        self.assertTrue(all(row["demo"] for row in demo))
        stats=admin.get("/api/analytics?q=DEMO-CL-").json
        self.assertEqual((stats["open"],stats["urgent"],stats["median_hours"]),(5,1,18))
        self.assertEqual(admin.get("/api/reports?q=DEMO-CL-&from=2099-01-01").json,[])
        self.assertIn("DEMO-CL-002",[d["id"] for d in admin.get("/api/reports/DEMO-CL-001").json["duplicates"]])
        self.assertEqual(admin.get("/api/track/DEMO-CL-004").json["status"],"Resolved")

    def test_phone_portal_boundary(self):
        from werkzeug.test import Client
        from phone_app import citizen_app
        phone=Client(citizen_app)
        self.assertEqual(phone.get("/").headers["Location"],"/citizen")
        self.assertEqual(phone.get("/citizen").status_code,200)
        self.assertEqual(phone.get("/api/track/LEGACY").status_code,200)
        self.assertEqual(phone.post("/api/reports",data={}).status_code,400)
        for path in ("/municipal","/api/reports","/api/workspace"):
            self.assertEqual(phone.get(path).status_code,404)
        self.assertEqual(phone.post("/api/login",json={}).status_code,404)
        self.assertEqual(self.app.test_client().get("/municipal").status_code,200)

    def test_delete_requires_admin_and_exact_confirmation(self):
        from backend.store import db, event
        rid="REMOVE-TEST"
        with db() as c:
            c.execute("INSERT INTO reports(id,category,photo,completion_photo) VALUES (%s,'Other',%s,%s)",(rid,self.jpeg,self.jpeg))
            event(c,rid,"Original report",public=True)
            c.execute("INSERT INTO linked_reports VALUES ('LEGACY',%s)",(rid,))
        route="/api/reports/"+rid
        client=self.app.test_client()
        self.assertEqual(client.delete(route,json={"confirm_id":rid}).status_code,401)
        client.post("/api/login",json={"username":"admin","password":os.environ["OFFICER_PASSWORD"]})
        dep=client.get("/api/workspace").json["departments"][0]["id"]
        client.post("/api/officers",json={"username":"delete-check","password":"example-password","department_id":dep})
        officer=self.app.test_client()
        officer.post("/api/login",json={"username":"delete-check","password":"example-password"})
        self.assertEqual(officer.delete(route,json={"confirm_id":rid}).status_code,403)
        self.assertEqual(client.delete(route,json={"confirm_id":"LEGACY"}).status_code,400)
        self.assertEqual(client.get("/api/track/"+rid).status_code,200)
        self.assertEqual(client.delete(route,json={"confirm_id":rid}).status_code,200)
        self.assertEqual(client.get("/api/track/"+rid).status_code,404)
        self.assertEqual(client.get(route+"/photo").status_code,404)
        self.assertEqual(client.get("/api/track/LEGACY").status_code,200)
        with db() as c:
            self.assertFalse(c.execute("SELECT 1 FROM events WHERE report_id=%s",(rid,)).fetchone())
            self.assertFalse(c.execute("SELECT 1 FROM linked_reports WHERE second_id=%s",(rid,)).fetchone())

    def test_reporter_details_private_and_optional(self):
        citizen=self.app.test_client()
        admin=self.app.test_client()
        admin.post("/api/login",json={"username":"admin","password":os.environ["OFFICER_PASSWORD"]})
        def submit(**fields):
            return citizen.post("/api/reports",data=dict(photo=(io.BytesIO(self.jpeg),"image.jpg"),
                category="Drainage",impact="Access blocked",lat="21.2",lon="81.3",**fields))
        fields=dict(reporter_name="Sample Resident",reporter_phone="+91 90000 00000",reporter_email="resident@example.org")
        result=submit(share_details="yes",**fields)
        self.assertEqual(result.status_code,201)
        rid=result.json["id"]
        private=admin.get("/api/reports/"+rid)
        self.assertEqual(private.json["reporter"]["name"],fields["reporter_name"])
        self.assertEqual(private.json["reporter"]["email"],fields["reporter_email"])
        self.assertEqual(private.json["reporter"]["phone"],fields["reporter_phone"])
        self.assertEqual(citizen.get("/api/reports/"+rid).status_code,401)
        for path,client in [("/api/track/"+rid,citizen),("/api/reports",admin),("/api/export",admin)]:
            response=client.get(path)
            for value in fields.values():
                self.assertNotIn(value.encode(),response.data)
        anon=submit(**fields)
        self.assertTrue(all(v is None for v in admin.get("/api/reports/"+anon.json["id"]).json["reporter"].values()))
        self.assertEqual(submit(share_details="yes",reporter_name="Resident",reporter_phone="x").status_code,400)
        self.assertEqual(submit(share_details="yes",reporter_email="bad").status_code,400)

    def test_phone_place_lookup(self):
        from phone_app import citizen_app
        from backend.places import search
        from werkzeug.test import Client
        phone=Client(citizen_app)
        search.cache_clear()
        response=b'{"features":[{"geometry":{"coordinates":[81.3,21.2]},"properties":{"name":"Market","city":"Bhilai"}}]}'
        with patch("backend.places.urlopen",return_value=io.BytesIO(response)):
            self.assertEqual(phone.get("/api/places?q=Market").json,[dict(lat=21.2,lon=81.3,label="Market, Bhilai")])
        self.assertEqual(phone.get("/api/places?q=x").status_code,400)
        with patch("backend.places.urlopen",side_effect=TimeoutError):
            self.assertEqual(phone.get("/api/places?q=Other").status_code,503)
        search.cache_clear()

    def test_upgrade_assistance_and_public_photos(self):
        from assessment import Assessment
        from backend.store import db
        from worker import review_next, assist_next, repair_next
        from werkzeug.test import Client
        from phone_app import citizen_app
        anon=self.app.test_client()
        phone=Client(citizen_app)
        admin=self.app.test_client()
        admin.post("/api/login",json={"username":"admin","password":os.environ["OFFICER_PASSWORD"]})
        receipt=str(uuid.uuid4())
        def submit(key):
            return anon.post("/api/reports",data=dict(photo=(io.BytesIO(self.jpeg),"scene.jpg"),request_key=key,
                category="Streetlight",impact="Local inconvenience",lat="19",lon="78")).json["id"]
        rid=submit(receipt)
        root="/api/reports/"+rid
        tracking="/api/track/"+rid
        review=Assessment("Dark junction","Local AI recommendation","High","Citizen observation.",
                          "Electrical","Streetlight issue.","Is the entire junction dark?")
        with db() as c, patch("worker.assess",return_value=review):
            # Other integration cases may have older pending jobs in this isolated schema.
            while review_next(c):
                pass
        self.assertEqual(admin.get(root).json["suggested_team"],"Electrical")
        self.assertIsNone(phone.get(tracking).json["followup"])
        self.assertEqual(phone.get(tracking,headers={"X-Civic-Receipt":receipt}).json["followup"],review.question)
        self.assertNotEqual(phone.post(tracking+"/answer",json={"answer":"Yes","receipt":str(uuid.uuid4())}).status_code,200)
        self.assertEqual(phone.post(tracking+"/answer",json={"answer":"Both sides are dark","receipt":receipt}).status_code,200)
        self.assertEqual(phone.post(tracking+"/answer",json={"answer":"Again","receipt":receipt}).status_code,409)
        self.assertEqual(admin.get(root).json["citizen_answer"],"Both sides are dark")
        self.assertNotIn(b"Both sides",phone.get(tracking).data)
        second=submit(str(uuid.uuid4()))
        nearby=admin.get(root).json["duplicates"]
        self.assertEqual(nearby[0]["id"],second)
        self.assertEqual(nearby[0]["visual_distance"],0)
        self.assertEqual(anon.post(root+"/assist",json={"kind":"draft","action":"Crew visited"}).status_code,401)
        for request_data in [{"kind":"draft","action":"Crew visited"},{"kind":"match","related":second}]:
            job=admin.post(root+"/assist",json=request_data)
            self.assertEqual(job.status_code,202)
            result=root+"/assist/"+str(job.json["id"])
            self.assertIsNone(admin.get(result).json["result"])
            with db() as c,patch("worker.local_assist",return_value="Inconclusive."),patch("worker.draft_from_actions",return_value="Crew visited."):
                self.assertTrue(assist_next(c))
            self.assertIn(admin.get(result).json["result"],("Inconclusive.","Crew visited."))
            self.assertEqual(phone.get(result).status_code,404)
        self.assertNotIn(b"Crew visited",anon.get(tracking).data)
        self.assertEqual(admin.get(root).json["links"],[])
        with db() as c:
            c.execute("UPDATE reports SET status='In progress' WHERE id=%s",(rid,))
        def close(approve):
            return admin.patch(root,data={"status":"Resolved","public_note":"Lamp restored",
                "approve_pair":approve,"completion":(io.BytesIO(self.jpeg),"repaired.jpg")})
        self.assertEqual(close("no").status_code,200)
        self.assertEqual(anon.get(tracking+"/before").status_code,404)
        self.assertEqual(admin.get(root+"/completion").status_code,200)
        self.assertTrue(admin.get(root).json["repair_pending"])
        with db() as c,patch("worker.local_assist",return_value="Comparison inconclusive."):
            self.assertTrue(repair_next(c))
        self.assertEqual(admin.get(root).json["repair_review"],"Comparison inconclusive.")
        for status in ("Under review","In progress"):
            # A second closure verifies explicit pair approval and subsequent withdrawal.
            if status=="Under review":
                self.assertEqual(admin.patch(root,json={"status":status,"public_note":"Needs inspection."}).status_code,200)
            else:
                with db() as c:c.execute("UPDATE reports SET status=%s WHERE id=%s",(status,rid))
        self.assertEqual(close("yes").status_code,200)
        self.assertEqual(phone.get(tracking+"/before").status_code,200)
        self.assertEqual(admin.patch(root,json={"status":"Under review","public_note":"Inspect again."}).status_code,200)
        self.assertEqual(phone.get(tracking+"/before").status_code,404)
