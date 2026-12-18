import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from werkzeug.security import generate_password_hash


def db():
    return psycopg.connect(row_factory=dict_row)


def migrate():
    with db() as c:
        c.execute("SELECT pg_advisory_xact_lock(184321)")
        c.execute(Path(__file__).with_name("schema.sql").read_text())
        if not c.execute("SELECT 1 FROM staff LIMIT 1").fetchone():
            for name in ("Roads", "Electrical", "Sanitation", "Drainage"):
                c.execute("INSERT INTO departments(name) VALUES (%s) ON CONFLICT DO NOTHING", (name,))
            c.execute("INSERT INTO staff(username,password_hash,role) VALUES ('admin',%s,'admin')",
                      (generate_password_hash(os.environ["OFFICER_PASSWORD"]),))


def event(c, rid, body, kind="note", public=False, actor=None):
    c.execute("INSERT INTO events(report_id,body,kind,public,actor) VALUES (%s,%s,%s,%s,%s)",
              (rid, body, kind, public, actor))
