"""What can be edited from the admin page.

To add a new field, add one line here. The database column and the admin form
input are created automatically on the next start.
"""


def field(name, label, kind="text", size=200, required=False, help=""):
    return {"name": name, "label": label, "kind": kind, "size": size,
            "required": required, "help": help}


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
                   field("items", "Skills", "textarea", required=True)],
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
    field("headline", "Professional headline", size=300),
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
    field("show_guestbook", "Show the guestbook", "bool"),
]

# Used to fill an empty database once, and as a fallback if it is unreachable.
DEFAULT_SETTINGS = {
    "name": "Damee Diriba Damessa",
    "headline": "Senior Data Analyst · BI Developer · Data Scientist · Data Engineer",
    "education_line": "B.Sc. Computer Science | M.Sc. Data Science (Candidate)",
    "eyebrow": "Public-Safe Portfolio",
    "bio": ("Designing analytical pipelines, BI reporting architectures, and applied "
            "machine learning workflows with emphasis on SQL clarity, predicate "
            "pushdown, and reproducible storage."),
    "location": "",
    "footer": "Public-Safe Portfolio",
    "projects_heading": "Featured Case Studies",
    "skills_heading": "Capabilities",
    "experience_heading": "Experience",
    "education_heading": "Education",
    "certificates_heading": "Certificates",
    "show_guestbook": "1",
}

SEED = {
    "categories": [{"name": n} for n in (
        "Data Engineering", "BI & Analytics", "Data Science", "Systems / CS")],
    "highlights": [
        {"metric": "Lakehouse", "label": "MinIO, Iceberg, Nessie & Trino architecture"},
        {"metric": "SQL / BI", "label": "Sanitized reporting views & pushdown patterns"},
        {"metric": "Systems", "label": "Go, WebSockets & Redis fan-out prototypes"},
    ],
    "skills": [
        {"title": "Lakehouse & ETL", "items": "MinIO, Apache Iceberg, Project Nessie, Trino, Kafka, Flink, Airflow."},
        {"title": "SQL & BI Architecture", "items": "Relational reporting views, predicate pushdown, TiDB Cloud & Oracle."},
        {"title": "Applied ML & Systems", "items": "Python, scikit-learn, SVM benchmarking, Go services & Redis."},
    ],
}

# The three diagrams that used to be hard-coded, now editable text.
LEGACY_DIAGRAMS = {
    "lakehouse": "MinIO (S3) | Object storage\nIceberg + Nessie | ACID & branching\nTrino SQL | Pushdown queries\nBI Layer | Public views",
    "ml": "Tabular Features | Scaling & splits\nSVM Kernels | Linear · RBF · C/Gamma\nBenchmarks | Margin & latency",
    "systems": "Go WebSockets | Client connections\nRedis Pub/Sub | Room fan-out\nState Store | Ordering & replay",
}
