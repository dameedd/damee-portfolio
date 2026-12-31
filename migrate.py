"""Creates missing tables and columns. Never drops or overwrites your data.

Runs automatically on the first request after each start. Can also be run by
hand with: python migrate.py
"""
import pymysql

from content import COLLECTIONS, DEFAULT_SETTINGS, LEGACY_DIAGRAMS, SEED
from db import cursor

DUPLICATE_COLUMN = 1060


def column_sql(f):
    if f["kind"] == "textarea":
        return "TEXT NULL"
    if f["kind"] == "bool":
        return "TINYINT(1) NOT NULL DEFAULT 0"
    return f"VARCHAR({f['size']}) NOT NULL DEFAULT ''"


def existing_columns(cur, table):
    cur.execute(f"SHOW COLUMNS FROM `{table}`")
    return {row["Field"]: row for row in cur.fetchall()}


def add_missing(cur, table, wanted):
    have = existing_columns(cur, table)
    for name, ddl in wanted.items():
        if name not in have:
            try:
                cur.execute(f"ALTER TABLE `{table}` ADD COLUMN `{name}` {ddl}")
            except pymysql.err.OperationalError as exc:
                if exc.args[0] != DUPLICATE_COLUMN:  # another worker added it
                    raise


def migrate():
    with cursor() as cur:
        cur.execute("""CREATE TABLE IF NOT EXISTS projects (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            slug VARCHAR(160) NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS guest_notes (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            sender_name VARCHAR(120) NOT NULL,
            sender_role VARCHAR(160) NOT NULL DEFAULT '',
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        add_missing(cur, "guest_notes", {"is_approved": "TINYINT(1) NOT NULL DEFAULT 0"})
        cur.execute("""CREATE TABLE IF NOT EXISTS cms_settings (
            skey VARCHAR(64) PRIMARY KEY, sval TEXT NOT NULL)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS cms_files (
            fkey VARCHAR(16) PRIMARY KEY,
            filename VARCHAR(200) NOT NULL,
            mime VARCHAR(80) NOT NULL,
            data MEDIUMBLOB NOT NULL,
            version VARCHAR(16) NOT NULL)""")

        for spec in COLLECTIONS.values():
            table = spec["table"]
            cur.execute(f"""CREATE TABLE IF NOT EXISTS `{table}` (
                id BIGINT AUTO_INCREMENT PRIMARY KEY)""")
            wanted = {f["name"]: column_sql(f) for f in spec["fields"]}
            wanted["sort_order"] = "INT NOT NULL DEFAULT 100"
            wanted["is_published"] = "TINYINT(1) NOT NULL DEFAULT 1"
            if table == "projects":
                wanted["architecture_key"] = "VARCHAR(64) NOT NULL DEFAULT ''"
            add_missing(cur, table, wanted)

        # Databases made from the old schema.sql have a required "details" column.
        old = existing_columns(cur, "projects").get("details")
        if old and old["Null"] == "NO":
            cur.execute("ALTER TABLE projects MODIFY details TEXT NULL")
            cur.execute("""UPDATE projects SET problem_stmt = details
                           WHERE problem_stmt IS NULL OR problem_stmt = ''""")

    seed()


def insert_rows(cur, name):
    table = COLLECTIONS[name]["table"]
    for position, row in enumerate(SEED[name], 1):
        cols = [*row, "sort_order"]
        cur.execute(f"INSERT INTO `{table}` ({', '.join(cols)}) "
                    f"VALUES ({', '.join(['%s'] * len(cols))})",
                    [*row.values(), position * 10])


# Starting text of the first release. It is replaced only if you never edited it.
OLD_SETTINGS = {
    "bio": ("Designing analytical pipelines, BI reporting architectures, and applied "
            "machine learning workflows with emphasis on SQL clarity, predicate "
            "pushdown, and reproducible storage."),
    "eyebrow": "Public-Safe Portfolio",
    "projects_heading": "Featured Case Studies",
    "skills_heading": "Capabilities",
}
OLD_TITLES = {
    "highlights": ("metric", ["Lakehouse", "SQL / BI", "Systems"]),
    "skills": ("title", ["Lakehouse & ETL", "SQL & BI Architecture", "Applied ML & Systems"]),
}


def upgrade_content(cur):
    """Once: bring the livelier starting text to a site set up before it."""
    if not cur.execute("INSERT IGNORE INTO cms_settings (skey, sval) VALUES ('_content_v2', '1')"):
        return
    for key, value in DEFAULT_SETTINGS.items():
        cur.execute("INSERT IGNORE INTO cms_settings (skey, sval) VALUES (%s, %s)", (key, value))
        if key in OLD_SETTINGS:
            cur.execute("UPDATE cms_settings SET sval = %s WHERE skey = %s AND sval = %s",
                        (value, key, OLD_SETTINGS[key]))
    for name, (column, old) in OLD_TITLES.items():
        table = COLLECTIONS[name]["table"]
        cur.execute(f"SELECT `{column}` AS t FROM `{table}` ORDER BY sort_order, id")
        if [r["t"] for r in cur.fetchall()] == old:
            cur.execute(f"DELETE FROM `{table}`")
            insert_rows(cur, name)
    cur.execute("SELECT COUNT(*) AS n FROM cms_pipeline")
    if not cur.fetchone()["n"]:
        insert_rows(cur, "pipeline")


def seed():
    """Fill in starting content exactly once, in a single transaction."""
    with cursor() as cur:
        first_time = cur.execute(
            "INSERT IGNORE INTO cms_settings (skey, sval) VALUES ('_seeded', '1')")
        if not first_time:
            upgrade_content(cur)
            return
        cur.execute("INSERT IGNORE INTO cms_settings (skey, sval) VALUES ('_content_v2', '1')")
        for key, value in DEFAULT_SETTINGS.items():
            cur.execute("INSERT IGNORE INTO cms_settings (skey, sval) VALUES (%s, %s)",
                        (key, value))
        for name in SEED:
            cur.execute(f"SELECT COUNT(*) AS n FROM `{COLLECTIONS[name]['table']}`")
            if not cur.fetchone()["n"]:
                insert_rows(cur, name)
        for key, steps in LEGACY_DIAGRAMS.items():
            cur.execute("""UPDATE projects SET flow_steps = %s
                           WHERE architecture_key = %s
                             AND (flow_steps IS NULL OR flow_steps = '')""",
                        (steps, key))


if __name__ == "__main__":
    migrate()
    print("Database is up to date.")
