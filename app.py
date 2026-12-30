import os
import hmac
import hashlib
import secrets
import sqlite3
from datetime import datetime, timezone
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, abort
)
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("Set SECRET_KEY in the hosting provider's environment variables.")

app.config.update(
    SESSION_COOKIE_SECURE=True,       # HTTPS only in production
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=1800,
)

# Render runs the app behind one proxy. Trust only the single proxy hop.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
if not ADMIN_PASSWORD:
    raise RuntimeError("Set ADMIN_PASSWORD in the hosting provider's environment variables.")

DB_PATH = os.environ.get("DATABASE_PATH", "demo.db")


def connect_db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with connect_db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                demo_code TEXT NOT NULL,
                choice TEXT NOT NULL,
                ip_hash TEXT NOT NULL,
                user_agent TEXT NOT NULL
            )
        """)


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


def require_csrf():
    submitted = request.form.get("_csrf", "")
    expected = session.get("_csrf", "")
    if not expected or not hmac.compare_digest(submitted, expected):
        abort(400, "Invalid form token")


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/submit")
def submit():
    require_csrf()
    # This endpoint accepts only a demo identifier and a training choice.
    # It intentionally has no fields or code paths for passwords, OTPs, or cookies.
    if request.form.get("consent") != "yes":
        flash("กรุณายืนยันความยินยอมก่อนส่งผลการทดสอบ")
        return redirect(url_for("index"))

    code = request.form.get("demo_code", "").strip()[:40]
    choice = request.form.get("choice", "unknown")[:40]
    if not code:
        flash("กรุณาใส่ Demo Code")
        return redirect(url_for("index"))

    ip = request.remote_addr or "unknown"
    ip_hash = hashlib.sha256(ip.encode("utf-8")).hexdigest()[:16]
    ua = (request.headers.get("User-Agent") or "unknown")[:180]

    with connect_db() as con:
        con.execute(
            """INSERT INTO events(created_at,demo_code,choice,ip_hash,user_agent)
               VALUES(?,?,?,?,?)""",
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                code, choice, ip_hash, ua
            ),
        )
    return render_template("thanks.html", code=code)


@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        require_csrf()
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if (
            hmac.compare_digest(username, ADMIN_USERNAME)
            and hmac.compare_digest(password, ADMIN_PASSWORD)
        ):
            session.clear()
            session["is_admin"] = True
            session.permanent = True
            return redirect(url_for("admin"))
        flash("ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง")
    return render_template("login.html")


@app.post("/admin/logout")
@admin_required
def logout():
    require_csrf()
    session.clear()
    return redirect(url_for("index"))


@app.get("/admin")
@admin_required
def admin():
    with connect_db() as con:
        rows = con.execute(
            """SELECT id,created_at,demo_code,choice,ip_hash,user_agent
               FROM events ORDER BY id DESC LIMIT 100"""
        ).fetchall()
    return render_template("admin.html", rows=rows)


@app.post("/admin/clear")
@admin_required
def clear():
    require_csrf()
    with connect_db() as con:
        con.execute("DELETE FROM events")
    flash("ล้างข้อมูลการสาธิตแล้ว")
    return redirect(url_for("admin"))


@app.get("/health")
def health():
    return {"status": "ok"}


# Create the database when Gunicorn imports this module.
init_db()

if __name__ == "__main__":
    # Local development only. Production uses Gunicorn.
    app.run(host="127.0.0.1", port=5000, debug=False)
