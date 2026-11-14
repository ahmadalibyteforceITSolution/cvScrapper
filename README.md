# HR TalentHub • CV Scraping, Intelligence & Rearrangement Dashboard

An enterprise-ready **Human Resources (HR) CV Parsing & Rearrangement Dashboard** built with FastAPI, PyMuPDF, python-docx, ReportLab, and OpenPyXL.

Designed for HR teams and recruiters to upload multiple CVs in bulk, automatically scrape key candidate information, arrange candidate profiles cleanly, and export data seamlessly into **Excel (.xlsx)**, **Word (.docx)**, and **PDF (.pdf)** formats.

---

## 🌟 Key Features

1. **Multi-Format Bulk CV Scraping**:
   - Supports **PDF (.pdf)**, **Word (.docx, .doc)**, and text files.
   - Drag & drop or pick **single or multiple CV files** simultaneously.
   - Extracts:
     - Full Candidate Name
     - Target / Current Job Role
     - Email Address & Phone Number (international & domestic)
     - LinkedIn, GitHub, and Portfolio URLs
     - Comprehensive Skills Detection (Tech, HR, Sales, Management, Design)
     - Total Years of Experience
     - Education & Credentials (Degrees, Institutions, Graduation Years)
     - Arranged Professional Executive Summary
     - ATS Match Suitability Score (0 - 100%)

2. **HR Recruitment Dashboard**:
   - Live KPI Metrics: Total CVs Processed, Shortlisted, Interview Stage, Seniority (Avg. Experience).
   - Real-time search across candidate names, skills, job titles, and emails.
   - Filtering by HR Status (`New`, `Shortlisted`, `Interviewing`, `On Hold`, `Rejected`).
   - Filtering by Experience bracket (`0-2 yrs`, `3-5 yrs`, `5+ yrs`).
   - Instant inline status dropdown update.

3. **CV Rearrangement & Data Editing Drawer**:
   - Review and fine-tune scraped fields.
   - Rearrange executive summaries and skill tags.
   - Modify target roles or candidate details with instant persistence.

4. **Multi-Format Export Engine**:
   - **Master Excel Spreadsheet (.xlsx)**: Aggregates all (or filtered) parsed CV candidates into a structured ATS candidate tracker with color-coded status badges, formatted headers, and auto-sized columns.
   - **Standardized Word Document (.docx)**: Re-formats and arranges the candidate's CV into a modern, polished Word document ready for client submission.
   - **Executive PDF CV Brief (.pdf)**: Generates a clean, branded candidate briefing sheet with skill tables and credentials.

---

## 🚀 Quick Start

### 1. Launch the Dashboard
Simply double-click `start_dashboard.bat` or run in terminal:

```bash
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Access the Web Dashboard
Open your web browser and navigate to:
[http://127.0.0.1:8000](http://127.0.0.1:8000)

### 3. Immediate Demonstration
Click the **"Load Sample CVs"** button at the top of the dashboard to immediately populate realistic candidate profiles across Engineering, HR Management, Data Science, Product Management, and Digital Marketing!
