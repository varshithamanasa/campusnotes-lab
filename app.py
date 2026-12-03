"""CampusNotes: a DELIBERATELY VULNERABLE web app for a class lab.
Never deploy this. It listens on your own computer only."""
import base64
import hashlib
import html
import os
import sqlite3
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

STUDENT_ID = os.environ.get("STUDENT_ID", "").strip().lower()
HOST = os.environ.get("LAB_HOST", "127.0.0.1")
PORT = int(os.environ.get("LAB_PORT", "8000"))
COURSE_SALT = "ethhack-final-v1"


def flag(task):
    digest = hashlib.sha256(f"{COURSE_SALT}:{STUDENT_ID}:{task}".encode()).hexdigest()
    return "FLAG{%s_%s}" % (task, digest[:12])


def build_db():
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.executescript("""
        CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT, password TEXT);
        CREATE TABLE notes(id INTEGER PRIMARY KEY, owner TEXT, body TEXT);
    """)
    db.executemany("INSERT INTO users(name,password) VALUES(?,?)",
                   [("admin", os.urandom(12).hex()), ("student", "welcome1")])
    db.executemany("INSERT INTO notes VALUES(?,?,?)", [
        (1001, "student", "Remember to finish the lab report."),
        (1002, "student", "Library books are due Friday."),
        (1003, "registrar", "Private: " + flag("idor")),
    ])
    db.commit()
    return db


DB = build_db()
SESSIONS = {}

# Pretend files held in memory. The app never reads your real disk.
FILES = {
    "public/syllabus.txt": "Week 1: scope and ethics. Week 2: recon.",
    "public/hours.txt": "Help desk: Mon-Fri 9 to 5.",
    "private/keys.txt": "Backup key: " + flag("traversal"),
}


class Lab(BaseHTTPRequestHandler):
    def send(self, body, status=200, headers=(), ctype="text/html"):
        if ctype == "text/html":
            body = ("<!doctype html><title>CampusNotes</title><h1>CampusNotes</h1>"
                    "<nav><a href='/'>Home</a> | <a href='/login'>Log in</a> | "
                    "<a href='/notes?id=1001'>My notes</a> | "
                    "<a href='/search'>Search</a> | "
                    "<a href='/download?file=syllabus.txt'>Syllabus</a></nav><hr>" + body)
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def cookies(self):
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        return {k: v.value for k, v in jar.items()}

    def user(self):
        return SESSIONS.get(self.cookies().get("session"))

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        path = url.path
        if path == "/":
            self.send("<p>Welcome. Test account: <code>student / welcome1</code></p>")
        elif path == "/robots.txt":
            self.send("User-agent: *\nDisallow: /old-staff-page\n", ctype="text/plain")
        elif path == "/old-staff-page":
            self.send("<p>Retired page, please delete.</p><!-- %s -->" % flag("recon"))
        elif path == "/login":
            self.send("<form method='post'>User <input name='name'> "
                      "Password <input name='password' type='password'> "
                      "<button>Log in</button></form>")
        elif path == "/dashboard":
            name = self.user()
            if not name:
                return self.send("<p>Please log in.</p>", 401)
            extra = "<p>%s</p>" % flag("sqli") if name == "admin" else ""
            self.send("<p>Signed in as %s</p>%s<p><a href='/staff'>Staff area</a></p>"
                      % (html.escape(name), extra))
        elif path == "/staff":
            if not self.user():
                return self.send("<p>Please log in.</p>", 401)
            try:
                role = base64.b64decode(self.cookies().get("prefs", "")).decode()
            except ValueError:
                role = ""
            if role == "role=staff":
                self.send("<p>Staff only: %s</p>" % flag("cookie"))
            else:
                self.send("<p>Staff only. Your role does not allow this.</p>", 403)
        elif path == "/notes":
            if not self.user():
                return self.send("<p>Please log in.</p>", 401)
            try:
                note_id = int(q.get("id", "0"))
            except ValueError:
                note_id = 0
            row = DB.execute("SELECT owner, body FROM notes WHERE id=?", (note_id,)).fetchone()
            if row:
                self.send("<p><b>%s</b>: %s</p>" % (html.escape(row[0]), html.escape(row[1])))
            else:
                self.send("<p>No such note.</p>", 404)
        elif path == "/search":
            term = q.get("q", "")
            self.send("<form><input name='q'><button>Search</button></form>"
                      "<p>No results for %s</p>" % term)  # intentionally not escaped
        elif path == "/download":
            name = os.path.normpath("public/" + q.get("file", ""))
            if name in FILES:
                self.send(FILES[name], ctype="text/plain")
            else:
                self.send("File not found: public/ holds syllabus.txt and hours.txt. "
                          "Staff keep keys.txt elsewhere.", 404, ctype="text/plain")
        else:
            self.send("<p>Not found.</p>", 404)

    def do_POST(self):
        if urlparse(self.path).path != "/login":
            return self.send("<p>Not found.</p>", 404)
        length = min(int(self.headers.get("Content-Length", 0)), 4096)
        form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode()).items()}
        query = ("SELECT name FROM users WHERE name='%s' AND password='%s'"
                 % (form.get("name", ""), form.get("password", "")))  # intentionally unsafe
        try:
            row = DB.execute(query).fetchone()
        except (sqlite3.Error, sqlite3.Warning) as err:
            return self.send("<p>Database error: %s</p>" % html.escape(str(err)), 500)
        if not row:
            return self.send("<p>Wrong user name or password.</p>", 401)
        token = os.urandom(16).hex()
        SESSIONS[token] = row[0]
        prefs = base64.b64encode(b"role=student").decode()
        self.send_response(302)
        self.send_header("Location", "/dashboard")
        self.send_header("Set-Cookie", "session=%s; Path=/" % token)
        self.send_header("Set-Cookie", "prefs=%s; Path=/" % prefs)
        self.send_header("Content-Length", "0")
        self.end_headers()


if __name__ == "__main__":
    if not STUDENT_ID:
        raise SystemExit("Set your ID first, for example:  STUDENT_ID=jdoe1 python3 app.py")
    print(f"Lab running at http://{HOST}:{PORT} for {STUDENT_ID}. Ctrl+C to stop.")
    ThreadingHTTPServer((HOST, PORT), Lab).serve_forever()
