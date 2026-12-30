import os
import re
import ssl
from flask import Flask, render_template, request, redirect, url_for, abort, flash
import pymysql
from pymysql.cursors import DictCursor

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-me-in-production")

PROFILE = {
    "name": "Damee Diriba Damessa",
    "headline": "Senior Data Analyst · BI Developer · Data Scientist · Data Engineer",
    "education": "B.Sc. Computer Science | M.Sc. Data Science (Candidate)",
    "affiliation": "Cooperative Bank of Oromia (Public-Safe Portfolio)",
    "bio": (
        "Building analytical pipelines, BI reporting architectures, and applied "
        "machine learning workflows with a focus on reliability and SQL clarity."
    ),
}


def get_db_connection():
    ca_path = os.environ.get("TIDB_CA_PATH", "").strip()
    ssl_params = {"ca": ca_path} if ca_path and os.path.exists(ca_path) else {"ssl": ssl.create_default_context()}

    conn_kwargs = {
        "host": os.environ["TIDB_HOST"],
        "port": int(os.environ.get("TIDB_PORT", "4000")),
        "user": os.environ["TIDB_USER"],
        "password": os.environ["TIDB_PASSWORD"],
        "database": os.environ.get("TIDB_DB_NAME", "damee_analyst_db"),
        "cursorclass": DictCursor,
        "autocommit": True,
    }
    if "ca" in ssl_params:
        conn_kwargs["ssl"] = ssl_params
    else:
        conn_kwargs["ssl"] = ssl_params["ssl"]

    return pymysql.connect(**conn_kwargs)


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "project"


@app.route("/")
def index():
    selected_category = request.args.get("category", "").strip()
    projects = []
    categories = []
    notes = []
    db_error = None

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT DISTINCT category FROM projects ORDER BY category")
                categories = [row["category"] for row in cur.fetchall()]

                if selected_category:
                    cur.execute(
                        "SELECT * FROM projects WHERE category = %s ORDER BY created_at DESC",
                        (selected_category,),
                    )
                else:
                    cur.execute("SELECT * FROM projects ORDER BY created_at DESC")
                projects = cur.fetchall()

                cur.execute(
                    "SELECT sender_name, sender_role, message, created_at "
                    "FROM guest_notes ORDER BY created_at DESC LIMIT 20"
                )
                notes = cur.fetchall()
    except Exception as exc:
        db_error = f"Database connection issue: {exc}"

    return render_template(
        "index.html",
        profile=PROFILE,
        projects=projects,
        categories=categories,
        selected_category=selected_category,
        notes=notes,
        db_error=db_error,
    )


@app.route("/projects/<slug>")
def project_detail(slug):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM projects WHERE slug = %s", (slug,))
                project = cur.fetchone()
    except Exception as exc:
        abort(500, description=str(exc))

    if not project:
        abort(404)
    return render_template("project.html", profile=PROFILE, project=project)


@app.route("/projects/new", methods=["POST"])
def add_project():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "Data Engineering").strip()
    stack = request.form.get("stack", "Python, SQL").strip()
    summary = request.form.get("summary", "").strip()
    details = request.form.get("details", "").strip()

    if not (title and summary and details):
        flash("Title, summary, and details are required.")
        return redirect(url_for("index"))

    slug = f"{slugify(title)}-{os.urandom(2).hex()}"
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO projects (slug, title, category, stack, summary, details) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (slug, title, category, stack, summary, details),
            )
    flash("Project saved to TiDB Cloud.")
    return redirect(url_for("index"))


@app.route("/notes", methods=["POST"])
def add_note():
    sender_name = request.form.get("sender_name", "").strip()
    sender_role = request.form.get("sender_role", "").strip()
    message = request.form.get("message", "").strip()

    if sender_name and message:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO guest_notes (sender_name, sender_role, message) "
                    "VALUES (%s, %s, %s)",
                    (sender_name, sender_role, message),
                )
        flash("Note posted.")
    return redirect(url_for("index"))


@app.route("/health")
def health():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return {"status": "ok", "db": "tidbcloud"}, 200
    except Exception as exc:
        return {"status": "error", "detail": str(exc)}, 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=True)
