import os
import json
import uuid
import shutil
import sqlite3
import ssl
from urllib.parse import urlparse
from typing import List, Dict, Any, Optional

# Load environment configuration if available
DATABASE_URL = (
    os.getenv("POSTGRES_URL")
    or os.getenv("DATABASE_URL")
    or os.getenv("POSTGRES_PRISMA_URL")
    or ""
).strip()

if DATABASE_URL.startswith(("postgres://", "postgresql://")):
    DB_TYPE = "postgres"
else:
    DB_TYPE = os.getenv("DB_TYPE", "sqlite").lower()  # "sqlite", "mysql", or "postgres"

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "")
DB_NAME = os.getenv("DB_NAME", "hr_cv_db")
DB_PORT = int(os.getenv("DB_PORT", 3306))

BUNDLED_SQLITE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hr_dashboard.sqlite3")

# On Vercel without external DB, serverless filesystem is read-only except /tmp.
# Auto-seed /tmp/hr_dashboard.sqlite3 from the bundled hr_dashboard.sqlite3 so live data shows immediately!
if os.getenv("VERCEL"):
    SQLITE_PATH = "/tmp/hr_dashboard.sqlite3"
    if not os.path.exists(SQLITE_PATH) and os.path.exists(BUNDLED_SQLITE_PATH):
        try:
            shutil.copy2(BUNDLED_SQLITE_PATH, SQLITE_PATH)
        except Exception as e:
            print(f"Seed copy warning: {e}")
else:
    SQLITE_PATH = BUNDLED_SQLITE_PATH


def get_connection():
    if DB_TYPE == "postgres":
        import pg8000.dbapi as pg
        parsed = urlparse(DATABASE_URL)
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        conn = pg.connect(
            user=parsed.username,
            password=parsed.password,
            host=parsed.hostname,
            port=parsed.port or 5432,
            database=(parsed.path or "/").lstrip("/"),
            ssl_context=ssl_ctx
        )
        conn.autocommit = True
        return conn
    elif DB_TYPE == "mysql":
        import pymysql
        return pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASS,
            database=DB_NAME,
            port=DB_PORT,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True
        )
    else:
        if os.getenv("VERCEL") and not os.path.exists(SQLITE_PATH) and os.path.exists(BUNDLED_SQLITE_PATH):
            try:
                shutil.copy2(BUNDLED_SQLITE_PATH, SQLITE_PATH)
            except Exception:
                pass
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        return conn


def _placeholder() -> str:
    return "%s" if DB_TYPE in ("mysql", "postgres") else "?"


def _cursor_rows_to_dicts(cursor, rows) -> List[Dict[str, Any]]:
    if not rows:
        return []
    if DB_TYPE == "postgres":
        cols = [desc[0] for desc in cursor.description]
        return [row_to_dict(dict(zip(cols, r))) for r in rows]
    return [row_to_dict(r) for r in rows]


def init_db():
    """Initialize database tables from schema.sql and apply migrations."""
    schema_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = get_connection()
    try:
        cursor = conn.cursor()
        if DB_TYPE == "postgres":
            pg_schema = """
                CREATE TABLE IF NOT EXISTS candidates (
                    id VARCHAR(64) PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    title VARCHAR(255) DEFAULT '',
                    profession VARCHAR(100) DEFAULT 'General',
                    email VARCHAR(255) DEFAULT '',
                    phone VARCHAR(100) DEFAULT '',
                    location VARCHAR(255) DEFAULT '',
                    experience_years DOUBLE PRECISION DEFAULT 0.0,
                    skills_json TEXT,
                    education_json TEXT,
                    experience_history_json TEXT,
                    certifications_json TEXT,
                    languages_json TEXT,
                    projects_json TEXT,
                    summary TEXT,
                    linkedin VARCHAR(255) DEFAULT '',
                    github VARCHAR(255) DEFAULT '',
                    portfolio VARCHAR(255) DEFAULT '',
                    status VARCHAR(50) DEFAULT 'New',
                    match_score INTEGER DEFAULT 0,
                    filename VARCHAR(255) DEFAULT '',
                    raw_text TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            cursor.execute(pg_schema)
        elif DB_TYPE == "mysql":
            for statement in schema_sql.split(";"):
                stmt = statement.strip()
                if stmt:
                    try:
                        cursor.execute(stmt)
                    except Exception:
                        pass
        else:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='candidates'")
            table_exists = cursor.fetchone()
            if table_exists:
                cursor.execute("PRAGMA table_info(candidates)")
                cols = [r[1] for r in cursor.fetchall()]
                if "profession" not in cols:
                    cursor.execute("ALTER TABLE candidates ADD COLUMN profession VARCHAR(100) DEFAULT 'General'")
                    conn.commit()

            cursor.executescript(schema_sql)
            conn.commit()
    finally:
        conn.close()


def row_to_dict(row) -> Dict[str, Any]:
    if row is None:
        return {}
    d = dict(row)

    # Convert datetime objects to ISO strings for JSON serialization
    for ts_col in ("created_at", "updated_at"):
        if ts_col in d and d[ts_col] is not None and not isinstance(d[ts_col], str):
            d[ts_col] = str(d[ts_col])

    # Unpack JSON columns
    for col in ["skills", "education", "experience_history", "certifications", "languages", "projects"]:
        json_col = f"{col}_json"
        if json_col in d and d[json_col]:
            try:
                d[col] = json.loads(d[json_col])
            except Exception:
                d[col] = []
        else:
            d[col] = []

    return d


def get_all_candidates() -> List[Dict[str, Any]]:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM candidates ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return _cursor_rows_to_dicts(cursor, rows)
    finally:
        conn.close()


def get_candidate_by_id(candidate_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        ph = _placeholder()
        cursor.execute(f"SELECT * FROM candidates WHERE id = {ph}", (candidate_id,))
        row = cursor.fetchone()
        if not row:
            return None
        if DB_TYPE == "postgres":
            cols = [desc[0] for desc in cursor.description]
            return row_to_dict(dict(zip(cols, row)))
        return row_to_dict(row)
    finally:
        conn.close()


def add_candidate(profile: Dict[str, Any]) -> Dict[str, Any]:
    cand_id = profile.get("id") or f"can_{uuid.uuid4().hex[:8]}"
    profile["id"] = cand_id

    skills_json = json.dumps(profile.get("skills", []), ensure_ascii=False)
    education_json = json.dumps(profile.get("education", []), ensure_ascii=False)
    experience_history_json = json.dumps(profile.get("experience_history", []), ensure_ascii=False)
    certifications_json = json.dumps(profile.get("certifications", []), ensure_ascii=False)
    languages_json = json.dumps(profile.get("languages", []), ensure_ascii=False)
    projects_json = json.dumps(profile.get("projects", []), ensure_ascii=False)

    conn = get_connection()
    try:
        cursor = conn.cursor()
        ph = _placeholder()
        placeholders = ", ".join([ph] * 22)
        if DB_TYPE == "postgres":
            sql = f"""
                INSERT INTO candidates (
                    id, name, title, profession, email, phone, location, experience_years,
                    skills_json, education_json, experience_history_json,
                    certifications_json, languages_json, projects_json,
                    summary, linkedin, github, portfolio, status, match_score, filename, raw_text
                ) VALUES ({placeholders})
                ON CONFLICT (id) DO NOTHING
            """
        elif DB_TYPE == "mysql":
            sql = f"""
                INSERT IGNORE INTO candidates (
                    id, name, title, profession, email, phone, location, experience_years,
                    skills_json, education_json, experience_history_json,
                    certifications_json, languages_json, projects_json,
                    summary, linkedin, github, portfolio, status, match_score, filename, raw_text
                ) VALUES ({placeholders})
            """
        else:
            sql = f"""
                INSERT OR IGNORE INTO candidates (
                    id, name, title, profession, email, phone, location, experience_years,
                    skills_json, education_json, experience_history_json,
                    certifications_json, languages_json, projects_json,
                    summary, linkedin, github, portfolio, status, match_score, filename, raw_text
                ) VALUES ({placeholders})
            """

        params = (
            cand_id,
            profile.get("name", "Unknown Candidate"),
            profile.get("title", ""),
            profile.get("profession", "General"),
            profile.get("email", ""),
            profile.get("phone", ""),
            profile.get("location", ""),
            float(profile.get("experience_years", 0.0)),
            skills_json,
            education_json,
            experience_history_json,
            certifications_json,
            languages_json,
            projects_json,
            profile.get("summary", ""),
            profile.get("linkedin", ""),
            profile.get("github", ""),
            profile.get("portfolio", ""),
            profile.get("status", "New"),
            int(profile.get("match_score", 0)),
            profile.get("filename", ""),
            profile.get("raw_text", "") or profile.get("raw_text_preview", "")
        )

        cursor.execute(sql, params)
        if DB_TYPE == "sqlite":
            conn.commit()

        return get_candidate_by_id(cand_id)
    finally:
        conn.close()


def update_candidate(candidate_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    field_mappings = {
        "name": "name",
        "title": "title",
        "profession": "profession",
        "email": "email",
        "phone": "phone",
        "location": "location",
        "experience_years": "experience_years",
        "summary": "summary",
        "linkedin": "linkedin",
        "github": "github",
        "portfolio": "portfolio",
        "status": "status",
        "match_score": "match_score",
        "skills": "skills_json",
        "education": "education_json",
        "experience_history": "experience_history_json",
        "certifications": "certifications_json",
        "languages": "languages_json",
        "projects": "projects_json"
    }

    set_clauses = []
    params = []
    ph = _placeholder()

    for k, v in updates.items():
        if k in field_mappings:
            col_name = field_mappings[k]
            set_clauses.append(f"{col_name} = {ph}")
            if k in ["skills", "education", "experience_history", "certifications", "languages", "projects"]:
                params.append(json.dumps(v, ensure_ascii=False))
            elif k == "experience_years":
                params.append(float(v))
            elif k == "match_score":
                params.append(int(v))
            else:
                params.append(str(v))

    if not set_clauses:
        return get_candidate_by_id(candidate_id)

    set_clauses.append("updated_at = CURRENT_TIMESTAMP")
    sql = f"UPDATE candidates SET {', '.join(set_clauses)} WHERE id = {ph}"
    params.append(candidate_id)

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, tuple(params))
        if DB_TYPE == "sqlite":
            conn.commit()
        return get_candidate_by_id(candidate_id)
    finally:
        conn.close()


def delete_candidate(candidate_id: str) -> bool:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        ph = _placeholder()
        cursor.execute(f"DELETE FROM candidates WHERE id = {ph}", (candidate_id,))
        if DB_TYPE == "sqlite":
            conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def clear_all_candidates():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM candidates")
        if DB_TYPE == "sqlite":
            conn.commit()
    finally:
        conn.close()


def restore_bundled_db() -> int:
    """Restore all candidates from bundled hr_dashboard.sqlite3 into the active database."""
    if not os.path.exists(BUNDLED_SQLITE_PATH):
        return 0
    if DB_TYPE == "sqlite":
        if os.path.abspath(SQLITE_PATH) != os.path.abspath(BUNDLED_SQLITE_PATH):
            shutil.copy2(BUNDLED_SQLITE_PATH, SQLITE_PATH)
        return len(get_all_candidates())
    # For Postgres / MySQL: read rows from bundled SQLite and insert into cloud DB
    src = sqlite3.connect(BUNDLED_SQLITE_PATH)
    src.row_factory = sqlite3.Row
    try:
        rows = [row_to_dict(r) for r in src.execute("SELECT * FROM candidates").fetchall()]
    finally:
        src.close()
    count = 0
    for r in rows:
        try:
            add_candidate(r)
            count += 1
        except Exception:
            pass
    return count


# Ensure SQL table exists on import
try:
    init_db()
except Exception as e:
    print(f"DB init warning: {e}")
