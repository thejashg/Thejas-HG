import os
import re
import secrets
import sqlite3
import uuid
from datetime import date, datetime
from functools import wraps

from flask import (
    Flask,
    abort,
    g,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from fpdf import FPDF
from werkzeug.security import check_password_hash, generate_password_hash

DATABASE = os.environ.get("DATABASE_PATH", "users.db")
GENERATED_DIR = os.environ.get("GENERATED_DIR", "generated")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MAX_TITLE_LENGTH = 200
MAX_CONTENT_LENGTH = 10000
# Used to keep login timing similar for unknown emails.
DUMMY_HASH = generate_password_hash("dummy-password-for-timing")

app = Flask(__name__)

secret_key = os.environ.get("FLASK_SECRET_KEY")
if not secret_key:
    if os.environ.get("FLASK_ENV") == "production":
        raise RuntimeError("FLASK_SECRET_KEY must be set in production")
    secret_key = secrets.token_hex(32)
    app.logger.warning("FLASK_SECRET_KEY not set; using an ephemeral development key")
app.secret_key = secret_key

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "1") == "1",
    MAX_CONTENT_LENGTH=1 * 1024 * 1024,
)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DATABASE)
    try:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    password TEXT NOT NULL
                )"""
        )
        conn.commit()
    finally:
        conn.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "email" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return None
    expected = session.get("csrf_token")
    submitted = request.form.get("csrf_token", "")
    if not expected or not secrets.compare_digest(expected, submitted):
        abort(400)
    return None


@app.after_request
def set_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src https://fonts.gstatic.com; img-src 'self' data:",
    )
    return response


@app.route("/")
def home():
    return redirect(url_for("login"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not EMAIL_RE.match(email) or len(email) > 254:
            return render_template("signup.html", error="Enter a valid email address."), 400
        if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
            return (
                render_template(
                    "signup.html",
                    error=f"Password must be between {MIN_PASSWORD_LENGTH} and "
                    f"{MAX_PASSWORD_LENGTH} characters.",
                ),
                400,
            )

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (email, password) VALUES (?, ?)",
                (email, generate_password_hash(password)),
            )
            db.commit()
        except sqlite3.IntegrityError:
            # Do not reveal whether the email is already registered.
            pass
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password_input = request.form.get("password", "")

        row = get_db().execute(
            "SELECT password FROM users WHERE email = ?", (email,)
        ).fetchone()
        stored_hash = row[0] if row else DUMMY_HASH
        if row and check_password_hash(stored_hash, password_input):
            session.clear()
            session["email"] = email
            csrf_token()
            return redirect(url_for("dashboard"))

        check_password_hash(DUMMY_HASH, password_input)
        return render_template("login.html", error="Invalid email or password."), 401

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", email=session["email"])


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/create_circular", methods=["GET", "POST"])
@login_required
def create_circular():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        date_input = request.form.get("date", "").strip()

        if not title or len(title) > MAX_TITLE_LENGTH:
            return (
                render_template(
                    "create_circular.html", error="Title is required (max 200 characters)."
                ),
                400,
            )
        if not content or len(content) > MAX_CONTENT_LENGTH:
            return (
                render_template(
                    "create_circular.html", error="Content is required (max 10000 characters)."
                ),
                400,
            )
        try:
            circular_date = datetime.strptime(date_input, "%Y-%m-%d").date()
        except ValueError:
            return (
                render_template("create_circular.html", error="Enter a valid date (YYYY-MM-DD)."),
                400,
            )

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, "Circular", new_x="LMARGIN", new_y="NEXT", align="C")
        pdf.set_font("Helvetica", "B", 14)
        pdf.multi_cell(0, 10, f"Title: {title}", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 12)
        pdf.multi_cell(
            0,
            10,
            f"Date: {circular_date.isoformat()}\n\n{content}",
            new_x="LMARGIN",
            new_y="NEXT",
        )

        os.makedirs(GENERATED_DIR, exist_ok=True)
        filename = f"circular_{uuid.uuid4().hex}.pdf"
        filepath = os.path.join(GENERATED_DIR, filename)
        pdf.output(filepath)

        return send_file(
            filepath,
            as_attachment=True,
            download_name="circular.pdf",
            mimetype="application/pdf",
        )

    return render_template("create_circular.html", today=date.today().isoformat())


init_db()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
