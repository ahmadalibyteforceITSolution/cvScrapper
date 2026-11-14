import os
from backend.exporter import export_single_candidate_docx, export_single_candidate_pdf

SAMPLE_PROFILES = [
    {
        "filename": "Sarah_Jenkins_Senior_Software_Engineer.pdf",
        "name": "Sarah Jenkins",
        "title": "Senior Software Engineer",
        "email": "sarah.jenkins.dev@example.com",
        "phone": "+1 (555) 234-5678",
        "experience_years": 6.5,
        "skills": ["Python", "FastAPI", "React", "TypeScript", "Docker", "AWS", "PostgreSQL", "Git", "CI/CD"],
        "education": [
            {"degree": "Bachelor of Science in Computer Science", "institution": "University of Washington", "year": "2019"},
            {"degree": "AWS Certified Solutions Architect", "institution": "Amazon Web Services", "year": "2022"}
        ],
        "summary": "Full Stack Senior Engineer with 6+ years of expertise in architecting resilient microservices, high-throughput REST APIs with Python/FastAPI, and reactive frontend experiences in React and TypeScript.",
        "linkedin": "https://linkedin.com/in/sarahjenkins-dev",
        "github": "https://github.com/sarahj-cloud",
        "portfolio": "https://sarahjenkins.io",
        "status": "Shortlisted",
        "match_score": 95
    },
    {
        "filename": "Marcus_A_Vance_HR_Talent_Manager.docx",
        "name": "Marcus A. Vance",
        "title": "HR Manager",
        "email": "marcus.vance.hr@example.com",
        "phone": "+1 (555) 876-5432",
        "experience_years": 8.0,
        "skills": ["Talent Acquisition", "Technical Recruiting", "HRIS", "Workday", "Onboarding", "Employee Relations", "Performance Management", "Applicant Tracking System", "Leadership"],
        "education": [
            {"degree": "Master of Business Administration (MBA - HR)", "institution": "Boston University", "year": "2018"},
            {"degree": "Bachelor of Arts in Human Resources", "institution": "Penn State University", "year": "2015"}
        ],
        "summary": "Strategic Human Resources leader with 8 years of demonstrated excellence in scaling tech companies from 50 to 500+ employees. Expert in modern HRIS platforms, high-volume recruitment, and retention strategy.",
        "linkedin": "https://linkedin.com/in/marcus-vance-hr",
        "github": "",
        "portfolio": "",
        "status": "Interviewing",
        "match_score": 92
    },
    {
        "filename": "Priya_Sharma_Data_Scientist.pdf",
        "name": "Priya Sharma",
        "title": "Data Scientist",
        "email": "priya.sharma.ml@example.com",
        "phone": "+1 (555) 432-1098",
        "experience_years": 4.5,
        "skills": ["Python", "Machine Learning", "PyTorch", "Data Analysis", "Pandas", "NumPy", "SQL", "Tableau", "NLP"],
        "education": [
            {"degree": "Master of Science in Data Science", "institution": "Columbia University", "year": "2021"},
            {"degree": "Bachelor of Technology in Information Technology", "institution": "IIT Delhi", "year": "2019"}
        ],
        "summary": "Data Scientist and ML researcher specializing in predictive modeling, deep learning architectures, and customer behavior clustering with Python, PyTorch, and cloud big data infrastructure.",
        "linkedin": "https://linkedin.com/in/priyasharma-ml",
        "github": "https://github.com/priyasharma-ai",
        "portfolio": "https://priyasharma.ai",
        "status": "Shortlisted",
        "match_score": 90
    },
    {
        "filename": "Alexander_Reyes_Product_Manager.docx",
        "name": "Alexander Reyes",
        "title": "Product Manager",
        "email": "alex.reyes.pm@example.com",
        "phone": "+1 (555) 654-3210",
        "experience_years": 5.0,
        "skills": ["Product Strategy", "Project Management", "Agile", "Scrum", "Jira", "Stakeholder Management", "Google Analytics", "Figma"],
        "education": [
            {"degree": "Bachelor of Science in Industrial Engineering", "institution": "Georgia Tech", "year": "2020"}
        ],
        "summary": "Growth-focused Product Manager with 5 years leading cross-functional squads in SaaS product definition, user story refinement, roadmapping, and agile sprints.",
        "linkedin": "https://linkedin.com/in/alexreyes-pm",
        "github": "",
        "portfolio": "",
        "status": "New",
        "match_score": 85
    },
    {
        "filename": "Elena_Rostova_Digital_Marketing_Lead.pdf",
        "name": "Elena Rostova",
        "title": "Marketing Manager",
        "email": "elena.rostova.mkt@example.com",
        "phone": "+1 (555) 789-0123",
        "experience_years": 7.0,
        "skills": ["Digital Marketing", "SEO", "SEM", "Content Strategy", "HubSpot", "Social Media Marketing", "Lead Generation", "Copywriting"],
        "education": [
            {"degree": "Bachelor of Arts in Communications & Marketing", "institution": "Northwestern University", "year": "2017"}
        ],
        "summary": "Performance digital marketing strategist with proven track record generating over $15M in qualified pipeline. Mastery in multi-channel paid acquisition, SEO topical authority, and CRM lifecycle automation.",
        "linkedin": "https://linkedin.com/in/elenarostova",
        "github": "",
        "portfolio": "https://elenarostova.co",
        "status": "New",
        "match_score": 88
    }
]

def generate_sample_files(target_dir: str):
    """Generate sample PDF and DOCX files to disk."""
    os.makedirs(target_dir, exist_ok=True)
    generated_files = []
    
    for prof in SAMPLE_PROFILES:
        base_name = prof["filename"]
        target_path = os.path.join(target_dir, base_name)
        if base_name.endswith(".pdf"):
            export_single_candidate_pdf(prof, target_path)
        elif base_name.endswith(".docx"):
            export_single_candidate_docx(prof, target_path)
        generated_files.append(target_path)
        
    return generated_files
