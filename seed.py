"""Optional fictional data; never called by startup."""
import io
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw
from backend.store import db, migrate

CASES=[
 ("001","Road damage","Roads","Under review","High","A pothole narrows access to the school gate.",21.192,81.346),
 ("002","Road damage","Roads","Submitted","Normal","A second view of the damaged lane.",21.1923,81.3462),
 ("003","Electrical issue","Electrical","Under review","Urgent","A damaged pole leans towards a footpath.",21.185,81.337),
 ("004","Waste","Sanitation","Resolved","Normal","Overflowing bins at a collection point.",21.203,81.353),
 ("005","Drainage","Drainage","Submitted","High","Water covers a pedestrian crossing.",21.196,81.359),
 ("006","Streetlight","Electrical","Under review","Normal","A resident reports a dark junction.",21.199,81.341),
]


def fixture(label):
    image=Image.new("RGB",(640,320),"#e0ebe8")
    draw=ImageDraw.Draw(image)
    draw.text((28,90),"FICTIONAL DEMO RECORD",fill="#174a46",font_size=26)
    draw.text((28,145),label,fill="#193042",font_size=38)
    buf=io.BytesIO();image.save(buf,"JPEG")
    return buf.getvalue()


def seed():
    migrate()
    with db() as c:
        for index,(suffix,category,dept,status,priority,note,lat,lon) in enumerate(CASES):
            rid="DEMO-CL-"+suffix
            start=datetime.now(timezone.utc)-timedelta(days=6-index)
            end=start+timedelta(hours=18) if status=="Resolved" else None
            summary="Collection crew removed the waste." if end else None
            department=c.execute("SELECT id FROM departments WHERE name=%s",(dept,)).fetchone()
            saved=c.execute("""INSERT INTO reports(id,created,category,department_id,status,priority,note,
                lat,lon,impact,photo,demo,description,analysis,resolved_at,resolution)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true,%s,'Fictional demonstration',%s,%s)
                ON CONFLICT(id) DO NOTHING RETURNING id""",(rid,start,category,department["id"] if department else None,status,priority,
                note,lat,lon,{"High":"Access blocked","Urgent":"Immediate danger","Normal":"Local inconvenience"}[priority],
                fixture(category),note,end,summary)).fetchone()
            if not saved:
                continue
            for at,kind,text in [(start,"submission","Demo report received."),(end,"resolution",summary)]:
                if at:
                    c.execute("INSERT INTO events(report_id,at,kind,body,public) VALUES (%s,%s,%s,%s,true)",(rid,at,kind,text))
    print("Fictional DEMO-CL cases are available. Existing cases were preserved.")


if __name__=="__main__":
    seed()
