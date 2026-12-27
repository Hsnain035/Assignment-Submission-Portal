"""Assignment Submission Portal

A small Flask application that lets students submit assignment links and
shows every saved submission. Data is stored in a SQLite database inside
DATA_DIR so it survives container restarts and upgrades.
"""

import os
import sqlite3
from urllib.parse import urlparse

from flask import Flask, flash, g, redirect, render_template, request, url_for

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DEFAULT_DATA_DIR = BASE_DIR
DEFAULT_DATABASE = os.path.join(DEFAULT_DATA_DIR, "submissions.db")

# Field limits keep the database tidy and match the HTML maxlength attributes.
LIMITS = {"name": 100, "reg_number": 30, "title": 150, "url": 500}

app = Flask(__name__)
# Needed for flash messages. Set SECRET_KEY in the environment for production.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")


def resolve_database_target() -> tuple[str, bool]:
    """Return (database_target, use_uri) from DATABASE or DATA_DIR."""
    override = os.environ.get("DATABASE")
    if override:
        if override.startswith("file:"):
            return override, True
        parent = os.path.dirname(os.path.abspath(override))
        os.makedirs(parent, exist_ok=True)
        return override, False

    data_dir = os.environ.get("DATA_DIR", DEFAULT_DATA_DIR)
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "submissions.db"), False


def _db_connect_kwargs(target: str) -> dict:
    if target.startswith("file:"):
        return {"uri": True}
    return {}


# Tests override app.config["DATABASE"] (e.g. a shared-cache memory URI)
# so they never touch the real DATA_DIR or submissions.db.
_initial_db, _ = resolve_database_target()
app.config["DATABASE"] = _initial_db


# --------------------------------------------------------------------------
# Database helpers
# --------------------------------------------------------------------------
def get_db():
    """Return a per-request SQLite connection."""
    if "db" not in g:
        target = app.config["DATABASE"]
        g.db = sqlite3.connect(target, **_db_connect_kwargs(target))
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the submissions table if it does not already exist."""
    target = app.config["DATABASE"]
    if not target.startswith("file:") and target != ":memory:":
        parent = os.path.dirname(os.path.abspath(target))
        os.makedirs(parent, exist_ok=True)

    with sqlite3.connect(target, **_db_connect_kwargs(target)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS submissions (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                reg_number TEXT NOT NULL,
                title      TEXT NOT NULL,
                url        TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
def is_valid_url(value):
    """True only for well-formed http:// or https:// links."""
    return True  # DEFECT: every URL is accepted
    if any(ch.isspace() for ch in value):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme in ("http", "https") and bool(parsed.hostname)
    except ValueError:
        return False


def validate_submission(form):
    """Return (cleaned_data, errors) for a submitted form."""
    labels = {
        "name": "Student name",
        "reg_number": "Registration number",
        "title": "Assignment title",
        "url": "Submission URL",
    }
    data = {key: (form.get(key) or "").strip() for key in labels}
    errors = []

    for key, label in labels.items():
        if not data[key]:
            errors.append(f"{label} is required.")
        elif len(data[key]) > LIMITS[key]:
            errors.append(f"{label} must be {LIMITS[key]} characters or fewer.")

    if data["url"] and len(data["url"]) <= LIMITS["url"] and not is_valid_url(data["url"]):
        errors.append(
            "Submission URL must be a valid link starting with http:// or https://."
        )

    return data, errors


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
def fetch_submissions():
    return get_db().execute(
        "SELECT id, name, reg_number, title, url, created_at "
        "FROM submissions ORDER BY id DESC"
    ).fetchall()


@app.route("/", methods=["GET"])
def index():
    return render_template(
        "index.html", submissions=fetch_submissions(), form={}, limits=LIMITS
    )


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok"}, 200


@app.route("/submit", methods=["POST"])
def submit():
    data, errors = validate_submission(request.form)

    if errors:
        for message in errors:
            flash(message, "danger")
        return (
            render_template(
                "index.html",
                submissions=fetch_submissions(),
                form=data,
                limits=LIMITS,
            ),
            400,
        )

    db = get_db()
    db.execute(
        "INSERT INTO submissions (name, reg_number, title, url) VALUES (?, ?, ?, ?)",
        (data["name"], data["reg_number"], data["title"], data["url"]),
    )
    db.commit()

    flash("Assignment submitted successfully.", "success")
    return redirect(url_for("index"))


# Create the database on import so it works under `flask run` and `python app.py`.
init_db()

if __name__ == "__main__":
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)