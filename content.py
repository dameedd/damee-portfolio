"""What can be edited from the admin page.

To add a new field, add one line here. The database column and the admin form
input are created automatically on the next start.
"""


def field(name, label, kind="text", size=200, required=False, help="", options=()):
    return {"name": name, "label": label, "kind": kind, "size": size,
            "required": required, "help": help, "options": options}


COLLECTIONS = {
    "projects": {
        "table": "projects", "label": "Projects", "title": "title",
        "fields": [
            field("title", "Title", required=True),
            field("category", "Category", "category", 80, required=True),
            field("stack", "Tech stack", size=255),
            field("summary", "Short summary", size=320, required=True),
            field("key_metric", "Key result", size=120),
            field("repo_url", "Repository link", "url", 255),
            field("problem_stmt", "Problem", "textarea"),
            field("design_notes", "Design and execution", "textarea"),
            field("tradeoffs", "Trade-offs", "textarea"),
            field("flow_steps", "Architecture diagram", "textarea",
                  help="One box per line, written as: Name | short note"),
            field("featured", "Show first (featured)", "bool"),
        ],
    },
    "pipeline": {
        "table": "cms_pipeline", "label": "Pipeline animation", "title": "title",
        "fields": [field("title", "Stage name", size=40, required=True),
                   field("tool", "Tools shown under it", size=60),
                   field("note", "What you do at this stage", "textarea", required=True)],
    },
    "categories": {
        "table": "cms_categories", "label": "Categories", "title": "name",
        "fields": [field("name", "Name", size=80, required=True)],
    },
    "highlights": {
        "table": "cms_highlights", "label": "Highlights", "title": "metric",
        "fields": [field("metric", "Headline", size=60, required=True),
                   field("label", "Description", required=True)],
    },
    "skills": {
        "table": "cms_skills", "label": "Skills", "title": "title",
        "fields": [field("title", "Group name", size=120, required=True),
                   field("items", "Skills", "textarea", required=True,
                         help="Separate with commas. To set a link: Name | https://...")],
    },
    "experience": {
        "table": "cms_experience", "label": "Experience", "title": "role",
        "fields": [field("role", "Job title", required=True),
                   field("organization", "Organization", required=True),
                   field("period", "Period", size=80),
                   field("description", "What you did", "textarea")],
    },
    "education": {
        "table": "cms_education", "label": "Education", "title": "degree",
        "fields": [field("degree", "Degree", required=True),
                   field("institution", "Institution"),
                   field("period", "Period", size=80),
                   field("description", "Details", "textarea")],
    },
    "certificates": {
        "table": "cms_certificates", "label": "Certificates", "title": "name",
        "fields": [field("name", "Certificate", required=True),
                   field("issuer", "Issued by"),
                   field("period", "Year", size=80),
                   field("url", "Verification link", "url", 255)],
    },
    "links": {
        "table": "cms_links", "label": "Contact links", "title": "label",
        "fields": [field("label", "Label", size=80, required=True),
                   field("url", "Link (https://, mailto: or tel:)", "link", 255,
                         required=True)],
    },
    "sections": {
        "table": "cms_sections", "label": "Extra sections", "title": "title",
        "fields": [field("title", "Heading", size=120, required=True),
                   field("body", "Text", "textarea", required=True)],
    },
}

SETTINGS = [
    field("name", "Your name", required=True),
    field("tagline", "Big headline on the home page", size=120),
    field("headline", "Your roles (separate with ·, they rotate)", size=300),
    field("education_line", "Education line", size=300),
    field("eyebrow", "Small label above your name", size=120),
    field("bio", "About you", "textarea"),
    field("location", "Location", size=120),
    field("footer", "Footer text", size=300),
    field("projects_heading", "Projects heading", size=80),
    field("skills_heading", "Skills heading", size=80),
    field("experience_heading", "Experience heading", size=80),
    field("education_heading", "Education heading", size=80),
    field("certificates_heading", "Certificates heading", size=80),
    field("contact_heading", "Contact and notes heading", size=80),
    field("header_style", "Header style", "choice", options=("banner", "split")),
    field("headline_size", "Headline size", "choice", options=("medium", "small", "large")),
    field("photo_side", "Photo position", "choice", options=("right", "left")),
    field("photo_shape", "Photo shape (split style only)", "choice", options=("arch", "circle", "square")),
    field("contact_button", "Contact button text (empty hides it)", size=40),
    field("show_guestbook", "Show the guestbook", "bool"),
]

# Used to fill an empty database once, and as a fallback if it is unreachable.
DEFAULT_SETTINGS = {
    "name": "Damee Diriba Damessa",
    "headline": "Senior Data Analyst · BI Developer · Data Scientist · Data Engineer",
    "education_line": "B.Sc. Computer Science | M.Sc. Data Science (Candidate)",
    "eyebrow": "",
    "tagline": "I turn moving data into decisions you can trust.",
    "contact_heading": "Say hello",
    "header_style": "banner",
    "headline_size": "medium",
    "photo_side": "right",
    "photo_shape": "arch",
    "contact_button": "Contact me",
    "bio": ("I build the path data travels: ingestion, streaming, lakehouse storage, "
            "and the SQL and BI layer people use. I care about clear queries, "
            "reproducible storage, and knowing where every number came from."),
    "location": "",
    "footer": "Public-Safe Portfolio",
    "projects_heading": "Things I have built",
    "skills_heading": "What I work with",
    "experience_heading": "Experience",
    "education_heading": "Education",
    "certificates_heading": "Certificates",
    "show_guestbook": "1",
}

SEED = {
    "categories": [{"name": n} for n in (
        "Data Engineering", "BI & Analytics", "Data Science", "Systems / CS")],
    "highlights": [
        {"metric": "Streaming", "label": "Real-time event processing with Kafka and Flink"},
        {"metric": "Lakehouse", "label": "Iceberg tables, versioned with Nessie"},
        {"metric": "Analytics", "label": "Reporting views and features for banking analytics"},
    ],
    "skills": [
        {"title": "Move data", "items": "Apache NiFi, Apache Kafka, Apache Flink, Apache Spark"},
        {"title": "Store it well", "items": "Apache Iceberg, Project Nessie, HDFS, MinIO"},
        {"title": "Serve answers", "items": "SQL, Oracle, Trino, BI reporting"},
        {"title": "Model and govern", "items": "Python, scikit-learn, Feature engineering, Data lineage"},
    ],
    "pipeline": [
        {"title": "Ingest", "tool": "NiFi", "note": "Collect data from source systems and route it reliably."},
        {"title": "Stream", "tool": "Kafka", "note": "Carry events as they happen, so consumers can read them at their own pace."},
        {"title": "Process", "tool": "Flink, Spark", "note": "Clean, join and aggregate, in real time or in batches, and prepare features for models."},
        {"title": "Store", "tool": "Iceberg, Nessie", "note": "Keep tables reliable and versioned, so results can be reproduced."},
        {"title": "Serve", "tool": "Trino, Oracle, BI", "note": "Turn the tables into reporting views that answer real questions."},
    ],
}

# The three diagrams that used to be hard-coded, now editable text.
LEGACY_DIAGRAMS = {
    "lakehouse": "MinIO (S3) | Object storage\nIceberg + Nessie | ACID & branching\nTrino SQL | Pushdown queries\nBI Layer | Public views",
    "ml": "Tabular Features | Scaling & splits\nSVM Kernels | Linear · RBF · C/Gamma\nBenchmarks | Margin & latency",
    "systems": "Go WebSockets | Client connections\nRedis Pub/Sub | Room fan-out\nState Store | Ordering & replay",
}

# Skill names that link to a website automatically (matched ignoring case).
# To link anything else, write it in the admin page as: Name | https://...
TECH_LINKS = {
    "apache nifi": "https://nifi.apache.org/",
    "apache kafka": "https://kafka.apache.org/",
    "apache flink": "https://flink.apache.org/",
    "apache spark": "https://spark.apache.org/",
    "apache iceberg": "https://iceberg.apache.org/",
    "apache airflow": "https://airflow.apache.org/",
    "apache atlas": "https://atlas.apache.org/",
    "project nessie": "https://projectnessie.org/",
    "hdfs": "https://hadoop.apache.org/docs/stable/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html",
    "minio": "https://www.min.io/",
    "sql": "https://en.wikipedia.org/wiki/SQL",
    "oracle": "https://www.oracle.com/database/",
    "trino": "https://trino.io/",
    "bi reporting": "https://en.wikipedia.org/wiki/Business_intelligence",
    "python": "https://www.python.org/",
    "scikit-learn": "https://scikit-learn.org/",
    "feature engineering": "https://en.wikipedia.org/wiki/Feature_engineering",
    "data lineage": "https://en.wikipedia.org/wiki/Data_lineage",
    "docker": "https://www.docker.com/",
    "redis": "https://redis.io/",
    "go": "https://go.dev/",
}
