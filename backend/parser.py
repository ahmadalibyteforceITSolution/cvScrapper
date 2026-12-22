import re
import os
import subprocess
import tempfile
from typing import Dict, Any, List, Optional, Tuple
import pymupdf as fitz
import docx

# Supported image extensions for OCR scanning
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}

# Comprehensive list of standard skills across technical, HR, business, finance, architecture, and creative fields
CORE_SKILLS_DB = [
    # Programming & Tech
    "Python", "JavaScript", "TypeScript", "React", "Node.js", "Angular", "Vue.js", "Vue",
    "Java", "C++", "C#", ".NET", "PHP", "Laravel", "WordPress", "Ruby", "Golang", "Rust", "Swift", "Kotlin", "Dart", "Flutter",
    "HTML5", "CSS3", "Tailwind CSS", "Bootstrap", "Next.js", "Express.js", "Django", "FastAPI", "Flask",
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Oracle", "Cassandra", "DynamoDB",
    "AWS", "Azure", "Google Cloud", "GCP", "Docker", "Kubernetes", "CI/CD", "Jenkins", "Git", "GitHub", "GitLab", "Linux",
    "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "NLP", "Computer Vision", "LLMs",
    "Data Analysis", "Pandas", "NumPy", "Scikit-Learn", "Power BI", "Tableau", "Excel", "ETL", "Spark",

    # Office & Productivity
    "Microsoft Word", "Microsoft Excel", "Microsoft PowerPoint", "MS Office", "Google Workspace", "PowerPoint", "Data Entry",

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
    "Google Analytics", "Copywriting", "B2B Sales", "Cold Calling", "Public Relations", "Script Writing",

    # Design, Creative & Media
    "UI/UX Design", "Figma", "Adobe XD", "Photoshop", "Adobe Photoshop", "Illustrator", "Adobe Illustrator",
    "InDesign", "CorelDraw", "Corel Draw", "Canva", "Adobe Premiere Pro", "Premiere Pro", "After Effects",
    "CapCut", "Video Editing", "Graphic Design", "Graphic Designing", "Wireframing", "Prototyping", "Design Systems",
    "Storyboarding",

    # Architecture, Interior Design & Drafting
    "Architecture", "Architectural Design", "Architectural Drafting", "AutoCAD", "AutoCAD 2D", "AutoCAD 3D",
    "2D Drafting", "3D Modeling", "3D Rendering", "Floor Plans", "Revit", "BIM", "SketchUp",
    "3ds Max", "Autodesk 3ds Max", "Lumion", "V-Ray", "Enscape", "Corona Renderer", "Rhino",
    "ArchiCAD", "Working Drawings", "Elevation Drawings", "Shop Drawings", "Urban Planning",
    "Landscape Architecture", "Building Codes", "Site Planning", "Exterior Design",

    # Interior Design
    "Interior Design", "Interior Architecture", "Space Planning", "FF&E", "Mood Boards", "Material Selection",
    "Lighting Design", "Joinery Details", "Furniture Design", "Color Palette", "3D Visualization",
    "Residential Interiors", "Commercial Interiors", "Fit-out",

    # Site Supervision, Civil & Construction
    "Site Supervision", "Site Management", "Construction Supervision", "Site Engineer", "Quality Control",
    "Quality Assurance", "Site Inspections", "Health & Safety", "HSE", "Contractor Coordination",
    "BOQ", "Bill of Quantities", "Quantity Surveying", "Estimation", "Cost Estimation", "Material Inspection",
    "Daily Progress Report", "Finishing Works", "Structural Execution", "Concrete Works", "Surveying",
    "Civil Engineering", "Building Construction", "Steel Fixing", "Bar Bending Schedule", "BBS",

    # Education & Teaching
    "Classroom Management", "Curriculum Development", "Lesson Planning", "Early Childhood Development",
    "Montessori", "Student Assessment", "Parent Communication", "Teaching"
]

DEGREE_PATTERNS = [
    r"(?i)\b(ph\.?\s*d\.?|doctorate|doctor\s+of\s+philosophy)\b",
    r"(?i)\b(m\.?\s*phil\.?|master(?:'s)?(?:\s+of\s+[A-Za-z\s]{2,35})?|m\.?\s*arch\.?|m\.?\s*b\.?\s*a\.?|m\.?\s*c\.?\s*s\.?|m\.?\s*s\.?\s*c\.?|m\.?\s*s\.?|m\.?\s*a\.?|m\.?\s*tech|m\.?\s*eng|m\.?\s*com)\b",
    r"(?i)\b(bachelor(?:'s)?(?:\s+of\s+[A-Za-z\s]{2,35})?|b\.?\s*arch\.?|b\.?\s*s\.?\s*c\.?\s*s\.?|b\.?\s*s\.?\s*s\.?\s*e\.?|b\.?\s*s\.?\s*i\.?\s*t\.?|b\.?\s*b\.?\s*a\.?|b\.?\s*c\.?\s*s\.?|b\.?\s*s\.?\s*c\.?|b\.?\s*s\.?|b\.?\s*a\.?|b\.?\s*e\.?|b\.?\s*tech|b\.?\s*com|ll\.?\s*b\.?)\b",
    r"(?i)\b(d\.?\s*a\.?\s*e\.?|diploma\s+of\s+associate\s+engineer(?:ing)?|associate(?:'s)?(?:\s+degree)?|diploma(?:\s+(?:in|of|\|)\s*[A-Za-z\s&]{2,40})?)\b",
    r"(?i)\b(acca|icma|ca\s+inter|chartered\s+accountant)\b",
    r"(?i)\b(intermediate|f\.?\s*sc\.?|i\.?\s*c\.?\s*s\.?|i\.?\s*com\.?|f\.?\s*a\.?|a-levels?|o-levels?|matriculation|matric|high\s+school|secondary\s+school)\b"
]

COMMON_JOB_TITLES = [
    # Architecture, Drafting, Interior & Construction
    "Senior Architect", "Project Architect", "Junior Architect", "Architectural Designer",
    "Architecture Draftsman", "Architectural Draftsman", "CAD Draftsman", "AutoCAD Draftsman",
    "Civil Draftsman", "Draftsman", "BIM Architect", "BIM Modeler", "3D Visualizer", "Architect",
    "Senior Interior Designer", "Interior Architect", "Interior Stylist", "Interior Designer",
    "Construction Site Supervisor", "Civil Site Supervisor", "Finishing Supervisor", "Site Supervisor",
    "Site Engineer", "Civil Engineer", "Quantity Surveyor", "Project Engineer", "MEP Engineer",
    "Electrical Engineer", "Mechanical Engineer", "Structural Engineer", "Sub Engineer",

    # Software & Tech
    "Senior Software Engineer", "Full Stack Developer", "Backend Developer", "Frontend Developer",
    "Software Engineer", "Web Developer", "WordPress Developer", "Laravel Developer", "PHP Developer",
    "Mobile App Developer", "Flutter Developer", "Android Developer", "iOS Developer",
    "Machine Learning Engineer", "DevOps Engineer", "Cloud Architect", "Solutions Architect",
    "Data Scientist", "Data Analyst", "IT Support Specialist", "Network Engineer",

    # Management, Business, HR, Finance
    "Product Manager", "Project Manager", "Project Coordinator", "Scrum Master", "Engineering Manager",
    "Technical Lead", "HR Manager", "HR Executive", "Talent Acquisition Specialist", "HR Generalist",
    "Technical Recruiter", "HR Director", "Business Analyst", "Business Development Executive",
    "Business Development Manager", "Marketing Manager", "Digital Marketer", "Digital Marketing Specialist",
    "Social Media Manager", "SEO Specialist", "Content Writer", "Copywriter", "Brand Ambassador",
    "UI/UX Designer", "Product Designer", "Graphic Designer", "Video Editor",
    "Financial Analyst", "Senior Accountant", "Accounts Officer", "Accountant", "Audit Officer",
    "Operations Manager", "Admin Officer", "Office Administrator", "Receptionist", "Office Assistant",
    "Sales Manager", "Sales Executive", "Account Executive", "Customer Support Representative",
    "Customer Success Lead", "Store Keeper", "Procurement Officer", "Supply Chain Manager",

    # Education & Healthcare
    "Google Certified Educator", "Co-Teacher", "Montessori Teacher", "Kindergarten Teacher",
    "School Teacher", "Lecturer", "Educator", "Teacher"
]

WORLD_LANGUAGES = [
    "English", "Spanish", "French", "German", "Mandarin", "Chinese", "Arabic", "Hindi", "Urdu",
    "Portuguese", "Russian", "Japanese", "Italian", "Dutch", "Turkish", "Korean", "Polish", "Bengali", "Punjabi"
]

CERTIFICATION_KEYWORDS = [
    "AWS Certified", "Azure Certified", "GCP Certified", "Google Cloud Certified", "Google Certified",
    "PMP", "Scrum Master", "CISSP", "CompTIA", "Cisco", "CCNA", "CCNP", "ITIL", "SHRM-CP", "SHRM-SCP",
    "PHR", "SPHR", "Six Sigma", "LEED AP", "LEED Green Associate", "Autodesk Certified",
    "Revit Certified", "OSHA 30", "OSHA 10", "NEBOSH", "IOSH", "PRINCE2", "IELTS", "PEC Registered"
]

RECOGNIZED_LOCATIONS = [
    "USA", "United States", "UK", "United Kingdom", "Canada", "Germany", "France", "Pakistan", "India",
    "UAE", "United Arab Emirates", "Saudi Arabia", "Australia", "Singapore", "Netherlands", "Qatar",
    "New York", "San Francisco", "Seattle", "Austin", "Chicago", "Boston", "Los Angeles", "London",
    "Dubai", "Abu Dhabi", "Sharjah", "Toronto", "Vancouver", "Berlin", "Munich", "Paris",
    "Lahore", "Karachi", "Islamabad", "Rawalpindi", "Faisalabad", "Multan", "Sahiwal", "Gujranwala",
    "Sialkot", "Peshawar", "Quetta", "Hyderabad", "Bahawalpur", "Sargodha", "Abbottabad", "Gujrat",
    "Sheikhupura", "Kasur", "Okara", "Jhelum", "Mardan", "Rahim Yar Khan",
    "DHA", "Bahria Town", "Johar Town", "Model Town", "Gulberg", "Wapda Town", "Cavalry Ground",
    "Riyadh", "Jeddah", "Dammam", "Doha", "Sydney", "Melbourne", "Bangalore", "Mumbai", "Delhi"
]

TITLE_DISALLOWED_WORDS = {
    "curriculum", "vitae", "resume", "cv", "profile", "contact", "contacts", "info", "information",
    "experience", "education", "skills", "page", "summary", "email", "mail", "gmail", "yahoo", "hotmail",
    "phone", "mobile", "cell", "whatsapp", "tel", "telephone", "address", "location", "residence",
    "career", "objective", "professional", "personal", "details", "bio", "about", "me",
    "core", "expertise", "competencies", "qualification", "qualifications", "overview", "services",
    "engineer", "developer", "manager", "lead", "specialist", "designer", "analyst", "draftsman",
    "architect", "architecture", "architectural", "supervisor", "senior", "junior", "intern", "internship",
    "associate", "director", "head", "officer", "consultant", "candidate", "name", "file", "scanned",
    "teacher", "educator", "accountant", "coordinator", "executive", "assistant", "technician",
    "certified", "google", "level", "brand", "ambassador", "civil", "mechanical", "electrical",
    "autocad", "sketchup", "revit", "diploma", "dae", "matric", "intermediate", "bachelor", "master",
    "languages", "strengths", "references", "projects", "portfolio", "work", "history", "employment",
    "certifications", "awards", "hobbies", "interests", "declaration", "date", "birth", "cnic",
    "father", "sibling", "siblings", "salary", "expected", "last", "live", "joining", "pending",
    "reject", "rejected", "shortlisted", "growth", "bylaws", "wants", "learn", "exp", "years", "year",
    "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
    "lahore", "karachi", "islamabad", "rawalpindi", "faisalabad", "multan", "sahiwal", "pakistan",
    "dubai", "uae", "saudi", "arabia", "riyadh", "london", "uk", "usa", "dha", "phase", "town", "city",
    "road", "street", "house", "block", "sector", "colony", "garden", "park", "society",
    "site", "measurement", "analysis", "management", "construction", "design", "drawing", "drawings",
    "planning", "supervision", "estimation", "surveying", "modeling", "visualization", "drafting",
    # Institutions, organizations, software, personal-info labels (prevent false names)
    "school", "college", "university", "institute", "academy", "high", "model", "government", "govt",
    "cantt", "board", "kpbte", "bise", "associates", "company", "pvt", "ltd", "limited", "center", "centre",
    "hospital", "clinic", "studio", "builders", "developers", "enterprises", "solutions", "group", "agency",
    "foundation", "trust", "bank", "adobe", "photoshop", "illustrator", "lumion", "enscape", "vray", "max",
    "microsoft", "office", "word", "excel", "powerpoint", "canva", "corel", "figma", "python", "java",
    "religion", "muslim", "islam", "christian", "nationality", "pakistani", "marital", "single", "married",
    "gender", "male", "female", "objectives", "creative", "annual", "art", "arts", "exhibition", "emergency",
    "student", "science", "commerce", "computer", "technology", "engineering", "available", "request",
    "biography", "cont", "consulation", "consultation", "culture", "for", "and", "the", "of", "with"
}

HONORIFIC_PREFIXES = {"mr", "ms", "mrs", "miss", "dr", "engr", "ar", "prof"}

COMMON_PAK_FIRST_NAMES = {
    "muhammad", "mohammad", "mohammed", "ahmad", "ahmed", "ali", "usman", "umar", "omar", "bilal",
    "hamza", "hassan", "hasan", "hussain", "husain", "salman", "waqar", "farhan", "imran", "kamran",
    "adnan", "irfan", "rizwan", "arslan", "arsalan", "danish", "faisal", "faizan", "fahad", "furqan",
    "haris", "huzaifa", "ibrahim", "ismail", "junaid", "kashif", "khalid", "majid", "maqbool", "maqsood",
    "mudassir", "mudassar", "muzammil", "nadeem", "naeem", "nasir", "naveed", "noman", "nouman", "qasim",
    "rafiq", "rashid", "rehan", "saad", "saeed", "sajid", "sajjad", "saqib", "shahid", "shahrukh", "shahzad",
    "shoaib", "sohail", "suleman", "syed", "tahir", "talha", "tariq", "tayyab", "umair", "uzair", "waleed",
    "waqas", "waseem", "yasir", "zain", "zeeshan", "zubair", "abdul", "abdur", "abuzar", "adil", "afaq",
    "ameer", "amir", "asim", "aslam", "ayaz", "azhar", "babar", "basit", "faiz", "hafeez", "haider", "hammad",
    "ayesha", "aisha", "amina", "amna", "anosh", "arooj", "ayza", "fatima", "hina", "iqra", "javeria",
    "kashaf", "khadija", "khizra", "kinza", "laiba", "maha", "maham", "mahwish", "maria", "mariam", "maryam",
    "mehreen", "mehwish", "nadiya", "nadia", "nimra", "noor", "rabia", "rida", "rimsha", "ruba", "saba",
    "sadia", "sana", "sania", "sara", "sarah", "saumana", "sehresh", "shanza", "sidra", "sumaira", "tuba",
    "urooj", "yasmeen", "zainab", "zara", "zoya", "rayan", "mian", "rana", "malik", "ch", "chaudhry", "sheikh"
}

MONTH_PATTERN = r'(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)'


def clean_ocr_text(text: str) -> str:
    """Normalize OCR noise while preserving line structure for structured CV parsing."""
    if not text:
        return ""

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Collapse spaced-out single-letter uppercase words like "J U N I O R   A R C H I T E C T"
    def collapse_spaced_caps(line: str) -> str:
        # Match sequences of 4+ single capital letters separated by single spaces
        return re.sub(
            r'\b(?:[A-Z]\s){3,}[A-Z]\b',
            lambda m: m.group(0).replace(" ", ""),
            line
        )

    cleaned_lines = []
    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        # Normalize odd OCR bullet characters
        line = re.sub(r'^[\u2022\u2023\u25E6\u2043\u2219\u25AA\u25AB\u25CF\u25CB\u25BA\u27A2\u2713\u2714\uf0b7·▪►➢]+', '• ', line)
        # Collapse spaced-out single-letter uppercase headers/titles
        line = collapse_spaced_caps(line)
        # Fix common OCR email spacing like "user @ gmail . com"
        line = re.sub(r'([a-zA-Z0-9_.+-]+)\s*@\s*([a-zA-Z0-9-]+)\s*[.,]\s*(com|net|org|edu|pk|uk|io|co|gov)\b', r'\1@\2.\3', line, flags=re.I)
        # Collapse excessive spaces inside a line
        line = re.sub(r'[ \t]{2,}', '  ', line)
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def _run_windows_ocr_on_image_paths(image_paths: List[str]) -> Dict[str, str]:
    """
    Use Windows built-in WinRT OcrEngine (zero extra dependencies on Windows local runs).
    Returns mapping of {image_path: extracted_text}. Silently returns {} on non-Windows or error.
    """
    if os.name != "nt" or not image_paths:
        return {}

    ps_script = r"""
param([string]$ListFile)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await-Op($WinRtTask, $ResultType) {
    $netTask = $asTaskGeneric.MakeGenericMethod($ResultType).Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) {
    Write-Output "{}"
    exit 0
}

$paths = Get-Content -Path $ListFile -Encoding UTF8
$results = @{}
foreach ($p in $paths) {
    if (-not $p -or -not (Test-Path $p)) { continue }
    try {
        $file = Await-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($p)) ([Windows.Storage.StorageFile])
        $stream = Await-Op ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
        $decoder = Await-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Await-Op ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $ocrResult = Await-Op ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        $lines = @()
        foreach ($line in $ocrResult.Lines) {
            $lines += $line.Text
        }
        $results[$p] = ($lines -join "`n")
        $stream.Dispose()
    } catch {
        $results[$p] = ""
    }
}
$results | ConvertTo-Json -Depth 3 -Compress
"""
    list_file = None
    ps_file = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as lf:
            for p in image_paths:
                lf.write(os.path.abspath(p) + "\n")
            list_file = lf.name

        with tempfile.NamedTemporaryFile(mode="w", suffix=".ps1", delete=False, encoding="utf-8") as pf:
            pf.write(ps_script)
            ps_file = pf.name

        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_file, "-ListFile", list_file],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300
        )
        if proc.returncode == 0 and proc.stdout.strip():
            import json
            return json.loads(proc.stdout.strip())
    except Exception as e:
        print(f"Local Windows OCR fallback warning: {e}")
    finally:
        for f in (list_file, ps_file):
            if f and os.path.exists(f):
                try:
                    os.remove(f)
                except OSError:
                    pass
    return {}


def extract_pdf_pages_and_links(file_path: str) -> Tuple[List[str], Dict[str, str]]:
    """
    Extract text per page from a PDF, including OCR fallback for image-only / scanned pages
    and embedded images when running locally on Windows.
    """
    found_links = {"linkedin": "", "github": "", "portfolio": ""}
    page_texts: List[str] = []
    ocr_needed_pages: List[Tuple[int, str]] = []
    temp_dir = None

    try:
        with fitz.open(file_path) as doc:
            for idx, page in enumerate(doc):
                text = (page.get_text("text") or "").strip()
                # Extract embedded PDF links
                for link in page.get_links():
                    uri = link.get("uri", "")
                    if not uri:
                        continue
                    uri_lower = uri.lower()
                    if "linkedin.com/in/" in uri_lower and not found_links["linkedin"]:
                        found_links["linkedin"] = uri
                    elif "github.com/" in uri_lower and not found_links["github"]:
                        found_links["github"] = uri
                    elif ("http://" in uri_lower or "https://" in uri_lower) and not found_links["portfolio"]:
                        if not any(x in uri_lower for x in ["linkedin", "github", "google", "w3.org", "adobe"]):
                            found_links["portfolio"] = uri

                page_texts.append(text)

                # If page has little/no text and has images, render page for OCR (when available locally)
                images = page.get_images(full=True)
                if len(text) < 80 and len(images) > 0 and os.name == "nt" and not os.getenv("VERCEL"):
                    if temp_dir is None:
                        temp_dir = tempfile.mkdtemp(prefix="cv_pdf_ocr_")
                    img_path = os.path.join(temp_dir, f"page_{idx:04d}.png")
                    pix = page.get_pixmap(dpi=200)
                    pix.save(img_path)
                    ocr_needed_pages.append((idx, img_path))

        if ocr_needed_pages:
            ocr_map = _run_windows_ocr_on_image_paths([p for _, p in ocr_needed_pages])
            for idx, img_path in ocr_needed_pages:
                ocr_txt = ocr_map.get(os.path.abspath(img_path), "").strip()
                if ocr_txt:
                    if page_texts[idx]:
                        page_texts[idx] = page_texts[idx] + "\n" + ocr_txt
                    else:
                        page_texts[idx] = ocr_txt
    except Exception as e:
        print(f"PDF extraction warning for {file_path}: {e}")
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            page_texts = [f.read()]
    finally:
        if temp_dir and os.path.exists(temp_dir):
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)

    return page_texts, found_links


def extract_raw_text_and_links(file_path: str):
    """Extract raw text and any embedded hyperlinks (from PDF, DOCX, TXT, or Image files)."""
    ext = os.path.splitext(file_path)[1].lower()
    found_links = {"linkedin": "", "github": "", "portfolio": ""}

    if ext == ".pdf":
        pages, found_links = extract_pdf_pages_and_links(file_path)
        raw_text = "\n\n".join([p for p in pages if p.strip()])

    elif ext in IMAGE_EXTENSIONS:
        raw_text = ""
        if os.name == "nt" and not os.getenv("VERCEL"):
            ocr_map = _run_windows_ocr_on_image_paths([file_path])
            raw_text = ocr_map.get(os.path.abspath(file_path), "")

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
            raw_text = "\n".join(full_text)
        except Exception:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                raw_text = f.read()
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            raw_text = f.read()

    return raw_text, found_links


def _is_valid_name_words(words: List[str]) -> bool:
    """Validate that a list of tokens looks like a real person's name (not a header, school, skill, or OCR garbage)."""
    if not (2 <= len(words) <= 4):
        return False
    # Reject if first word is a single letter (e.g. "I Architure Student")
    if len(words[0]) < 2:
        return False
    # Reject if more than one single-letter token or any token has non-alpha
    if sum(1 for w in words if len(w) == 1) > 1:
        return False
    if any(not w.isalpha() for w in words):
        return False
    # Reject if any word is a disallowed non-name keyword
    if any(w.lower() in TITLE_DISALLOWED_WORDS for w in words):
        return False
    # Reject short garbage like "Cont T" or "Ab Cd"
    if sum(len(w) for w in words) < 6:
        return False
    # At least one word should have >= 3 letters
    if max(len(w) for w in words) < 3:
        return False
    return True


def _strip_honorifics(words: List[str]) -> List[str]:
    while words and words[0].lower().rstrip('.') in HONORIFIC_PREFIXES:
        words = words[1:]
    return words


def _name_from_email(email: Optional[str]) -> Optional[str]:
    """Derive a clean candidate name from an email username when OCR missed the header name."""
    if not email or "@" not in email:
        return None
    local = email.split("@")[0].lower()
    # Strip trailing/embedded digits and common non-name tags
    local_clean = re.sub(r'\b(ar|engr|arch|architect|official|design|work|info|cv|hr|pk|dev|eng|civil)\b', ' ', re.sub(r'[._\-]+', ' ', local))
    local_clean = re.sub(r'\d+', ' ', local_clean)
    local_clean = re.sub(r'\s+', ' ', local_clean).strip()

    # Case 1: Already separated into 2-3 words (e.g. "saumana.junaid", "maqsood66ahmed")
    parts = [p for p in local_clean.split() if len(p) >= 2 and p.isalpha() and p not in TITLE_DISALLOWED_WORDS]
    if 2 <= len(parts) <= 3:
        return " ".join(p.capitalize() for p in parts)

    # Case 2: Concatenated known first name + surname (e.g. "ayzafarooq", "hassankhalil", "farhanrajpoot", "syedfakhar")
    if len(parts) == 1 and len(parts[0]) >= 6:
        token = parts[0]
        # Strip leading/trailing role prefixes stuck to name
        for prefix in ("architect", "engr", "arch", "mian", "syed", "rana", "malik"):
            if token.startswith(prefix) and len(token) - len(prefix) >= 4:
                if prefix in ("mian", "syed", "rana", "malik"):
                    return f"{prefix.capitalize()} {token[len(prefix):].capitalize()}"
                token = token[len(prefix):]
                break
        for fname in sorted(COMMON_PAK_FIRST_NAMES, key=len, reverse=True):
            if token.startswith(fname) and len(token) - len(fname) >= 3:
                rest = token[len(fname):]
                if rest.isalpha() and rest not in TITLE_DISALLOWED_WORDS:
                    return f"{fname.capitalize()} {rest.capitalize()}"
        # Single clean known first name (e.g. "yasmeen")
        if token in COMMON_PAK_FIRST_NAMES:
            return token.capitalize()

    return None


def extract_candidate_name(text: str, filename: str = "") -> str:
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    email = extract_email(text)
    email_local = email.split("@")[0].lower() if email and "@" in email else ""

    # 1. Explicit "Name: <Candidate Name>" anywhere in top 25 lines
    top_block = "\n".join(lines[:25])
    name_match = re.search(r'(?i)(?:full\s+name|candidate\s+name|name)\s*[:\-]\s*([A-Za-z][A-Za-z.\s]{2,40})', top_block)
    if name_match:
        cand = re.sub(r'\s+', ' ', name_match.group(1)).strip(' .:-')
        words = _strip_honorifics([w.strip('.') for w in cand.split() if w.strip('.')])
        if _is_valid_name_words(words):
            return " ".join([w.capitalize() if len(w) > 1 else w.upper() for w in words])

    # 2. Collect candidate name hypotheses from top 18 lines and score them
    candidates: List[Tuple[int, str]] = []

    for idx, line in enumerate(lines[:18]):
        low = line.lower().strip(' :|-•')
        if not low or len(line) > 70:
            continue
        if "@" in line or "http" in low or len(re.findall(r'\d', line)) >= 2:
            continue
        if low in ["curriculum vitae", "resume", "cv", "profile", "executive summary", "contact", "summary"]:
            continue

        # Handle "Name, Job Title" or "Name | Job Title" on the same line
        segments = [line]
        if any(sep in line for sep in [",", "|", "—", " - "]):
            first_seg = re.split(r'[,|—]|\s-\s', line)[0].strip()
            if first_seg and first_seg != line:
                segments.insert(0, first_seg)

        for seg in segments:
            # Separate stuck honorifics like "MR.ABDULLAH" -> "MR ABDULLAH"
            seg_norm = re.sub(r'(?i)\b(mr|ms|mrs|dr|engr|ar)\.\s*', r'\1 ', seg)
            cleaned = re.sub(r'[^a-zA-Z\s]', ' ', seg_norm)
            cleaned = re.sub(r'\s+', ' ', cleaned).strip()
            words = _strip_honorifics([w for w in cleaned.split() if w])

            if _is_valid_name_words(words):
                # Require title-case or ALL-CAPS words (not lowercase prose)
                if not all(w[0].isupper() for w in words):
                    continue
                score = 50 - idx * 2
                # Huge boost if ALL CAPS header or matches email username or known first name
                if all(w.isupper() for w in words):
                    score += 15
                if words[0].lower() in COMMON_PAK_FIRST_NAMES:
                    score += 25
                if email_local and any(len(w) >= 4 and w.lower() in email_local for w in words):
                    score += 35
                # Slight boost if next line looks like a job title or contact info
                if idx + 1 < len(lines):
                    nxt = lines[idx + 1].lower()
                    if any(k in nxt for k in ["architect", "engineer", "designer", "draftsman", "supervisor", "manager", "developer", "teacher", "educator", "@", "+92", "03"]):
                        score += 15
                formatted = " ".join([w.capitalize() if len(w) > 1 else w.upper() for w in words])
                candidates.append((score, formatted))
                break

        # 2b. Check stacked 2-line ALL-CAPS / Title-Case names (e.g. "FARHAN" on line i, "ARSHAD" on line i+1)
        if idx + 1 < min(12, len(lines)):
            w1 = re.sub(r'[^a-zA-Z]', '', line)
            w2 = re.sub(r'[^a-zA-Z]', '', lines[idx + 1])
            if (
                len(line.split()) == 1 and len(lines[idx + 1].split()) == 1
                and len(w1) >= 3 and len(w2) >= 3
                and (w1.isupper() or w1.istitle()) and (w2.isupper() or w2.istitle())
                and _is_valid_name_words([w1, w2])
            ):
                score = 55 - idx * 2
                if w1.isupper() and w2.isupper():
                    score += 15
                if w1.lower() in COMMON_PAK_FIRST_NAMES:
                    score += 25
                if email_local and (w1.lower() in email_local or w2.lower() in email_local):
                    score += 35
                candidates.append((score, f"{w1.capitalize()} {w2.capitalize()}"))

        # 2c. Single-word ALL-CAPS / prefixed name directly above a job title (e.g. "SHAHRUKH\nArchitect", "MR.ABDULLAH\nChemical Engineer")
        if idx < 6 and idx + 1 < len(lines):
            seg_norm = re.sub(r'(?i)\b(mr|ms|mrs|dr|engr|ar)\.\s*', '', line)
            single = re.sub(r'[^a-zA-Z]', '', seg_norm)
            nxt = lines[idx + 1].lower()
            if (
                len(seg_norm.split()) == 1 and len(single) >= 4
                and single.isupper() and single.lower() not in TITLE_DISALLOWED_WORDS
                and any(k in nxt for k in ["architect", "engineer", "designer", "draftsman", "supervisor", "manager", "developer", "teacher", "educator", "archi/"])
            ):
                score = 60 - idx * 2
                if single.lower() in COMMON_PAK_FIRST_NAMES:
                    score += 20
                if email_local and single.lower() in email_local:
                    score += 30
                candidates.append((score, single.capitalize()))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        best_score, best_name = candidates[0]

        # If an email is present, verify whether best_name matches the email username.
        # If it does NOT match the email and we can cleanly extract a name from the email,
        # prefer the email-derived name (unless best_name is a very strong verified person name).
        if email_local:
            name_tokens = [w.lower() for w in best_name.split() if len(w) >= 3]
            matches_email = any(
                (t in email_local) or (len(t) >= 4 and t[:4] in email_local)
                for t in name_tokens
            )
            if not matches_email:
                email_name = _name_from_email(email)
                if email_name:
                    return email_name

        return best_name

    # 3. Fallback: Derive clean name from candidate's email address
    email_name = _name_from_email(email)
    if email_name:
        return email_name

    # 4. Fallback: Parse from filename ONLY if filename looks like a person's name (not Scanned_2026...)
    if filename:
        base = os.path.splitext(os.path.basename(filename))[0]
        if not re.match(r'(?i)^(scanned|scan|img|image|photo|doc|document|cv|resume|page|whatsapp)[_\-\s\d]*', base):
            base = re.sub(r'[\(\[\{].*?[\)\]\}]', '', base)
            base_clean = re.sub(r'[_ -]+', ' ', base)
            base_words = [
                w.capitalize() for w in base_clean.split()
                if w.lower() not in TITLE_DISALLOWED_WORDS and w.isalpha() and len(w) > 1
            ]
            if 2 <= len(base_words) <= 4:
                return " ".join(base_words)
            elif len(base_words) > 4:
                return " ".join(base_words[:2])

    return "Candidate Name Not Detected"


def extract_email(text: str) -> Optional[str]:
    # Normalize minor OCR glitches in emails before matching
    normalized = re.sub(r'([a-zA-Z0-9_.+-]+)\s*@\s*([a-zA-Z0-9-]+)\s*[.,]\s*([a-zA-Z]{2,6})', r'\1@\2.\3', text)
    match = re.search(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}(?:\.[a-zA-Z]{2,})?', normalized)
    if match:
        email = match.group(0).strip().rstrip('.,;:')
        # Fix common OCR typos in gmail domains (gmait, gtnail, grnall, grnait, gmajj, .cotn, .cont)
        email = re.sub(r'@(?:gma[ij1lt]{1,3}|gtnail|grna[il1t]{1,2}|gnail|wnail)\.(?:com|cotn|cont|con)$', '@gmail.com', email, flags=re.I)
        return email.lower()
    return None


def extract_phone(text: str) -> Optional[str]:
    # First prioritize explicit Pakistani / International / formatted phone numbers
    explicit_patterns = [
        r'(?:\+92|0092)[\s.-]*3\d{2}[\s.-]*\d{7}\b',
        r'\b03\d{2}[\s.-]*\d{7}\b',
        r'\+\d{1,3}[\s.-]?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,5}\b',
        r'(?:phone|mobile|cell|whatsapp|tel|contact)\s*[:\-/]?\s*(\+?\d[\d\s().\-]{8,18}\d)'
    ]
    for pat in explicit_patterns:
        m = re.search(pat, text, re.I)
        if m:
            raw = m.group(1) if m.lastindex else m.group(0)
            digits = re.sub(r'\D', '', raw)
            if 10 <= len(digits) <= 15:
                return re.sub(r'\s+', ' ', raw).strip()

    # General fallback phone pattern
    phone_regex = r'(?:\+?\d{1,4}[-.\s]?)?(?:\(?\d{2,5}\)?[-.\s]?)?\d{3,4}[-.\s]?\d{3,5}'
    matches = re.findall(phone_regex, text)
    for m in matches:
        digits = re.sub(r'\D', '', m)
        if 10 <= len(digits) <= 15:
            # Avoid matching year ranges like 2019-2021 or CNIC (13 digits with 5-7-1 dashes)
            if re.match(r'^\d{5}-\d{7}-\d$', m.strip()):
                continue
            if re.search(r'\b(?:19|20)\d\d\s*[-–]\s*(?:19|20)\d\d\b', m):
                continue
            if digits.startswith(("19", "20")) and len(digits) == 8:
                continue
            return re.sub(r'\s+', ' ', m).strip()
    return None


def extract_location(text: str) -> str:
    # 1. Explicit Location / Address line
    loc_prefix_match = re.search(r'(?i)(?:location|address|residence|based\s+in)\s*[:\-]\s*([^\n]{3,65})', text)
    if loc_prefix_match:
        loc = loc_prefix_match.group(1).strip(' |•-:,')
        # Cut off if another field starts on the same line
        loc = re.split(r'\s{2,}|\||@', loc)[0].strip(' ,.-')
        if len(loc) >= 3 and not any(kw in loc.lower() for kw in ["university", "school", "college", "experience"]):
            return loc

    # 2. Match recognized locations in top 30 lines first (most likely candidate's own location)
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    for line in lines[:30]:
        for loc in RECOGNIZED_LOCATIONS:
            pattern = r'\b' + re.escape(loc) + r'\b'
            if re.search(pattern, line, re.I):
                # Split pipe-separated header lines like "+92 305... | email@gmail.com | Sahiwal, Pakistan"
                segments = re.split(r'[|•]', line)
                for seg in segments:
                    clean_seg = seg.strip(' -:,')
                    if re.search(pattern, clean_seg, re.I) and len(clean_seg) <= 55:
                        if "@" not in clean_seg and not any(kw in clean_seg.lower() for kw in ["university", "college", "school", "worked", "managed", "high school"]):
                            return clean_seg
                return loc

    # 3. Fallback anywhere in text
    for loc in RECOGNIZED_LOCATIONS:
        if re.search(r'\b' + re.escape(loc) + r'\b', text, re.I):
            return loc

    return ""


def extract_links(text: str, pre_found: Dict[str, str] = None) -> Dict[str, str]:
    links = {
        "linkedin": pre_found.get("linkedin", "") if pre_found else "",
        "github": pre_found.get("github", "") if pre_found else "",
        "portfolio": pre_found.get("portfolio", "") if pre_found else ""
    }

    if not links["linkedin"]:
        li = re.search(r'((?:https?://)?(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_\-%]+)', text, re.I)
        if li:
            url = li.group(1)
            links["linkedin"] = url if url.startswith("http") else "https://" + url

    if not links["github"]:
        gh = re.search(r'((?:https?://)?(?:www\.)?github\.com/[a-zA-Z0-9_\-]+)', text, re.I)
        if gh:
            url = gh.group(1)
            links["github"] = url if url.startswith("http") else "https://" + url

    if not links["portfolio"]:
        web = re.search(r'(https?://(?:www\.)?[a-zA-Z0-9_\-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?)', text)
        if web:
            url = web.group(1)
            if not any(x in url.lower() for x in ["linkedin", "github", "google", "w3.org", "adobe"]):
                links["portfolio"] = url

    return links


def extract_current_title(text: str) -> str:
    lines = [line.strip() for line in text.split("\n") if line.strip()]

    # Sort titles longest-first so "Architecture Draftsman" matches before "Architect"
    sorted_titles = sorted(COMMON_JOB_TITLES, key=len, reverse=True)

    # 1. Check top 8 lines directly under candidate name
    for line in lines[:8]:
        clean_line = line.strip(' |•-:,')
        for title in sorted_titles:
            if title.lower() == clean_line.lower():
                return title
            if re.search(r'\b' + re.escape(title.lower()) + r'\b', clean_line.lower()) and len(clean_line) < 65:
                return title

    # 2. General search in top 20 lines
    top_text = "\n".join(lines[:20]).lower()
    for title in sorted_titles:
        pattern = r'\b' + re.escape(title.lower()) + r'\b'
        if re.search(pattern, top_text):
            return title

    # 3. Search full text for any known job title
    full_lower = text.lower()
    for title in sorted_titles:
        if re.search(r'\b' + re.escape(title.lower()) + r'\b', full_lower):
            return title

    return "Professional"


def extract_skills(text: str) -> List[str]:
    detected = set()
    text_lower = text.lower()

    # 1. Match from standard skills dictionary
    for skill in CORE_SKILLS_DB:
        pattern = r'(?<!\w)' + re.escape(skill.lower()) + r'(?!\w)'
        if re.search(pattern, text_lower):
            detected.add(skill)

    # 2. Dynamically capture skills listed under Skills / Core Competencies section
    lines = text.split("\n")
    in_skills_section = False
    for line in lines:
        clean_l = line.strip()
        if re.match(r'(?i)^(technical\s+|key\s+|core\s+)?(skills|competencies|tools\s*&\s*technologies|software\s+skills)(\s*&\s*[a-z\s]+)?:?$', clean_l):
            in_skills_section = True
            continue
        elif in_skills_section:
            if re.match(r'(?i)^(experience|work\s+history|work\s+experience|education|projects|certifications|awards|languages|services|references|hobbies|interests)\b', clean_l):
                in_skills_section = False
                break
            # Remove percentage / rating artifacts like "90%" or "9/10"
            clean_l = re.sub(r'\b\d{1,3}\s*%', '', clean_l)
            clean_l = re.sub(r'\b\d{1,2}\s*/\s*10\b', '', clean_l)
            tokens = re.split(r'[,•|;*·▪►]', clean_l)
            for t in tokens:
                item = t.strip(' .-–—:')
                if 2 <= len(item) <= 32 and not any(char in item for char in ["http", "@", "03", "+92"]):
                    # Skip purely numeric or handwritten noise
                    if re.search(r'\d{3,}', item):
                        continue
                    if not any(item.lower().startswith(p) for p in ["experienced", "proficient", "wants to", "last salary", "expected", "sibling", "father"]):
                        detected.add(item)

    # Deduplicate case-insensitively while preserving nice casing
    dedup: Dict[str, str] = {}
    for s in sorted(detected):
        key = s.lower()
        if key not in dedup:
            dedup[key] = s
    return sorted(dedup.values())


def extract_experience_years(text: str) -> float:
    explicit_patterns = [
        r'(?:estimated\s+experience|experience|exp)\s*[:(\-]\s*(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)',
        r'(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:practical\s+|professional\s+|relevant\s+|total\s+)?(?:experience|expertise|excellence|demonstrated)',
        r'(?:with|over|around|have)\s+(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\b'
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

    # Date range calculation — exclude Education section so matric/degree years aren't counted as work experience!
    exp_text = text
    edu_split = re.split(r'(?im)^\s*(?:education|academic\s+qualification|qualifications)\s*:?\s*$', text)
    if len(edu_split) > 1:
        exp_text = edu_split[0]

    year_range_pattern = r'\b(20[0-2]\d|199\d)\s*(?:-|–|—|to)\s*(20[0-2]\d|present|current|ongoing|till\s+date|now)\b'
    matches = re.findall(year_range_pattern, exp_text, re.I)
    if matches:
        current_year = 2026
        intervals = []
        for start, end in matches:
            s_year = int(start)
            e_year = current_year if re.match(r'(?i)present|current|ongoing|till|now', end) else int(end)
            if 0 <= (e_year - s_year) <= 30:
                intervals.append((s_year, max(e_year, s_year + 0.5)))

        if intervals:
            # Merge overlapping intervals so concurrent jobs aren't double-counted
            intervals.sort()
            merged = [intervals[0]]
            for s, e in intervals[1:]:
                prev_s, prev_e = merged[-1]
                if s <= prev_e:
                    merged[-1] = (prev_s, max(prev_e, e))
                else:
                    merged.append((s, e))
            total = sum(e - s for s, e in merged)
            return float(min(round(total, 1), 35.0))

    return 0.0


def extract_experience_history(text: str) -> List[Dict[str, str]]:
    """Extract detailed work history items: Company, Role, Period, Responsibilities."""
    history = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    in_exp = False
    current_entry = None
    prev_line = ""

    date_regex = re.compile(
        rf'(?:{MONTH_PATTERN}\s+)?(20\d\d|19\d\d)\s*(?:-|–|—|to)\s*(?:(?:{MONTH_PATTERN}\s+)?(?:20\d\d|19\d\d)|present|current|ongoing|till\s+date|now)\b',
        re.I
    )

    for i, line in enumerate(lines):
        if re.match(r'(?i)^(work\s+experience|experience|employment\s+history|professional\s+experience|career\s+history)\s*:?$', line):
            in_exp = True
            prev_line = ""
            continue
        elif in_exp:
            if re.match(r'(?i)^(education|academic|skills|core\s+competencies|certifications|projects|languages|awards|publications|services|references)\s*:?$', line):
                if current_entry:
                    history.append(current_entry)
                    current_entry = None
                break

            date_match = date_regex.search(line)
            if date_match:
                if current_entry:
                    history.append(current_entry)
                period = date_match.group(0).strip()
                role_company = re.sub(re.escape(period), '', line).strip(' |-–—:,•')
                # If date is on its own line, grab the preceding line as role/company
                if not role_company and prev_line and len(prev_line) < 90:
                    role_company = prev_line.strip(' |-–—:,•')
                current_entry = {
                    "role_company": role_company or "Work Experience",
                    "period": period,
                    "description": ""
                }
            elif current_entry:
                desc_line = line.strip(' •-–—*')
                if desc_line and len(current_entry["description"]) < 500:
                    if current_entry["description"]:
                        current_entry["description"] += "; " + desc_line
                    else:
                        current_entry["description"] = desc_line
            else:
                # Handle undated work experience entries (e.g. "Architecture Draftsman" followed by bullets)
                if not line.startswith("•") and len(line) < 75 and i + 1 < len(lines) and (lines[i + 1].startswith("•") or "experience" in lines[i + 1].lower()):
                    current_entry = {
                        "role_company": line.strip(' |-–—:,•'),
                        "period": "",
                        "description": ""
                    }
            prev_line = line

    if current_entry and current_entry not in history:
        history.append(current_entry)

    return history[:6]


def extract_education(text: str) -> List[Dict[str, str]]:
    """Extract all educational degrees, universities/colleges, and graduation years."""
    education_entries = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    for i, line in enumerate(lines):
        # Avoid matching non-education lines that mention "master" or "associate" in work/profile prose
        if len(line) > 150:
            continue
        for pattern in DEGREE_PATTERNS:
            match = re.search(pattern, line)
            if match:
                clean_line = line.strip(' •-–—*')
                # Split by pipe or spaced dash
                parts = [p.strip() for p in re.split(r'\s*[|]\s*|\s+[\u2014\u2013—\-]\s+', clean_line) if p.strip()]
                year_m = re.search(r'\b((?:19|20)\d\d(?:\s*[-–—]\s*(?:(?:19|20)\d\d|present))?)\b', clean_line, re.I)
                year = year_m.group(1) if year_m else ""

                if len(parts) >= 2:
                    if len(parts) >= 3 and len(parts[1]) < 35 and not any(kw in parts[1].lower() for kw in ["university", "college", "school", "institute", "board"]):
                        degree = f"{parts[0]} - {parts[1]}"
                        institution_part = parts[2]
                    else:
                        degree = parts[0]
                        institution_part = parts[1]
                    institution = re.sub(r'[\(\[\{]?\b(?:19|20)\d\d(?:\s*[-–—]\s*(?:(?:19|20)\d\d|present))?\b[\)\]\}]?', '', institution_part, flags=re.I).strip(' ,|-')
                else:
                    degree = re.sub(r'\b(?:19|20)\d\d(?:\s*[-–—]\s*(?:(?:19|20)\d\d|present))?\b', '', clean_line, flags=re.I).strip(' ,|-')
                    institution = ""
                    for j in range(1, 3):
                        if i + j < len(lines):
                            cand = lines[i + j].strip()
                            if any(kw in cand.lower() for kw in ["university", "college", "institute", "school", "academy", "board", "bise"]):
                                institution = cand
                                if not year:
                                    ym2 = re.search(r'\b(19\d\d|20\d\d)\b', cand)
                                    if ym2:
                                        year = ym2.group(1)
                                break

                education_entries.append({
                    "degree": degree[:120],
                    "institution": institution[:120] if institution else "University / Institute",
                    "year": year[:20]
                })
                break

    seen = set()
    unique = []
    for e in education_entries:
        key = e["degree"].lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(e)
    return unique[:5]


def extract_certifications(text: str) -> List[str]:
    certs = []
    for kw in CERTIFICATION_KEYWORDS:
        if re.search(r'\b' + re.escape(kw) + r'\b', text, re.I):
            certs.append(kw)
    return sorted(list(set(certs)))


def extract_languages(text: str) -> List[str]:
    langs = []
    for lang in WORLD_LANGUAGES:
        if re.search(r'\b' + re.escape(lang) + r'\b', text, re.I):
            langs.append(lang)
    return sorted(list(set(langs)))


def extract_projects(text: str) -> List[Dict[str, str]]:
    projects = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    in_proj = False
    for i, line in enumerate(lines):
        if re.match(r'(?i)^(key\s+)?projects|portfolio\s+projects|selected\s+works', line):
            in_proj = True
            continue
        elif in_proj:
            if re.match(r'(?i)^(education|skills|certifications|experience|languages|interests):?', line):
                break
            if line.startswith("•") or line.startswith("-") or ":" in line:
                projects.append({
                    "title": line.strip(' •-*')[:100],
                    "details": lines[i + 1].strip()[:200] if i + 1 < len(lines) else ""
                })
    return projects[:5]


def extract_summary(text: str) -> str:
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    headers = ["summary", "professional summary", "executive summary", "profile", "about me", "career objective", "objective"]
    stops = ["experience", "work experience", "education", "skills", "competencies", "core competencies", "projects", "certifications", "overview", "services"]

    for i, line in enumerate(lines[:40]):
        clean_header = line.lower().strip(': ')
        if any(clean_header == h or clean_header.startswith(h + ":") for h in headers):
            captured = []
            for j in range(1, 7):
                if i + j < len(lines):
                    next_l = lines[i + j]
                    if any(next_l.lower().strip(': ').startswith(kw) for kw in stops):
                        break
                    # Skip short stray handwritten notes
                    if len(next_l.split()) <= 2 and re.search(r'\d|/', next_l):
                        continue
                    captured.append(next_l)
            if captured:
                return " ".join(captured)[:600]

    # Fallback to descriptive lines in top section
    fallback = []
    for line in lines[2:10]:
        if len(line.split()) > 6 and not any(kw in line.lower() for kw in ["email", "phone", "http", "@", "skills", "education", "competencies", "match score"]):
            fallback.append(line)
            if len(fallback) >= 2:
                break
    return " ".join(fallback)[:600] if fallback else "Demonstrated domain experience with proven track record in driving business results and cross-functional team success."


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
    """Intelligently classify candidate into a core profession category."""
    combined = (title + " " + " ".join(skills) + " " + text[:3000]).lower()

    # 1. Site Supervisor / Construction Supervision / Civil
    if any(k in combined for k in ["site supervisor", "site supervision", "construction supervisor", "civil supervisor", "site engineer", "site in-charge", "site execution", "site management", "finishing supervisor", "quantity surveyor"]):
        return "Site Supervisor"

    # 2. Interior Designer
    if any(k in combined for k in ["interior designer", "interior design", "interior decorator", "interior styling", "space planning", "ff&e", "fit-out", "furniture design"]):
        return "Interior Designer"

    # 3. Architect / Architectural Designer / Draftsman
    if any(k in combined for k in ["architect", "architecture", "b.arch", "m.arch", "architectural designer", "architectural design", "architecture draftsman", "architectural draftsman", "cad draftsman", "autocad draftsman", "draftsman", "project architect", "architectural drawings", "revit", "bim modeler", "lumion", "sketchup", "enscape"]):
        if not any(k in combined for k in ["cloud architect", "aws certified", "solutions architect", "software architect"]):
            return "Architect"
        else:
            return "Solutions Architect"

    # 4. SEO & Search Engine Optimization
    if any(k in combined for k in ["seo specialist", "search engine optimization", "on-page seo", "off-page seo", "google search console", "semrush", "ahrefs", "backlinks", "keyword research"]):
        return "SEO Specialist"

    # 5. Graphic Design & Creative Arts
    if any(k in combined for k in ["graphic designer", "graphic design", "graphic designing", "coreldraw", "corel draw", "illustrator", "photoshop", "banner design", "logo design", "video editor", "premiere pro", "canva", "brand identity design"]):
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
    if any(k in combined for k in ["hr manager", "hr executive", "human resources", "talent acquisition", "technical recruiter", "recruiting specialist", "hr generalist", "hris", "payroll"]):
        return "HR Specialist"

    # 14. Digital Marketing
    if any(k in combined for k in ["digital marketing", "social media manager", "performance marketer", "meta ads", "google ads", "email marketing", "hubspot", "brand ambassador"]):
        return "Digital Marketing"

    # 15. Project / Product Manager
    if any(k in combined for k in ["product manager", "project manager", "project coordinator", "scrum master", "agile coach", "pmp"]):
        return "Project / Product Manager"

    # 16. Content Writer
    if any(k in combined for k in ["content writer", "copywriter", "technical writer", "seo writer", "content strategist", "script writing"]):
        return "Content Writer"

    # 17. Finance & Accounting
    if any(k in combined for k in ["accountant", "financial analyst", "bookkeeper", "cpa", "acca", "auditor", "accounts executive", "accounts officer"]):
        return "Accountant / Finance"

    if title and title != "Professional":
        return title

    return "General / Specialist"


def split_multi_cv_pages(pages: List[str], base_filename: str, split_mode: str = "auto", page_offset: int = 0) -> List[Dict[str, str]]:
    """
    Group or split pages from a multi-page / multi-image PDF.
    - split_mode == 'single': combine all pages into 1 CV
    - split_mode == 'per_page': treat every non-empty page as a separate CV
    - split_mode == 'auto': smartly start a new CV when a page has a new candidate's
      email/phone/name header, and merge continuation pages (page 2 of same CV).
    """
    non_empty = [(idx + 1 + page_offset, clean_ocr_text(p)) for idx, p in enumerate(pages) if p and p.strip()]
    if not non_empty:
        return []

    if split_mode == "single" or (len(non_empty) == 1 and page_offset == 0 and len(pages) == 1):
        combined = "\n\n".join(txt for _, txt in non_empty)
        return [{"filename": base_filename, "text": combined}]

    if split_mode == "per_page":
        return [
            {"filename": f"{base_filename} [Page {pnum}]", "text": txt}
            for pnum, txt in non_empty
        ]

    # Smart AUTO mode
    groups: List[Dict[str, Any]] = []
    for pnum, txt in non_empty:
        p_email = extract_email(txt)
        p_phone = extract_phone(txt)
        p_name = extract_candidate_name(txt, "")
        has_new_header = bool(p_email or p_phone or (p_name != "Candidate Name Not Detected"))

        if not groups:
            groups.append({
                "pages": [pnum],
                "texts": [txt],
                "email": p_email,
                "phone": re.sub(r'\D', '', p_phone) if p_phone else "",
                "name": p_name
            })
            continue

        cur = groups[-1]
        cur_phone_digits = cur["phone"]
        p_phone_digits = re.sub(r'\D', '', p_phone) if p_phone else ""

        is_same_candidate = False
        is_new_candidate = False

        # Same email or same phone -> continuation of current candidate
        if p_email and cur["email"] and p_email == cur["email"]:
            is_same_candidate = True
        elif p_phone_digits and cur_phone_digits and p_phone_digits[-9:] == cur_phone_digits[-9:]:
            is_same_candidate = True
        # Different email or different phone -> definitely a new candidate
        elif (p_email and cur["email"] and p_email != cur["email"]) or (
            p_phone_digits and cur_phone_digits and p_phone_digits[-9:] != cur_phone_digits[-9:]
        ):
            is_new_candidate = True
        # Current candidate already has contact info and this page has a brand-new contact header or clear top name
        elif has_new_header and (cur["email"] or cur["phone"]):
            if p_email or p_phone:
                is_new_candidate = True
            elif p_name != "Candidate Name Not Detected" and p_name != cur["name"]:
                # Check if page starts with a CV header rather than continuation bullets
                top_lines = "\n".join(txt.split("\n")[:6]).lower()
                if any(k in top_lines for k in ["profile", "summary", "objective", "contact", "phone", "email", "experience"]):
                    is_new_candidate = True

        if is_new_candidate and not is_same_candidate:
            groups.append({
                "pages": [pnum],
                "texts": [txt],
                "email": p_email,
                "phone": p_phone_digits,
                "name": p_name
            })
        else:
            cur["pages"].append(pnum)
            cur["texts"].append(txt)
            if not cur["email"] and p_email:
                cur["email"] = p_email
            if not cur["phone"] and p_phone_digits:
                cur["phone"] = p_phone_digits
            if cur["name"] == "Candidate Name Not Detected" and p_name != "Candidate Name Not Detected":
                cur["name"] = p_name

    results = []
    for g in groups:
        p_list = g["pages"]
        label = f"Page {p_list[0]}" if len(p_list) == 1 else f"Pages {p_list[0]}-{p_list[-1]}"
        fname = base_filename if (len(groups) == 1 and page_offset == 0 and len(pages) == 1) else f"{base_filename} [{label}]"
        results.append({
            "filename": fname,
            "text": "\n\n".join(g["texts"])
        })
    return results


def parse_cv_text(raw_text: str, filename: str = "", embedded_links: Dict[str, str] = None) -> Dict[str, Any]:
    """Parse structured candidate profile from raw or OCR-extracted CV text."""
    cleaned_text = clean_ocr_text(raw_text)

    name = extract_candidate_name(cleaned_text, filename)
    title = extract_current_title(cleaned_text)
    email = extract_email(cleaned_text)
    phone = extract_phone(cleaned_text)
    location = extract_location(cleaned_text)
    links = extract_links(cleaned_text, embedded_links)
    skills = extract_skills(cleaned_text)
    profession = detect_profession(cleaned_text, title, skills)
    exp_years = extract_experience_years(cleaned_text)
    exp_history = extract_experience_history(cleaned_text)
    education = extract_education(cleaned_text)
    certifications = extract_certifications(cleaned_text)
    languages = extract_languages(cleaned_text)
    projects = extract_projects(cleaned_text)
    summary = extract_summary(cleaned_text)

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
        "raw_text": cleaned_text,
        "raw_text_preview": cleaned_text[:2000] if cleaned_text else "",
        "status": "New"
    }

    profile["match_score"] = calculate_match_score(profile)
    return profile


def parse_cv_file(file_path: str, split_mode: str = "auto") -> Dict[str, Any]:
    """Parse everything from a single CV file into a structured dictionary."""
    filename = os.path.basename(file_path)
    raw_text, embedded_links = extract_raw_text_and_links(file_path)
    return parse_cv_text(raw_text, filename=filename, embedded_links=embedded_links)


def parse_cv_file_multi(file_path: str, original_name: str = "", split_mode: str = "auto") -> List[Dict[str, Any]]:
    """
    Parse a CV file and return one or more candidate profiles.
    For multi-image / multi-page PDFs, respects split_mode ('auto', 'per_page', 'single').
    """
    filename = original_name or os.path.basename(file_path)
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        pages, embedded_links = extract_pdf_pages_and_links(file_path)
        grouped = split_multi_cv_pages(pages, filename, split_mode=split_mode)
        if not grouped:
            return []
        return [
            parse_cv_text(item["text"], filename=item["filename"], embedded_links=embedded_links if len(grouped) == 1 else None)
            for item in grouped
        ]

    raw_text, embedded_links = extract_raw_text_and_links(file_path)
    if not raw_text.strip():
        return []
    return [parse_cv_text(raw_text, filename=filename, embedded_links=embedded_links)]
