from math import radians, sin, cos, asin, sqrt
from statistics import median
from collections import Counter

STATES=("Submitted","Under review","Assigned","In progress","Resolved")


def transition(old,new,department,assignee,note):
    if new not in STATES:
        return "Unknown status."
    if old==new:
        return None
    if old=="Resolved":
        if new!="Under review" or not note:
            return "Reopen under review and provide a reason."
    elif STATES.index(new)!=STATES.index(old)+1:
        return "Move the case forward one stage at a time."
    if new=="Assigned" and not (department and assignee):
        return "Choose a department and officer to assign this case."
    if new=="Resolved" and not note:
        return "Enter a public resolution summary."
    return None


def distance(a,b):
    y1,y2=map(radians,(a["lat"],b["lat"]))
    dy=y2-y1
    dx=radians(b["lon"]-a["lon"])
    return 12742000*asin(sqrt(min(1,sin(dy/2)**2+cos(y1)*cos(y2)*sin(dx/2)**2)))


def metrics(rows,resolutions):
    durations=[(r["resolved_at"]-r["created"]).total_seconds()/3600 for r in rows if r["resolved_at"]]
    return dict(open=sum(r["status"]!="Resolved" for r in rows),
        urgent=sum(r["priority"]=="Urgent" and r["status"]!="Resolved" for r in rows),
        departments=Counter(r["department"] or "Unassigned" for r in rows),
        categories=Counter(r["category"] for r in rows),
        submitted=Counter(r["created"].date().isoformat() for r in rows),
        resolved=Counter(r["at"].date().isoformat() for r in resolutions),
        median_hours=round(median(durations),2) if durations else None)
