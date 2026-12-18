from flask import abort, session


def staff(c, admin=False):
    user = c.execute("""SELECT id,username,role,department_id FROM staff
        WHERE id=%s AND active AND session_version=%s""",(session.get("uid"),session.get("version"))).fetchone()
    if not user:
        abort(401,"Sign in to the municipal workspace.")
    if admin and user["role"] != "admin":
        abort(403,"Administrator access required.")
    return user


def scope(user):
    if user["role"] == "admin":
        return "TRUE", ()
    return "r.department_id=%s", (user["department_id"],)
