-- HR CV Intelligence & ATS Dashboard Database Schema
-- Compatible with SQLite and MySQL / MariaDB (cPanel phpMyAdmin)

CREATE TABLE IF NOT EXISTS candidates (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    title VARCHAR(255) DEFAULT '',
    profession VARCHAR(100) DEFAULT 'General',
    email VARCHAR(255) DEFAULT '',
    phone VARCHAR(100) DEFAULT '',
    location VARCHAR(255) DEFAULT '',
    experience_years FLOAT DEFAULT 0.0,
    skills_json TEXT,
    education_json TEXT,
    experience_history_json TEXT,
    certifications_json TEXT,
    languages_json TEXT,
    projects_json TEXT,
    summary TEXT,
    linkedin VARCHAR(500) DEFAULT '',
    github VARCHAR(500) DEFAULT '',
    portfolio VARCHAR(500) DEFAULT '',
    status VARCHAR(50) DEFAULT 'New',
    match_score INT DEFAULT 0,
    filename VARCHAR(255) DEFAULT '',
    raw_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_candidates_status ON candidates(status);
CREATE INDEX IF NOT EXISTS idx_candidates_email ON candidates(email);
CREATE INDEX IF NOT EXISTS idx_candidates_profession ON candidates(profession);
