"""Public website. Editing lives in admin.py, editable fields in content.py."""
import io
import os
import secrets
import threading
from datetime import timedelta

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, send_file, session, url_for)

import admin
from content import COLLECTIONS, DEFAULT_SETTINGS, TECH_LINKS
from db import cursor
from migrate import migrate
from security import check_csrf, client_ip, csrf_token, safe_url, too_many

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
)
app.register_blueprint(admin.bp)

_migrated = False
_migrate_lock = threading.Lock()


@app.before_request
def ensure_schema():
    global _migrated
    if _migrated or request.endpoint in ("static", "health"):
        return
    with _migrate_lock:
        if not _migrated:
            try:
                migrate()
                _migrated = True
            except Exception:
                app.logger.exception("Database update failed; will retry.")


@app.template_filter("skill_list")
def skill_list(text):
    """Turn "Kafka, My tool | https://..." into (name, link) pairs."""
    result = []
    for entry in (text or "").replace("\n", ",").split(","):
        name, _, link = (part.strip() for part in entry.partition("|"))
        if name:
            result.append((name, safe_url(link) or TECH_LINKS.get(name.lower(), "")))
    return result


def site():
    """Settings, contact links and uploaded files, loaded once per request."""
    if "site" not in g:
        settings, links, files = dict(DEFAULT_SETTINGS), [], {}
        try:
            with cursor() as cur:
                cur.execute("SELECT skey, sval FROM cms_settings")
                settings.update({r["skey"]: r["sval"] for r in cur.fetchall()})
                cur.execute("SELECT * FROM cms_links WHERE is_published = 1 ORDER BY sort_order, id")
                links = cur.fetchall()
                cur.execute("SELECT fkey, version FROM cms_files")
                files = {r["fkey"]: r["version"] for r in cur.fetchall()}
        except Exception:
            app.logger.exception("Could not load site settings.")
        g.site = {"settings": settings, "links": links, "files": files}
    return g.site


@app.context_processor
def inject_globals():
    data = site()
    return {"s": data["settings"], "links": data["links"], "files": data["files"],
            "csrf_token": csrf_token, "is_admin": bool(session.get("admin_authenticated"))}


@app.after_request
def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.get("/health")
def health():
    try:
        with cursor() as cur:
            cur.execute("SELECT 1")
        return jsonify({"status": "ok"})
    except Exception:
        app.logger.exception("Healthcheck failed.")
        return jsonify({"status": "degraded"}), 503


@app.get("/")
def index():
    names = ("pipeline", "categories", "highlights", "skills", "experience", "education",
             "certificates", "sections")
    data = {name: [] for name in (*names, "projects", "notes")}
    db_error = False
    try:
        with cursor() as cur:
            for name in (*names, "projects"):
                order = "featured DESC, sort_order, id DESC" if name == "projects" else "sort_order, id"
                cur.execute(f"SELECT * FROM `{COLLECTIONS[name]['table']}` "
                            f"WHERE is_published = 1 ORDER BY {order}")
                data[name] = cur.fetchall()
            cur.execute("""SELECT sender_name, sender_role, message FROM guest_notes
                           WHERE is_approved = 1 ORDER BY created_at DESC LIMIT 12""")
            data["notes"] = cur.fetchall()
    except Exception:
        app.logger.exception("Home page query failed.")
        db_error = True
    used = {p["category"] for p in data["projects"]}
    data["categories"] = [c for c in data["categories"] if c["name"] in used]
    return render_template("index.html", db_error=db_error, **data)


@app.get("/projects/<slug>")
def project_detail(slug):
    try:
        with cursor() as cur:
            cur.execute("SELECT * FROM projects WHERE slug = %s", (slug,))
            project = cur.fetchone()
    except Exception:
        app.logger.exception("Project query failed.")
        abort(503)
    if not project or (not project["is_published"] and not session.get("admin_authenticated")):
        abort(404)
    steps = []
    for line in (project["flow_steps"] or "").splitlines():
        name, _, note = line.partition("|")
        if name.strip():
            steps.append((name.strip(), note.strip()))
    return render_template("project.html", project=project, steps=steps,
                           title=project["title"])


@app.get("/files/<slot>")
def files(slot):
    with cursor() as cur:
        cur.execute("SELECT filename, mime, data FROM cms_files WHERE fkey = %s", (slot,))
        row = cur.fetchone()
    if not row:
        abort(404)
    return send_file(io.BytesIO(row["data"]), mimetype=row["mime"], max_age=86400,
                     download_name=row["filename"], as_attachment=slot == "cv")


def note_reply(ok, message, status):
    """JSON for the page script; a normal redirect if scripts are off."""
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify({"ok": ok, "message": message}), status
    flash(message, "note-ok" if ok else "note-error")
    return redirect(url_for("index") + "#guestbook")


@app.post("/notes")
def submit_note():
    check_csrf()
    if site()["settings"]["show_guestbook"] != "1":
        abort(404)
    name = request.form.get("sender_name", "").strip()[:120]
    role = request.form.get("sender_role", "").strip()[:160]
    message = request.form.get("message", "").strip()[:500]
    if not name or not message:
        return note_reply(False, "Not sent. Enter your name and a message.", 400)
    if too_many(f"note:{client_ip()}", 5):
        return note_reply(False, "Not sent. You have sent several messages; try again in 10 minutes.", 429)
    try:
        with cursor() as cur:
            cur.execute("""INSERT INTO guest_notes (sender_name, sender_role, message, is_approved)
                           VALUES (%s, %s, %s, 0)""", (name, role, message))
    except Exception:
        app.logger.exception("Note insert failed.")
        return note_reply(False, "Not sent. The message could not be saved; please try again in a minute.", 503)
    return note_reply(True, "Sent successfully. Thank you! It will appear after review.", 200)


@app.errorhandler(404)
def not_found(_err):
    return render_template("error.html", title="Page not found",
                           message="That page does not exist."), 404


@app.errorhandler(400)
def bad_request(_err):
    return render_template("error.html", title="Please try again",
                           message="Your form expired. Reload the page and resend it."), 400


@app.errorhandler(413)
def too_large(_err):
    return render_template("error.html", title="File too large",
                           message="Uploads can be up to 4 MB."), 413


@app.errorhandler(500)
@app.errorhandler(503)
def unavailable(err):
    return (render_template("error.html", title="Temporarily unavailable",
                            message="Please try again in a minute."),
            getattr(err, "code", 500))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
