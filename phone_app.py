"""Citizen-facing HTTPS entry point on the demonstration Wi-Fi."""
import re
from werkzeug.wrappers import Response
from werkzeug.utils import redirect
from server import app


def citizen_app(environ, start_response):
    path = environ.get("PATH_INFO", "")
    method = environ.get("REQUEST_METHOD")
    if path == "/":
        return redirect("/citizen")(environ, start_response)
    read = method in {"GET", "HEAD"} and (
        path in ("/api/places","/citizen-worker.js") or path.rstrip("/") == "/citizen" or path.startswith("/static/") or path.startswith("/api/track/"))
    submit = method == "POST" and (path == "/api/reports" or re.fullmatch(r"/api/track/CL-[0-9A-F]{16}/answer",path))
    if read or submit:
        return app(environ, start_response)
    return Response("Page not found", status=404)(environ, start_response)
