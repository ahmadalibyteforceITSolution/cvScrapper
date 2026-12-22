# HR TalentHub • CV Scraping, Intelligence & Rearrangement Dashboard

An enterprise-ready **Human Resources (HR) CV Parsing, SQL Storage & Rearrangement Dashboard** built with FastAPI, PyMuPDF, python-docx, ReportLab, and OpenPyXL.

Designed for HR teams and recruiters to upload multiple CVs in bulk, automatically scrape key candidate information, arrange candidate profiles cleanly, store everything in a persistent SQL database (SQLite / MySQL), and export data seamlessly into a **Master 2-Sheet Excel (.xlsx)**, **Standardized Word (.docx)**, and **Branded PDF (.pdf)** formats.

---

## 🌟 Key Features

1. **Multi-Format Bulk CV Scraping**:
   - Supports **PDF (.pdf)**, **Word (.docx, .doc)**, and text files.
   - Drag & drop or pick **single or multiple CV files** simultaneously.
   - Extracts:
     - Full Candidate Name (with middle initial support, stripping title noise)
     - Target / Current Job Role
     - Profession Classification (Architect, Interior Designer, Site Supervisor, Full Stack Developer, AI/Data Scientist, HR, Marketing, etc.)
     - Email Address & Phone Number (international & domestic formats)
     - LinkedIn, GitHub, and Portfolio URLs (via text analysis & embedded PDF hyperlinks)
     - Comprehensive Skills Detection (100+ domain skills + dynamic section extraction)
     - Total Years of Experience (calculated from dates and explicit mentions)
     - Work Experience History (Company, Role, Dates, and Detailed Responsibilities)
     - Education & Credentials (Degrees, Institutions, Graduation Years)
     - Certifications & Licenses (AWS, PMP, Scrum Master, LEED, OSHA, etc.)
     - Spoken Languages (English, Urdu, Arabic, Spanish, French, German, etc.)
     - Key Projects & Portfolio Items
     - Professional Executive Summary / Profile Bio
     - ATS Match Suitability Score (0 - 100%)
     - Full Un-truncated Raw Extracted Text (stored in SQL)

2. **Persistent SQL Database Storage**:
   - Auto-migrating SQL table structure (compatible with **SQLite** and **MySQL / MariaDB / cPanel phpMyAdmin**).
   - Preserves all 22+ granular fields, raw text, and timestamps.

3. **Master 2-Sheet Excel Export Engine**:
   - **Sheet 1: `Candidates Overview`**: ATS recruitment dashboard summary with color-coded status badges, formatted headers, and auto-sized columns.
   - **Sheet 2: `Complete Scraped Details`**: Granular breakdown exporting every single field scraped from the CV (Experience history, Projects, Education, Certifications, Languages, Links, Summary, and Raw Text).

4. **Web UI & CLI Tools**:
   - Web Dashboard: Live KPIs, drag & drop dropzone, real-time filters, rearrangement drawer, and single/bulk exporters.
   - CLI Tool (`scrape_and_export.py`): Scrape any folder of CVs directly from the terminal, save to SQL, and generate the master Excel spreadsheet in one command.

---

## 🚀 Quick Start

### Option A: Launch the Web Dashboard
Double-click `start_dashboard.bat` or run:
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
Open your browser to: **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

1. Click **"Load Sample CVs"** or upload your own resumes via drag & drop.
2. Click **"Export Master Excel"** to download the comprehensive 2-sheet spreadsheet.

---

### Option B: Command Line (CLI) Scraping & Export
To scrape CVs from the default folders (`sample_cvs/` and `uploads/`), save to the SQL database, and export to Excel:
```bash
python scrape_and_export.py
```

To scrape a custom folder of CVs:
```bash
python scrape_and_export.py --folder "C:/path/to/my/cvs" --export "exports/My_Candidates.xlsx"
```
