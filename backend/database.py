import os
import json
import uuid
import sqlite3
from typing import List, Dict, Any, Optional
from datetime import datetime

# Load environment configuration if available
DB_TYPE = os.getenv("DB_TYPE", "sqlite").lower()  # "sqlite" or "mysql"
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "")
DB_NAME = os.getenv("DB_NAME", "hr_cv_db")
DB_PORT = int(os.getenv("DB_PORT", 3306))

# On Vercel, serverless filesystem is read-only except /tmp
if os.getenv("VERCEL"):
    SQLITE_PATH = "/tmp/hr_dashboard.sqlite3"
else:
    SQLITE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hr_dashboard.sqlite3")


def get_connection():
    if DB_TYPE == "mysql":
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
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        return conn


def init_db():
    """Initialize database tables from schema.sql and apply migrations."""
    schema_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = get_connection()
    try:
        cursor = conn.cursor()
        if DB_TYPE == "mysql":
            for statement in schema_sql.split(";"):
                stmt = statement.strip()
                if stmt:
                    try:
                        cursor.execute(stmt)
                    except Exception:
                        pass
        else:
            # Check if table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='candidates'")
            table_exists = cursor.fetchone()
            if table_exists:
                # Ensure profession column exists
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
    if isinstance(row, sqlite3.Row):
        d = dict(row)
    else:
        d = dict(row)
        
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
        return [row_to_dict(r) for r in rows]
    finally:
        conn.close()


def get_candidate_by_id(candidate_id: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if DB_TYPE == "mysql":
            cursor.execute("SELECT * FROM candidates WHERE id = %s", (candidate_id,))
        else:
            cursor.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,))
        row = cursor.fetchone()
        return row_to_dict(row) if row else None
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
        sql = """
            INSERT INTO candidates (
                id, name, title, profession, email, phone, location, experience_years,
                skills_json, education_json, experience_history_json,
                certifications_json, languages_json, projects_json,
                summary, linkedin, github, portfolio, status, match_score, filename, raw_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        if DB_TYPE == "mysql":
            sql = sql.replace("?", "%s")
            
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
        if DB_TYPE != "mysql":
            conn.commit()
            
        return get_candidate_by_id(cand_id)
    finally:
        conn.close()


def update_candidate(candidate_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    # Map frontend keys to SQL columns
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

    for k, v in updates.items():
        if k in field_mappings:
            col_name = field_mappings[k]
            placeholder = "%s" if DB_TYPE == "mysql" else "?"
            set_clauses.append(f"{col_name} = {placeholder}")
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

    # updated_at
    set_clauses.append("updated_at = CURRENT_TIMESTAMP")
    
    placeholder = "%s" if DB_TYPE == "mysql" else "?"
    sql = f"UPDATE candidates SET {', '.join(set_clauses)} WHERE id = {placeholder}"
    params.append(candidate_id)

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, tuple(params))
        if DB_TYPE != "mysql":
            conn.commit()
        return get_candidate_by_id(candidate_id)
    finally:
        conn.close()


def delete_candidate(candidate_id: str) -> bool:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        sql = "DELETE FROM candidates WHERE id = %s" if DB_TYPE == "mysql" else "DELETE FROM candidates WHERE id = ?"
        cursor.execute(sql, (candidate_id,))
        if DB_TYPE != "mysql":
            conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def clear_all_candidates():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM candidates")
        if DB_TYPE != "mysql":
            conn.commit()
    finally:
        conn.close()


# Ensure SQL table exists on import
init_db()
