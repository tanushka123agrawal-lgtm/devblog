"""DevBlog's WSGI app. Local demo: python server.py."""
import argparse
import json
import mimetypes
import os
import re
import sqlite3
from pathlib import Path
from wsgiref.simple_server import make_server

PUBLIC = Path(__file__).resolve().parent / "public"
STATIC = {"/": "index.html", "/index.html": "index.html", "/styles.css": "styles.css",
          "/app.js": "app.js", "/articles.js": "articles.js"}
MAX_BODY = 2048
EMAIL_FORMAT = re.compile(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+", re.I)
HEADERS = [
    ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "same-origin"),
    ("Content-Security-Policy", "default-src 'self'; base-uri 'none'; object-src 'none'; "
     "frame-ancestors 'none'; form-action 'self'")
]


def normalize_email(value):
    if not isinstance(value, str):
        raise ValueError("Enter a valid email address.")
    email = value.strip().lower()
    if len(email) > 254 or not EMAIL_FORMAT.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    local, domain = email.split("@", 1)
    if len(local) > 64 or local.startswith(".") or local.endswith(".") or ".." in local:
        raise ValueError("Enter a valid email address.")
    if any(len(part) > 63 or part.startswith("-") or part.endswith("-") for part in domain.split(".")):
        raise ValueError("Enter a valid email address.")
    return email


def create_app(database, allowed_origin=None):
    database = Path(database)
    database.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with sqlite3.connect(database) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS subscriptions (
            email TEXT NOT NULL PRIMARY KEY,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
        )""")

    def app(env, start_response):
        method = env["REQUEST_METHOD"]
        path = env.get("PATH_INFO", "/")

        def respond(status, body, content_type, extra=()):
            start_response(status, HEADERS + [
                ("Content-Type", content_type), ("Content-Length", str(len(body))),
                ("Cache-Control", "no-store" if path.startswith("/api/") else "no-cache")
            ] + list(extra))
            return [] if method == "HEAD" else [body]

        def json_response(status, obj, extra=()):
            return respond(status, json.dumps(obj).encode(), "application/json; charset=utf-8", extra)

        if path == "/api/health":
            if method not in {"GET", "HEAD"}:
                return json_response("405 Method Not Allowed", {"error": "Use GET."}, [("Allow", "GET, HEAD")])
            try:
                with sqlite3.connect(database) as conn:
                    conn.execute("SELECT 1 FROM subscriptions LIMIT 1").fetchone()
            except sqlite3.Error:
                return json_response("503 Service Unavailable", {"status": "unavailable"})
            return json_response("200 OK", {"status": "ok"})
        if path == "/api/subscribe":
            if method != "POST":
                return json_response("405 Method Not Allowed", {"error": "Use POST."}, [("Allow", "POST")])
            if env.get("HTTP_ORIGIN"):
                origin = allowed_origin or f'{env["wsgi.url_scheme"]}://{env.get("HTTP_HOST")}'
                if env["HTTP_ORIGIN"] != origin:
                    return json_response("403 Forbidden", {"error": "Request origin not allowed."})
            media_type = env.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower()
            if media_type != "application/json":
                return json_response("415 Unsupported Media Type", {"error": "Send JSON."})
            try:
                count = int(env.get("CONTENT_LENGTH", ""))
                if count <= 0:
                    raise ValueError
            except ValueError:
                return json_response("400 Bad Request", {"error": "A JSON request body is required."})
            if count > MAX_BODY:
                return json_response("413 Content Too Large", {"error": "Request body too large."})
            try:
                payload = json.loads(env["wsgi.input"].read(count).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
                return json_response("400 Bad Request", {"error": "Send a valid JSON object."})
            try:
                if not isinstance(payload, dict):
                    raise ValueError("Send a valid JSON object.")
                email = normalize_email(payload.get("email"))
            except ValueError as error:
                return json_response("400 Bad Request", {"error": str(error)})
            try:
                with sqlite3.connect(database, timeout=3) as conn:
                    conn.execute("INSERT INTO subscriptions(email) VALUES (?) ON CONFLICT(email) DO NOTHING", (email,))
            except sqlite3.Error:
                return json_response("503 Service Unavailable", {"error": "Signup is temporarily unavailable."})
            # Do not reveal whether this email address was already present.
            return json_response("200 OK", {"message": "You're on the demo signup list."})
        if path in STATIC:
            if method not in {"GET", "HEAD"}:
                return json_response("405 Method Not Allowed", {"error": "Use GET."}, [("Allow", "GET, HEAD")])
            filename = PUBLIC / STATIC[path]
            content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
            return respond("200 OK", filename.read_bytes(), f"{content_type}; charset=utf-8")
        return json_response("404 Not Found", {"error": "Not found."})

    return app


def production_app():
    return create_app(os.environ["DEVBLOG_DB"], os.environ["DEVBLOG_ORIGIN"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=8000, type=int)
    parser.add_argument("--db", default="data/devblog.sqlite3")
    args = parser.parse_args()
    previous_umask = os.umask(0o077)
    try:
        with make_server("127.0.0.1", args.port, create_app(args.db)) as http:
            print(f"Open http://127.0.0.1:{http.server_port}", flush=True)
            http.serve_forever()
    finally:
        os.umask(previous_umask)


if __name__ == "__main__":
    main()
