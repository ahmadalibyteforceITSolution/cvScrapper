import re
import os
from typing import Dict, Any, List, Optional
import pymupdf as fitz
import docx

# Comprehensive list of standard skills across technical, HR, business, finance, and creative fields
CORE_SKILLS_DB = [
    # Programming & Tech
    "Python", "JavaScript", "TypeScript", "React", "Node.js", "Angular", "Vue.js", "Vue",
    "Java", "C++", "C#", ".NET", "PHP", "Ruby", "Golang", "Rust", "Swift", "Kotlin", "Dart", "Flutter",
    "HTML5", "CSS3", "Tailwind CSS", "Bootstrap", "Next.js", "Express.js", "Django", "FastAPI", "Flask",
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Oracle", "Cassandra", "DynamoDB",
    "AWS", "Azure", "Google Cloud", "GCP", "Docker", "Kubernetes", "CI/CD", "Jenkins", "Git", "GitHub", "GitLab", "Linux",
    "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "NLP", "Computer Vision", "LLMs",
    "Data Analysis", "Pandas", "NumPy", "Scikit-Learn", "Power BI", "Tableau", "Excel", "ETL", "Spark",
    
    # HR & Operations
    "Talent Acquisition", "Technical Recruiting", "HRIS", "Onboarding", "Offboarding", "Employee Relations",
    "Performance Management", "Payroll", "HR Policies", "Labor Law", "Compensation & Benefits",
    "Workday", "BambooHR", "Greenhouse", "Lever", "Applicant Tracking System", "ATS", "Talent Sourcing",
    
    # Management & Strategy
    "Project Management", "Agile", "Scrum", "Kanban", "Jira", "Confluence", "Product Strategy",
    "Stakeholder Management", "Leadership", "Budgeting", "Risk Management", "Business Analysis",
    "Negotiation", "Change Management", "Team Building", "Client Relations", "Strategic Planning",
    
    # Marketing & Sales
    "Digital Marketing", "SEO", "SEM", "Content Strategy", "Social Media Marketing",
    "HubSpot", "Salesforce", "CRM", "Email Marketing", "Lead Generation", "Brand Strategy",
    "Google Analytics", "Copywriting", "B2B Sales", "Cold Calling", "Public Relations",
    
    # Design & Creative
    "UI/UX Design", "Figma", "Adobe XD", "Photoshop", "Illustrator", "InDesign", "Wireframing", "Prototyping", "Design Systems",
    
    # Architecture, Interior Design & Site Supervision
    "Architecture", "Architectural Design", "AutoCAD", "Revit", "BIM", "SketchUp", "3ds Max", "Lumion", "V-Ray", "Rhino",
    "ArchiCAD", "Working Drawings", "Elevation Drawings", "Urban Planning", "Landscape Architecture", "Building Codes", "Site Planning",
    
    # Interior Design
    "Interior Design", "Interior Architecture", "Space Planning", "FF&E", "Mood Boards", "Material Selection", "Lighting Design",
    "Joinery Details", "Furniture Design", "Color Palette", "3D Visualization", "Residential Interiors", "Commercial Interiors", "Fit-out",
    
    # Site Supervision & Construction
    "Site Supervision", "Site Management", "Construction Supervision", "Site Engineer", "Quality Control", "Quality Assurance",
    "Site Inspections", "Health & Safety", "HSE", "Contractor Coordination", "BOQ", "Bill of Quantities", "Material Inspection",
    "Daily Progress Report", "Finishing Works", "Structural Execution", "Concrete Works", "Surveying"
]

DEGREE_PATTERNS = [
    r"(?i)\b(ph\.?d|doctorate|doctor of philosophy)\b",
    r"(?i)\b(master(?:'s)?(?:\s+of\s+[A-Za-z\s]+)?|m\.?arch|m\.?s\.?|m\.?a\.?|m\.?b\.?a\.?|m\.?tech|m\.?eng|m\.?sc|m\.?com)\b",
    r"(?i)\b(bachelor(?:'s)?(?:\s+of\s+[A-Za-z\s]+)?|b\.?arch|b\.?s\.?|b\.?a\.?|b\.?e\.?|b\.?tech|b\.?com|b\.?ba|b\.?sc)\b",
    r"(?i)\b(associate(?:'s)?(?:\s+degree)?|diploma)\b",
    r"(?i)\b(high\s+school|secondary\s+school|matriculation|a-levels|o-levels)\b"
]

COMMON_JOB_TITLES = [
    # Architecture, Interior & Construction
    "Architect", "Senior Architect", "Project Architect", "Architectural Designer", "BIM Architect",
    "Interior Designer", "Senior Interior Designer", "Interior Architect", "Interior Stylist",
    "Site Supervisor", "Construction Site Supervisor", "Site Engineer", "Civil Site Supervisor", "Finishing Supervisor",
    
    # Software & Tech
    "Software Engineer", "Senior Software Engineer", "Full Stack Developer", "Backend Developer", "Frontend Developer",
    "Data Scientist", "Data Analyst", "Machine Learning Engineer", "DevOps Engineer", "Cloud Architect", "Solutions Architect",
    "Product Manager", "Project Manager", "Scrum Master", "Engineering Manager", "Technical Lead",
    "HR Manager", "Talent Acquisition Specialist", "HR Generalist", "Technical Recruiter", "HR Director",
    "Business Analyst", "Marketing Manager", "Digital Marketer", "SEO Specialist", "Content Writer",
    "UI/UX Designer", "Product Designer", "Graphic Designer", "Financial Analyst", "Accountant",
    "Operations Manager", "Sales Executive", "Account Executive", "Customer Success Lead"
]

WORLD_LANGUAGES = [
    "English", "Spanish", "French", "German", "Mandarin", "Chinese", "Arabic", "Hindi", "Urdu",
    "Portuguese", "Russian", "Japanese", "Italian", "Dutch", "Turkish", "Korean", "Polish"
]

CERTIFICATION_KEYWORDS = [
    "AWS Certified", "Azure Certified", "GCP Certified", "Google Cloud Certified", "PMP", "Scrum Master",
    "CISSP", "CompTIA", "Cisco", "CCNA", "CCNP", "ITIL", "SHRM-CP", "SHRM-SCP", "PHR", "SPHR", "Six Sigma"
]


def extract_raw_text(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        text_chunks = []
        with fitz.open(file_path) as doc:
            for page in doc:
                text_chunks.append(page.get_text("text"))
        return "\n".join(text_chunks)
    elif ext in [".docx", ".doc"]:
        try:
            doc = docx.Document(file_path)
            full_text = []
            for p in doc.paragraphs:
                if p.text.strip():
                    full_text.append(p.text.strip())
            for t in doc.tables:
                for row in t.rows:
                    row_data = [c.text.strip() for c in row.cells if c.text.strip()]
                    if row_data:
                        full_text.append(" | ".join(row_data))
            return "\n".join(full_text)
        except Exception:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()


def extract_candidate_name(text: str, filename: str = "") -> str:
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    disallowed = {
        "curriculum", "vitae", "resume", "cv", "profile", "contact",
        "experience", "education", "skills", "page", "summary", "email",
        "phone", "address", "career", "objective", "professional", "personal", "details",
        "core", "expertise", "competencies", "qualification", "qualifications", "overview",
        "engineer", "developer", "manager", "lead", "specialist", "designer", "analyst"
    }

    # 1. First check if filename has candidate name (e.g. "Ahmad Ali CV (1).pdf")
    if filename:
        base = os.path.splitext(os.path.basename(filename))[0]
        base = re.sub(r'[\(\[\{].*?[\)\]\}]', '', base)  # Remove (1), (copy), etc.
        base_clean = re.sub(r'[_ -]+', ' ', base)
        base_words = [w.capitalize() for w in base_clean.split() if w.lower() not in disallowed and len(w) > 1 and w.isalpha()]
        if 2 <= len(base_words) <= 4:
            return " ".join(base_words)

    # 2. Inspect first 15 lines of CV text
    for line in lines[:15]:
        cleaned = re.sub(r'[^a-zA-Z\s]', '', line).strip()
        words = cleaned.split()
        if 2 <= len(words) <= 4:
            if not any(w.lower() in disallowed for w in words):
                if all(w.istitle() or w.isupper() for w in words):
                    return " ".join([w.capitalize() for w in words])

    return "Candidate Name Not Detected"


def extract_email(text: str) -> Optional[str]:
    match = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', text)
    return match.group(0).strip() if match else None


def extract_phone(text: str) -> Optional[str]:
    phone_regex = r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}'
    matches = re.findall(phone_regex, text)
    for m in matches:
        digits = re.sub(r'\D', '', m)
        if 8 <= len(digits) <= 15:
            return m.strip()
    return None


def extract_location(text: str) -> str:
    lines = text.split("\n")[:20]
    loc_pattern = r'\b([A-Za-z\s]+),\s*([A-Za-z]{2,}|USA|UK|Canada|Germany|France|Pakistan|India|UAE)\b'
    for line in lines:
        match = re.search(loc_pattern, line)
        if match and not any(kw in line.lower() for kw in ["university", "college", "school"]):
            return match.group(0).strip()
    return ""


def extract_links(text: str) -> Dict[str, Optional[str]]:
    li = re.search(r'(https?://(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_-]+)', text, re.I)
    gh = re.search(r'(https?://(?:www\.)?github\.com/[a-zA-Z0-9_-]+)', text, re.I)
    web = re.search(r'(https?://(?:www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?)', text)
    
    portfolio = None
    if web:
        url = web.group(1)
        if not ("linkedin" in url.lower() or "github" in url.lower()):
            portfolio = url
            
    return {
        "linkedin": li.group(1) if li else "",
        "github": gh.group(1) if gh else "",
        "portfolio": portfolio or ""
    }


def extract_current_title(text: str) -> str:
    text_lower = text.lower()
    for title in COMMON_JOB_TITLES:
        pattern = r'\b' + re.escape(title.lower()) + r'\b'
        if re.search(pattern, text_lower):
            return title
    return "Professional"


def extract_skills(text: str) -> List[str]:
    detected = set()
    text_lower = text.lower()

    # 1. Match from skills dictionary
    for skill in CORE_SKILLS_DB:
        pattern = r'\b' + re.escape(skill.lower()) + r'\b'
        if re.search(pattern, text_lower):
            detected.add(skill)

    # 2. Dynamically capture skills listed under Skills section
    lines = text.split("\n")
    in_skills_section = False
    for line in lines:
        clean_l = line.strip()
        if re.match(r'(?i)^(technical\s+)?skills(\s+&\s+competencies)?:?', clean_l):
            in_skills_section = True
            continue
        elif in_skills_section:
            if re.match(r'(?i)^(experience|education|projects|certifications|work history):?', clean_l):
                in_skills_section = False
                break
            # Split bullets or commas
            tokens = re.split(r'[,•|;*]', clean_l)
            for t in tokens:
                item = t.strip()
                if 2 <= len(item) <= 25 and not any(char in item for char in ["http", "@", "(", ")"]):
                    detected.add(item.capitalize())

    return sorted(list(detected))


def extract_experience_years(text: str) -> float:
    explicit_patterns = [
        r'(?:estimated\s+experience|exp)\s*:\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?)?',
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|expertise|excellence|demonstrated)',
        r'(?:with|over|around|have)\s+(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\b',
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\b'
    ]
    for pattern in explicit_patterns:
        match = re.search(pattern, text, re.I)
        if match:
            try:
                val = float(match.group(1))
                if 0.5 <= val <= 40.0:
                    return val
            except ValueError:
                pass

    # Date range calculations
    year_range_pattern = r'\b(20[0-2]\d|199\d)\s*(?:-|–|to)\s*(20[0-2]\d|present|current)\b'
    matches = re.findall(year_range_pattern, text, re.I)
    if matches:
        current_year = 2026
        years = []
        for start, end in matches:
            s_year = int(start)
            e_year = current_year if end.lower() in ["present", "current"] else int(end)
            if 0 <= (e_year - s_year) <= 30:
                years.append(e_year - s_year)
        if years:
            return float(min(round(sum(years), 1), 35.0))
            
    return 0.0


def extract_experience_history(text: str) -> List[Dict[str, str]]:
    """Extract work history items: Company, Role, Period, Summary."""
    history = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    in_exp = False
    
    for i, line in enumerate(lines):
        if re.match(r'(?i)^(work\s+)?experience|employment\s+history|professional\s+experience', line):
            in_exp = True
            continue
        elif in_exp:
            if re.match(r'(?i)^(education|skills|certifications|projects|languages|awards):?', line):
                break
                
            # Detect date range on this line or nearby
            date_match = re.search(r'\b(20\d\d|19\d\d)\s*(?:-|–|to)\s*(20\d\d|present|current)\b', line, re.I)
            if date_match:
                period = date_match.group(0)
                role_company = re.sub(re.escape(period), '', line).strip(' |-–:,')
                desc = lines[i+1] if i+1 < len(lines) else ""
                history.append({
                    "role_company": role_company or "Work Experience",
                    "period": period,
                    "description": desc[:200]
                })
                
    return history[:5]


def extract_education(text: str) -> List[Dict[str, str]]:
    education_entries = []
    lines = text.split("\n")
    
    for i, line in enumerate(lines):
        for pattern in DEGREE_PATTERNS:
            match = re.search(pattern, line)
            if match:
                degree = line.strip()
                institution = ""
                for j in range(1, 3):
                    if i + j < len(lines):
                        cand = lines[i + j].strip()
                        if any(kw in cand.lower() for kw in ["university", "college", "institute", "school", "academy"]):
                            institution = cand
                            break
                            
                year_match = re.search(r'\b(19\d\d|20\d\d)\b', line + " " + institution)
                year = year_match.group(1) if year_match else ""
                
                education_entries.append({
                    "degree": degree[:120],
                    "institution": institution[:120] if institution else "University / Institute",
                    "year": year
                })
                break
                
    seen = set()
    unique = []
    for e in education_entries:
        if e["degree"] not in seen:
            seen.add(e["degree"])
            unique.append(e)
    return unique[:4]


def extract_certifications(text: str) -> List[str]:
    certs = []
    for kw in CERTIFICATION_KEYWORDS:
        if re.search(r'\b' + re.escape(kw) + r'\b', text, re.I):
            certs.append(kw)
    return list(set(certs))


def extract_languages(text: str) -> List[str]:
    langs = []
    for lang in WORLD_LANGUAGES:
        if re.search(r'\b' + re.escape(lang) + r'\b', text, re.I):
            langs.append(lang)
    return list(set(langs))


def extract_projects(text: str) -> List[Dict[str, str]]:
    projects = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    in_proj = False
    for i, line in enumerate(lines):
        if re.match(r'(?i)^projects|key\s+projects', line):
            in_proj = True
            continue
        elif in_proj:
            if re.match(r'(?i)^(education|skills|certifications|experience):?', line):
                break
            if line.startswith("•") or line.startswith("-") or ":" in line:
                projects.append({"title": line[:100], "details": lines[i+1][:150] if i+1 < len(lines) else ""})
    return projects[:4]


def extract_summary(text: str) -> str:
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    headers = ["summary", "professional summary", "executive summary", "profile", "about me", "career objective", "objective"]
    stops = ["experience", "education", "skills", "competencies", "projects", "certifications", "overview"]

    for i, line in enumerate(lines[:30]):
        if any(line.lower() == h or line.lower().startswith(h + ":") for h in headers):
            captured = []
            for j in range(1, 5):
                if i + j < len(lines):
                    next_l = lines[i + j]
                    if any(kw in next_l.lower() for kw in stops):
                        break
                    captured.append(next_l)
            if captured:
                return " ".join(captured)

    # Fallback to lines 2-5
    fallback = []
    for line in lines[2:6]:
        if len(line.split()) > 5 and not any(kw in line.lower() for kw in ["email", "phone", "http", "skills", "education", "competencies"]):
            fallback.append(line)
            if len(fallback) >= 2:
                break
    return " ".join(fallback) if fallback else "Demonstrated domain experience with proven track record in driving business results and cross-functional team success."


def calculate_match_score(profile: Dict[str, Any]) -> int:
    score = 25
    if profile.get("name") and profile["name"] != "Candidate Name Not Detected":
        score += 15
    if profile.get("email"):
        score += 15
    if profile.get("phone"):
        score += 10
    if profile.get("skills") and len(profile["skills"]) >= 3:
        score += min(len(profile["skills"]) * 2, 20)
    if profile.get("experience_years", 0) > 0:
        score += 10
    if profile.get("education") and len(profile["education"]) > 0:
        score += 10
    return min(score, 100)


def detect_profession(text: str, title: str, skills: List[str]) -> str:
    """
    Intelligently classify candidate into a core profession category
    including Architect, Interior Designer, Site Supervisor, SEO, Graphic Designer, etc.
    """
    combined = (title + " " + " ".join(skills) + " " + text[:3000]).lower()

    # 1. Site Supervisor / Construction Supervision
    if any(k in combined for k in ["site supervisor", "site supervision", "construction supervisor", "civil supervisor", "site engineer", "site in-charge", "site execution", "site management", "finishing supervisor"]):
        return "Site Supervisor"

    # 2. Interior Designer
    if any(k in combined for k in ["interior designer", "interior design", "interior decorator", "interior styling", "space planning", "ff&e", "fit-out", "furniture design"]):
        return "Interior Designer"

    # 3. Architect / Architectural Designer
    if any(k in combined for k in ["architect", "architecture", "b.arch", "m.arch", "architectural designer", "architectural design", "project architect", "architectural drawings", "revit", "bim modeler", "lumion", "sketchup"]):
        # Disallow software architect if purely construction
        if not any(k in combined for k in ["cloud architect", "aws certified", "solutions architect", "software architect"]):
            return "Architect"
        else:
            return "Solutions Architect"

    # 4. SEO & Search Engine Optimization
    if any(k in combined for k in ["seo specialist", "search engine optimization", "on-page seo", "off-page seo", "google search console", "semrush", "ahrefs", "backlinks", "keyword research"]):
        return "SEO Specialist"

    # 5. Graphic Design & Creative Arts
    if any(k in combined for k in ["graphic designer", "graphic design", "coreldraw", "illustrator", "photoshop", "banner design", "logo design", "vector", "brand identity design"]):
        return "Graphic Designer"

    # 6. UI/UX Design
    if any(k in combined for k in ["ui/ux", "ux designer", "ui designer", "wireframing", "prototyping", "figma", "adobe xd", "user experience designer"]):
        return "UI/UX Designer"

    # 7. Full Stack Developer
    if any(k in combined for k in ["full stack", "fullstack", "mern stack", "mean stack"]):
        return "Full Stack Developer"

    # 8. Backend Developer
    if any(k in combined for k in ["backend developer", "back-end developer", "fastapi", "django", "spring boot", "node.js developer", "express.js", "laravel", "microservices"]):
        return "Backend Developer"

    # 9. Frontend Developer
    if any(k in combined for k in ["frontend developer", "front-end developer", "react developer", "vue developer", "angular developer", "next.js", "tailwind css"]):
        return "Frontend Developer"

    # 10. Mobile App Developer
    if any(k in combined for k in ["flutter", "react native", "android developer", "ios developer", "swift", "kotlin developer", "mobile developer"]):
        return "Mobile App Developer"

    # 11. Data Science & AI/ML
    if any(k in combined for k in ["data scientist", "machine learning", "deep learning", "nlp", "computer vision", "tensorflow", "pytorch", "data analyst"]):
        return "Data Scientist / AI"

    # 12. DevOps & Cloud Engineer
    if any(k in combined for k in ["devops", "cloud engineer", "cloud architect", "kubernetes", "docker", "ci/cd", "aws certified", "terraform", "jenkins"]):
        return "DevOps / Cloud"

    # 13. HR & Talent Acquisition
    if any(k in combined for k in ["hr manager", "human resources", "talent acquisition", "technical recruiter", "recruiting specialist", "hr generalist", "hris", "payroll"]):
        return "HR Specialist"

    # 14. Digital Marketing
    if any(k in combined for k in ["digital marketing", "social media manager", "performance marketer", "meta ads", "google ads", "email marketing", "hubspot"]):
        return "Digital Marketing"

    # 15. Project / Product Manager
    if any(k in combined for k in ["product manager", "project manager", "scrum master", "agile coach", "pmp"]):
        return "Project / Product Manager"

    # 16. Content Writer
    if any(k in combined for k in ["content writer", "copywriter", "technical writer", "seo writer", "content strategist"]):
        return "Content Writer"

    # 17. Finance & Accounting
    if any(k in combined for k in ["accountant", "financial analyst", "bookkeeper", "cpa", "auditor", "accounts executive"]):
        return "Accountant / Finance"

    # Fallback to title if descriptive
    if title and title != "Professional":
        return title

    return "General / Specialist"


def parse_cv_file(file_path: str) -> Dict[str, Any]:
    filename = os.path.basename(file_path)
    raw_text = extract_raw_text(file_path)

    name = extract_candidate_name(raw_text, filename)
    title = extract_current_title(raw_text)
    email = extract_email(raw_text)
    phone = extract_phone(raw_text)
    location = extract_location(raw_text)
    links = extract_links(raw_text)
    skills = extract_skills(raw_text)
    profession = detect_profession(raw_text, title, skills)
    exp_years = extract_experience_years(raw_text)
    exp_history = extract_experience_history(raw_text)
    education = extract_education(raw_text)
    certifications = extract_certifications(raw_text)
    languages = extract_languages(raw_text)
    projects = extract_projects(raw_text)
    summary = extract_summary(raw_text)

    profile = {
        "filename": filename,
        "name": name,
        "title": title,
        "profession": profession,
        "email": email or "",
        "phone": phone or "",
        "location": location or "",
        "experience_years": exp_years,
        "skills": skills,
        "education": education,
        "experience_history": exp_history,
        "certifications": certifications,
        "languages": languages,
        "projects": projects,
        "summary": summary,
        "linkedin": links.get("linkedin") or "",
        "github": links.get("github") or "",
        "portfolio": links.get("portfolio") or "",
        "raw_text_preview": raw_text[:2000] if raw_text else "",
        "status": "New"
    }

    profile["match_score"] = calculate_match_score(profile)
    return profile
