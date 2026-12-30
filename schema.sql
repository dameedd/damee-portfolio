CREATE DATABASE IF NOT EXISTS damee_analyst_db;
USE damee_analyst_db;

CREATE TABLE IF NOT EXISTS projects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    slug VARCHAR(120) NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    category VARCHAR(80) NOT NULL,
    stack VARCHAR(255) NOT NULL,
    summary VARCHAR(500) NOT NULL,
    details TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS guest_notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sender_name VARCHAR(120) NOT NULL,
    sender_role VARCHAR(120) DEFAULT '',
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT IGNORE INTO projects (slug, title, category, stack, summary, details) VALUES
(
    'lakehouse-platform',
    'Modular Data Lakehouse Architecture',
    'Data Engineering',
    'MinIO, Apache Iceberg, Project Nessie, Trino, Docker',
    'Containerized open-source lakehouse design replacing legacy Hadoop workflows.',
    'Structured storage, catalog versioning, and SQL query federation for analytical workloads using public-safe reference patterns.'
),
(
    'svm-literature-review',
    'SVM Literature Review & Benchmarks',
    'Data Science',
    'Python, Scikit-Learn, Research Synthesis',
    'Comparative study of kernel methods, margins, and scalability for tabular mining.',
    'Covers theoretical foundations, hyperparameter trade-offs, and evaluation metrics prepared for Data Mining coursework.'
),
(
    'distributed-chat-go',
    'Distributed Chat Platform Demo',
    'Systems / CS',
    'Go, WebSockets, Redis',
    'Real-time messaging prototype demonstrating pub/sub fan-out and state handling.',
    'Built to explore concurrency, reconnect semantics, and horizontal scaling concepts.'
);
