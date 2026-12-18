from array import array
from math import sqrt
from pathlib import Path
import subprocess

BINARY=Path(__file__).resolve().parents[1]/".venv-native"/"visual-features"


def encode(photo):
    result=subprocess.run([str(BINARY)],input=bytes(photo),capture_output=True,timeout=30,check=True)
    vector=array("f")
    vector.frombytes(result.stdout)
    length=sqrt(sum(x*x for x in vector))
    if not length or not 0<len(vector)<=8192:
        raise ValueError("Invalid image descriptor")
    return array("f",(x/length for x in vector)).tobytes()


def distance(first,second):
    a=array("f");a.frombytes(bytes(first))
    b=array("f");b.frombytes(bytes(second))
    if len(a)!=len(b) or not a:
        return None
    return max(0,1-sum(x*y for x,y in zip(a,b)))


def index_next(conn):
    if not BINARY.is_file():
        return False
    row=conn.execute("""SELECT id,photo FROM reports WHERE embedding IS NULL
        AND (embedding_retry IS NULL OR embedding_retry<now()-interval '1 day')
        ORDER BY created DESC LIMIT 1""").fetchone()
    if not row:
        return False
    try:
        vector=encode(row["photo"])
    except (OSError,subprocess.SubprocessError,ValueError):
        conn.execute("UPDATE reports SET embedding_retry=now() WHERE id=%s",(row["id"],))
    else:
        conn.execute("UPDATE reports SET embedding=%s WHERE id=%s",(vector,row["id"]))
    return True
