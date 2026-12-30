import os
import re
import secrets
import ssl
import time
from collections import defaultdict
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Flask, abort, flash, jsonify, redirect,
    render_template, request, session, url_for
)
import pymysql
from pymysql.cursors import DictCursor
from werkzeug.security import check_password_hash

try:
    import certifi
except ImportError:
    certifi = None

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true",
)

PROFILE = {
    "name": "Damee Diriba Damessa",
    "headline": "Senior Data Analyst · BI Developer · Data Scientist · Data Engineer",
    "education": "B.Sc. Computer Science | M.Sc. Data Science (Candidate)",
    "affiliation": "Public-Safe Portfolio",
    "bio": (
        "Designing analytical pipelines, BI reporting architectures, and applied "
        "machine learning workflows with emphasis on SQL clarity, predicate pushdown, "
        "and reproducible storage."
    ),
    "proof_points": [
        {"metric": "Lakehouse", "label": "MinIO, Iceberg, Nessie & Trino architecture"},
        {"metric": "SQL / BI", "label": "Sanitized reporting views & pushdown patterns"},
        {"metric": "Systems", "label": "Go, WebSockets & Redis fan-out prototypes"},
    ],
}

CATEGORIES = [
    "Data Engineering",
    "BI & Analytics",
    "Data Science",
    "Systems / CS",
]

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH", "")

_NOTE_RATE_WINDOW = 600.0
_NOTE_RATE_MAX = 5
_note_attempts: dict[str, list[float]] = defaultdict(list)


def get_db_connection():
    ca_path = (os.environ.get("TIDB_CA_PATH") or "").strip()
    if ca_path:
        ssl_cfg = {"ca": ca_path}
    elif certifi is not None:
        ssl_cfg = {"ca": certifi.where()}
    else:
        ctx = ssl.create_default_context()
        ctx.check_hostname = True
        ctx.verify_mode = ssl.CERT_REQUIRED
        ssl_cfg = ctx

    return pymysql.connect(
        host=os.environ["TIDB_HOST"],
        port=int(os.environ.get("TIDB_PORT", "4000")),
        user=os.environ["TIDB_USER"],
        password=os.environ["TIDB_PASSWORD"],
        database=os.environ.get("TIDB_DB_NAME", "damee_analyst_db"),
        cursorclass=DictCursor,
        autocommit=False,
        connect_timeout=10,
        read_timeout=15,
        write_timeout=15,
        ssl=ssl_cfg,
    )


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or f"project-{secrets.token_hex(3)}"


def safe_url(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    return raw if parsed.scheme in ("https", "http") and parsed.netloc else ""


def csrf_token() -> str:
    token = session.get("_csrf")
    if not token:
        token = secrets.token_urlsafe(24)
        session["_csrf"] = token
    return token


def verify_csrf():
    sent = request.form.get("csrf_token", "")
    expected = session.get("_csrf", "")
    if not sent or not expected or not secrets.compare_digest(sent, expected):
        abort(400)


def is_admin() -> bool:
    return bool(session.get("admin_authenticated"))


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_admin():
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def note_rate_limited(ip: str) -> bool:
    now = time.monotonic()
    recent = [t for t in _note_attempts[ip] if now - t < _NOTE_RATE_WINDOW]
    _note_attempts[ip] = recent
    if len(recent) >= _NOTE_RATE_MAX:
        return True
    recent.append(now)
    return False


@app.context_processor
def inject_globals():
    return {
        "profile": PROFILE,
        "categories": CATEGORIES,
        "csrf_token": csrf_token,
        "is_admin": is_admin(),
    }


@app.route("/health")
def health():
    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 AS ok")
                cur.fetchone()
        return jsonify({"db": "tidbcloud", "status": "ok"})
    except Exception as exc:
        app.logger.warning("Healthcheck DB error: %s", exc)
        return jsonify({"db": "tidbcloud", "status": "degraded"}), 503


@app.route("/")
def index():
    selected_category = (request.args.get("category") or "").strip()
    if selected_category not in CATEGORIES:
        selected_category = ""

    projects = []
    notes = []
    db_error = None

    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                if selected_category:
                    cur.execute(
                        """
                        SELECT slug, title, category, stack, summary, repo_url,
                               key_metric, architecture_key, featured
                        FROM projects
                        WHERE category = %s
                        ORDER BY featured DESC, sort_order ASC, id DESC
                        """,
                        (selected_category,),
                    )
                else:
                    cur.execute(
                        """
                        SELECT slug, title, category, stack, summary, repo_url,
                               key_metric, architecture_key, featured
                        FROM projects
                        ORDER BY featured DESC, sort_order ASC, id DESC
                        """
                    )
                projects = cur.fetchall()

                cur.execute(
                    """
                    SELECT id, sender_name, sender_role, message, created_at
                    FROM guest_notes
                    WHERE is_approved = 1
                    ORDER BY created_at DESC
                    LIMIT 12
                    """
                )
                notes = cur.fetchall()
    except Exception as exc:
        app.logger.exception("Index query failed: %s", exc)
        db_error = "Live database temporarily unreachable; showing fallback shell."

    return render_template(
        "index.html",
        projects=projects,
        notes=notes,
        selected_category=selected_category,
        db_error=db_error,
    )


@app.route("/projects/<slug>")
def project_detail(slug: str):
    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM projects WHERE slug = %s", (slug,))
                project = cur.fetchone()
    except Exception as exc:
        app.logger.exception("Detail query failed: %s", exc)
        return render_template("index.html", projects=[], notes=[], selected_category="", db_error="Database unavailable."), 503

    if not project:
        abort(404)
    return render_template("project.html", project=project, title=f"{project['title']} · {PROFILE['name']}")


@app.route("/notes", methods=["POST"])
def submit_note():
    verify_csrf()
    client_ip = (request.headers.get("X-Forwarded-For") or request.remote_addr or "unknown").split(",")[0].strip()
    if note_rate_limited(client_ip):
        flash("Too many notes submitted recently. Please try again later.")
        return redirect(url_for("index") + "#guestbook")

    sender_name = (request.form.get("sender_name") or "").strip()[:120]
    sender_role = (request.form.get("sender_role") or "").strip()[:160]
    message = (request.form.get("message") or "").strip()[:500]

    if not sender_name or not message:
        flash("Name and note message are required.")
        return redirect(url_for("index") + "#guestbook")

    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO guest_notes (sender_name, sender_role, message, is_approved)
                    VALUES (%s, %s, %s, 0)
                    """,
                    (sender_name, sender_role, message),
                )
            conn.commit()
        flash("Note received and queued for review.")
    except Exception as exc:
        app.logger.exception("Note insert failed: %s", exc)
        flash("Could not save note right now.")

    return redirect(url_for("index") + "#guestbook")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        verify_csrf()
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        next_url = request.form.get("next") or url_for("admin_dashboard")
        if not next_url.startswith("/"):
            next_url = url_for("admin_dashboard")

        if (
            ADMIN_PASSWORD_HASH
            and secrets.compare_digest(username, ADMIN_USERNAME)
            and check_password_hash(ADMIN_PASSWORD_HASH, password)
        ):
            session.clear()
            session["admin_authenticated"] = True
            session["_csrf"] = secrets.token_urlsafe(24)
            return redirect(next_url)

        flash("Invalid credentials or ADMIN_PASSWORD_HASH not configured.")

    return render_template("admin_login.html", next_url=request.args.get("next", ""), title="Admin Login")


@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():
    verify_csrf()
    session.clear()
    flash("Signed out.")
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    projects = []
    pending_notes = []
    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, slug, title, category, featured, sort_order FROM projects ORDER BY sort_order ASC, id DESC")
                projects = cur.fetchall()
                cur.execute("SELECT id, sender_name, sender_role, message, is_approved, created_at FROM guest_notes ORDER BY is_approved ASC, created_at DESC LIMIT 50")
                pending_notes = cur.fetchall()
    except Exception as exc:
        app.logger.exception("Admin load failed: %s", exc)
        flash("Failed to load admin records.")
    return render_template("admin.html", projects=projects, notes=pending_notes, title="Authoring & Moderation")


@app.route("/admin/projects", methods=["POST"])
@admin_required
def admin_create_project():
    verify_csrf()
    title = (request.form.get("title") or "").strip()[:200]
    category = (request.form.get("category") or "Data Engineering").strip()
    if category not in CATEGORIES:
        category = "Data Engineering"
    stack = (request.form.get("stack") or "").strip()[:255]
    summary = (request.form.get("summary") or "").strip()[:320]
    repo_url = safe_url(request.form.get("repo_url") or "")
    key_metric = (request.form.get("key_metric") or "").strip()[:120]
    arch_key = (request.form.get("architecture_key") or "lakehouse").strip()
    if arch_key not in ("lakehouse", "ml", "systems"):
        arch_key = "lakehouse"
    problem_stmt = (request.form.get("problem_stmt") or "").strip()
    design_notes = (request.form.get("design_notes") or "").strip()
    tradeoffs = (request.form.get("tradeoffs") or "").strip()
    featured = 1 if request.form.get("featured") == "on" else 0
    sort_order = int(request.form.get("sort_order") or 100)

    if not title or not summary or not problem_stmt:
        flash("Title, summary, and problem statement are required.")
        return redirect(url_for("admin_dashboard"))

    slug = slugify(title)
    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM projects WHERE slug = %s", (slug,))
                if cur.fetchone():
                    slug = f"{slug}-{secrets.token_hex(2)}"
                cur.execute(
                    """
                    INSERT INTO projects (
                        slug, title, category, stack, summary, repo_url,
                        key_metric, architecture_key, problem_stmt, design_notes,
                        tradeoffs, featured, sort_order
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        slug, title, category, stack, summary, repo_url,
                        key_metric, arch_key, problem_stmt, design_notes,
                        tradeoffs, featured, sort_order,
                    ),
                )
            conn.commit()
        flash(f"Published case study: {title}")
    except Exception as exc:
        app.logger.exception("Project insert failed: %s", exc)
        flash("Could not publish project.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/notes/<int:note_id>/approve", methods=["POST"])
@admin_required
def admin_approve_note(note_id: int):
    verify_csrf()
    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE guest_notes SET is_approved = 1 WHERE id = %s", (note_id,))
            conn.commit()
        flash("Note approved for public display.")
    except Exception as exc:
        app.logger.exception("Approve failed: %s", exc)
        flash("Could not approve note.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/notes/<int:note_id>/delete", methods=["POST"])
@admin_required
def admin_delete_note(note_id: int):
    verify_csrf()
    try:
        conn = get_db_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM guest_notes WHERE id = %s", (note_id,))
            conn.commit()
        flash("Note removed.")
    except Exception as exc:
        app.logger.exception("Delete failed: %s", exc)
        flash("Could not delete note.")
    return redirect(url_for("admin_dashboard"))


@app.errorhandler(404)
def not_found(_err):
    return render_template("404.html", title="Not Found"), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
