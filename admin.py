"""Admin area: sign in, edit every part of the site, moderate notes."""
import os
import re
import secrets

from flask import (Blueprint, abort, current_app, flash, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

from content import COLLECTIONS, DEFAULT_SETTINGS, SETTINGS
from db import cursor
from security import (admin_required, check_csrf, client_ip, safe_next,
                      safe_url, too_many)

bp = Blueprint("admin", __name__, url_prefix="/admin")

MAX_FILE = 4 * 1024 * 1024
# file slot -> allowed (first bytes, type)
FILE_TYPES = {
    "photo": [(b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"),
              (b"RIFF", "image/webp")],
    "cv": [(b"%PDF-", "application/pdf")],
}


def collection(name):
    if name not in COLLECTIONS:
        abort(404)
    return COLLECTIONS[name]


def read_form(fields):
    """Return (clean values, list of problems)."""
    values, errors = {}, []
    for f in fields:
        raw = (request.form.get(f["name"]) or "").strip()
        if f["kind"] == "bool":
            values[f["name"]] = 1 if raw else 0
            continue
        if f["kind"] == "choice":
            values[f["name"]] = raw if raw in f["options"] else f["options"][0]
            continue
        if f["kind"] == "textarea":
            value = raw.replace("\r\n", "\n")[:10000]
        else:
            value = raw[:f["size"]]
        if value and f["kind"] in ("url", "link"):
            schemes = ("http", "https", "mailto", "tel") if f["kind"] == "link" else ("http", "https")
            value = safe_url(value, schemes)
            if not value:
                errors.append(f"{f['label']}: enter a full link.")
        if f["required"] and not value:
            errors.append(f"{f['label']} is required.")
        values[f["name"]] = value
    return values, errors


def make_slug(cur, title):
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:140] or "project"
    cur.execute("SELECT 1 FROM projects WHERE slug = %s", (base,))
    return f"{base}-{secrets.token_hex(3)}" if cur.fetchone() else base


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        check_csrf()
        key = f"login:{client_ip()}"
        if too_many(key, 5, record=False) or too_many("login:all", 30, record=False):
            flash("Too many failed attempts. Try again in 10 minutes.")
            return render_template("admin/login.html", title="Sign in"), 429
        expected_user = os.environ.get("ADMIN_USERNAME", "admin")
        password_hash = os.environ.get("ADMIN_PASSWORD_HASH", "")
        user_ok = secrets.compare_digest(
            request.form.get("username", "").strip().encode(), expected_user.encode())
        if (password_hash and user_ok
                and check_password_hash(password_hash, request.form.get("password", ""))):
            target = safe_next(request.form.get("next"), url_for("admin.dashboard"))
            session.clear()
            session["admin_authenticated"] = True
            session.permanent = True
            return redirect(target)
        too_many(key, 5)
        too_many("login:all", 30)
        flash("Wrong username or password.")
    return render_template("admin/login.html", title="Sign in")


@bp.post("/logout")
@admin_required
def logout():
    check_csrf()
    session.clear()
    flash("Signed out.")
    return redirect(url_for("index"))


@bp.get("/")
@admin_required
def dashboard():
    with cursor() as cur:
        counts = {}
        for name, spec in COLLECTIONS.items():
            cur.execute(f"SELECT COUNT(*) AS n FROM `{spec['table']}`")
            counts[name] = cur.fetchone()["n"]
        cur.execute("""SELECT * FROM guest_notes
                       ORDER BY is_approved ASC, created_at DESC LIMIT 50""")
        notes = cur.fetchall()
    return render_template("admin/dashboard.html", counts=counts, notes=notes,
                           collections=COLLECTIONS, title="Admin")


@bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    errors = []
    if request.method == "POST":
        check_csrf()
        values, errors = read_form(SETTINGS)
        if not errors:
            with cursor() as cur:
                for key, value in values.items():
                    cur.execute("""INSERT INTO cms_settings (skey, sval) VALUES (%s, %s)
                                   ON DUPLICATE KEY UPDATE sval = VALUES(sval)""",
                                (key, str(value)))
            flash("Saved.")
            return redirect(url_for("admin.settings"))
    with cursor() as cur:
        cur.execute("SELECT skey, sval FROM cms_settings")
        item = {**DEFAULT_SETTINGS, **{r["skey"]: r["sval"] for r in cur.fetchall()}}
        cur.execute("SELECT fkey, filename, version FROM cms_files")
        files = {r["fkey"]: r for r in cur.fetchall()}
    item["show_guestbook"] = item.get("show_guestbook") == "1"
    if errors:
        item.update(values)
        for message in errors:
            flash(message)
    return render_template("admin/settings.html", fields=SETTINGS, item=item,
                           files=files, title="Profile and settings")


@bp.post("/files/<slot>")
@admin_required
def upload(slot):
    check_csrf()
    if slot not in FILE_TYPES:
        abort(404)
    with cursor() as cur:
        if request.form.get("remove"):
            cur.execute("DELETE FROM cms_files WHERE fkey = %s", (slot,))
            flash("File removed.")
            return redirect(url_for("admin.settings"))
        upload_file = request.files.get("file")
        data = upload_file.read(MAX_FILE + 1) if upload_file else b""
        mime = next((m for magic, m in FILE_TYPES[slot] if data.startswith(magic)), None)
        if mime == "image/webp" and data[8:12] != b"WEBP":
            mime = None
        if not data or len(data) > MAX_FILE or not mime:
            kinds = "JPG, PNG or WebP image" if slot == "photo" else "PDF"
            flash(f"Choose a {kinds} of up to 4 MB.")
        else:
            name = secure_filename(upload_file.filename or "")[:200] or slot
            cur.execute("""REPLACE INTO cms_files (fkey, filename, mime, data, version)
                           VALUES (%s, %s, %s, %s, %s)""",
                        (slot, name, mime, data, secrets.token_hex(4)))
            flash("File uploaded.")
    return redirect(url_for("admin.settings"))


@bp.get("/<name>")
@admin_required
def items(name):
    spec = collection(name)
    with cursor() as cur:
        cur.execute(f"SELECT * FROM `{spec['table']}` ORDER BY sort_order, id")
        rows = cur.fetchall()
    return render_template("admin/list.html", name=name, spec=spec, rows=rows,
                           title=spec["label"])


@bp.route("/<name>/new", methods=["GET", "POST"])
@bp.route("/<name>/<int:item_id>", methods=["GET", "POST"])
@admin_required
def edit(name, item_id=None):
    spec = collection(name)
    table = spec["table"]
    with cursor() as cur:
        item = {"sort_order": 100, "is_published": 1}
        if item_id is not None:
            cur.execute(f"SELECT * FROM `{table}` WHERE id = %s", (item_id,))
            item = cur.fetchone()
            if not item:
                abort(404)
        cur.execute("SELECT name FROM cms_categories ORDER BY sort_order, id")
        categories = [r["name"] for r in cur.fetchall()]

        if request.method == "POST":
            check_csrf()
            values, errors = read_form(spec["fields"])
            try:
                values["sort_order"] = max(-9999, min(9999, int(request.form.get("sort_order") or 100)))
            except ValueError:
                errors.append("Order must be a whole number.")
            values["is_published"] = 1 if request.form.get("is_published") else 0

            if name == "categories" and not errors:
                cur.execute(f"SELECT id FROM `{table}` WHERE name = %s", (values["name"],))
                clash = cur.fetchone()
                if clash and clash["id"] != item_id:
                    errors.append("That category already exists.")

            if errors:
                for message in errors:
                    flash(message)
                item = {**item, **values}
            else:
                if name == "categories" and item_id is not None:
                    cur.execute("UPDATE projects SET category = %s WHERE category = %s",
                                (values["name"], item["name"]))
                if item_id is None:
                    if name == "projects":
                        values["slug"] = make_slug(cur, values["title"])
                    cols = ", ".join(f"`{c}`" for c in values)
                    marks = ", ".join(["%s"] * len(values))
                    cur.execute(f"INSERT INTO `{table}` ({cols}) VALUES ({marks})",
                                list(values.values()))
                else:
                    sets = ", ".join(f"`{c}` = %s" for c in values)
                    cur.execute(f"UPDATE `{table}` SET {sets} WHERE id = %s",
                                [*values.values(), item_id])
                flash("Saved.")
                return redirect(url_for("admin.items", name=name))

    return render_template("admin/edit.html", name=name, spec=spec, item=item,
                           item_id=item_id, categories=categories,
                           title=spec["label"])


@bp.post("/<name>/<int:item_id>/delete")
@admin_required
def delete(name, item_id):
    check_csrf()
    spec = collection(name)
    with cursor() as cur:
        if name == "categories":
            cur.execute("""SELECT COUNT(*) AS n FROM projects p JOIN cms_categories c
                           ON p.category = c.name WHERE c.id = %s""", (item_id,))
            if cur.fetchone()["n"]:
                flash("Move its projects to another category first.")
                return redirect(url_for("admin.items", name=name))
        cur.execute(f"DELETE FROM `{spec['table']}` WHERE id = %s", (item_id,))
    flash("Deleted.")
    return redirect(url_for("admin.items", name=name))


@bp.post("/notes/<int:note_id>/<action>")
@admin_required
def note(note_id, action):
    check_csrf()
    queries = {
        "approve": "UPDATE guest_notes SET is_approved = 1 WHERE id = %s",
        "hide": "UPDATE guest_notes SET is_approved = 0 WHERE id = %s",
        "delete": "DELETE FROM guest_notes WHERE id = %s",
    }
    if action not in queries:
        abort(404)
    with cursor() as cur:
        cur.execute(queries[action], (note_id,))
    flash("Note updated.")
    return redirect(url_for("admin.dashboard"))
