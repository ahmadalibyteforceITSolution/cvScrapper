import os
from typing import List, Dict, Any
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def export_candidates_to_excel(candidates: List[Dict[str, Any]], output_path: str):
    """
    Export all candidate profiles scraped from CVs to a multi-sheet master Excel workbook.
    - Sheet 1: Candidates Overview (ATS dashboard high-level recruitment view)
    - Sheet 2: Complete Scraped Details (Every single field scraped from the CV)
    """
    wb = Workbook()

    # Styling presets
    font_family = "Segoe UI"
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(name=font_family, size=11, bold=True, color="FFFFFF")
    title_font = Font(name=font_family, size=15, bold=True, color="FFFFFF")
    sub_font = Font(name=font_family, size=9.5, italic=True, color="E2E8F0")
    
    thin_border = Border(
        left=Side(style='thin', color="CBD5E1"),
        right=Side(style='thin', color="CBD5E1"),
        top=Side(style='thin', color="CBD5E1"),
        bottom=Side(style='thin', color="CBD5E1")
    )

    status_colors = {
        "Shortlisted": "DCFCE7",
        "Interviewing": "FEF3C7",
        "New": "E0E7FF",
        "On Hold": "F3F4F6",
        "Rejected": "FEE2E2"
    }

    # ==========================================
    # SHEET 1: CANDIDATES OVERVIEW
    # ==========================================
    ws1 = wb.active
    ws1.title = "Candidates Overview"
    ws1.views.sheetView[0].showGridLines = True

    # Title Banner
    ws1.merge_cells("A1:O1")
    t1 = ws1["A1"]
    t1.value = "HR TALENT ACQUISITION • CANDIDATE ATS OVERVIEW"
    t1.font = title_font
    t1.fill = header_fill
    t1.alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[1].height = 36

    ws1.merge_cells("A2:O2")
    s1 = ws1["A2"]
    s1.value = f"Total Scraped Profiles: {len(candidates)} | Extracted & Persisted in SQL Database"
    s1.font = sub_font
    s1.fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    s1.alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[2].height = 20

    headers_ws1 = [
        "Candidate ID",
        "Full Name",
        "Profession Category",
        "Job Title",
        "HR Status",
        "ATS Match (%)",
        "Experience (Yrs)",
        "Email Address",
        "Phone Number",
        "Location",
        "Key Skills Summary",
        "Education & Degrees",
        "Certifications",
        "Spoken Languages",
        "Original CV Filename"
    ]

    ws1.row_dimensions[4].height = 28
    for col_idx, header in enumerate(headers_ws1, start=1):
        cell = ws1.cell(row=4, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    row_idx = 5
    for idx, c in enumerate(candidates, start=1):
        ws1.row_dimensions[row_idx].height = 24

        skills_str = ", ".join(c.get("skills", [])[:10])
        edu_list = c.get("education", [])
        edu_str = "; ".join([f"{e.get('degree','')} ({e.get('institution','')})".strip(' ()') for e in edu_list]) if edu_list else "N/A"
        certs_str = ", ".join(c.get("certifications", [])) if c.get("certifications") else "N/A"
        langs_str = ", ".join(c.get("languages", [])) if c.get("languages") else "N/A"
        status = c.get("status", "New")

        row_data_ws1 = [
            f"CAN-{idx:03d}",
            c.get("name", "N/A"),
            c.get("profession", "General"),
            c.get("title", "N/A"),
            status,
            f"{c.get('match_score', 0)}%",
            c.get("experience_years", 0),
            c.get("email", "N/A"),
            c.get("phone", "N/A"),
            c.get("location", "N/A"),
            skills_str,
            edu_str,
            certs_str,
            langs_str,
            c.get("filename", "N/A")
        ]

        row_bg = "F8FAFC" if row_idx % 2 == 0 else "FFFFFF"
        for col_idx, val in enumerate(row_data_ws1, start=1):
            cell = ws1.cell(row=row_idx, column=col_idx, value=val)
            cell.font = Font(name=font_family, size=9.5)
            cell.border = thin_border
            cell.fill = PatternFill(start_color=row_bg, end_color=row_bg, fill_type="solid")

            if col_idx in [1, 5, 6, 7]:
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            # Status pill styling
            if col_idx == 5 and status in status_colors:
                cell.fill = PatternFill(start_color=status_colors[status], end_color=status_colors[status], fill_type="solid")
                cell.font = Font(name=font_family, size=9.5, bold=True)

        row_idx += 1

    # Freeze header row & add auto-filter
    ws1.freeze_panes = "A5"
    ws1.auto_filter.ref = f"A4:O{max(row_idx-1, 4)}"

    for col in ws1.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = max(len(str(cell.value or "")) for cell in col if cell.row >= 4)
        ws1.column_dimensions[col_letter].width = min(max(max_len + 3, 14), 45)


    # ==========================================
    # SHEET 2: COMPLETE SCRAPED DETAILS
    # ==========================================
    ws2 = wb.create_sheet(title="Complete Scraped Details")
    ws2.views.sheetView[0].showGridLines = True

    # Title Banner
    ws2.merge_cells("A1:X1")
    t2 = ws2["A1"]
    t2.value = "COMPREHENSIVE CV SCRAPED DATA • FULL FIELDS PERSISTED IN SQL DATABASE"
    t2.font = title_font
    t2.fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    t2.alignment = Alignment(horizontal="center", vertical="center")
    ws2.row_dimensions[1].height = 36

    ws2.merge_cells("A2:X2")
    s2 = ws2["A2"]
    s2.value = "Includes full career history, academic degrees, certifications, projects, languages, links, summary, and full raw CV text."
    s2.font = sub_font
    s2.fill = PatternFill(start_color="334155", end_color="334155", fill_type="solid")
    s2.alignment = Alignment(horizontal="center", vertical="center")
    ws2.row_dimensions[2].height = 20

    headers_ws2 = [
        "Candidate ID",
        "Full Name",
        "Job Title",
        "Profession Category",
        "Email Address",
        "Phone Number",
        "City / Location",
        "Total Experience (Years)",
        "All Scraped Skills",
        "Skills Count",
        "Work Experience History",
        "Education & Degrees",
        "Certifications & Credentials",
        "Spoken Languages",
        "Key Projects & Portfolio",
        "Executive Summary / Profile Bio",
        "LinkedIn Profile URL",
        "GitHub Profile URL",
        "Portfolio / Website URL",
        "ATS Match Score (%)",
        "HR Status",
        "Original CV File Name",
        "Date Saved in SQL",
        "Full Raw Scraped Text"
    ]

    header_fill_ws2 = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    ws2.row_dimensions[4].height = 28
    for col_idx, header in enumerate(headers_ws2, start=1):
        cell = ws2.cell(row=4, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill_ws2
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    row_idx = 5
    for idx, c in enumerate(candidates, start=1):
        ws2.row_dimensions[row_idx].height = 42

        # 1. Format Work Experience History
        exp_hist = c.get("experience_history", [])
        if exp_hist:
            exp_parts = []
            for item in exp_hist:
                role = item.get("role_company", "").strip()
                period = item.get("period", "").strip()
                desc = item.get("description", "").strip()
                entry = f"[{period}] {role}"
                if desc:
                    entry += f": {desc}"
                exp_parts.append(entry)
            exp_hist_str = "\n".join(exp_parts)
        else:
            exp_hist_str = "N/A"

        # 2. Format Education
        edu_list = c.get("education", [])
        if edu_list:
            edu_parts = []
            for edu in edu_list:
                deg = edu.get("degree", "").strip()
                inst = edu.get("institution", "").strip()
                yr = edu.get("year", "").strip()
                e_str = deg
                if inst: e_str += f" — {inst}"
                if yr: e_str += f" ({yr})"
                edu_parts.append(e_str)
            edu_str = "\n".join(edu_parts)
        else:
            edu_str = "N/A"

        # 3. Format Projects
        proj_list = c.get("projects", [])
        if proj_list:
            proj_parts = []
            for p in proj_list:
                title = p.get("title", "").strip()
                details = p.get("details", "").strip()
                p_str = title
                if details: p_str += f" - {details}"
                proj_parts.append(p_str)
            proj_str = "\n".join(proj_parts)
        else:
            proj_str = "N/A"

        skills = c.get("skills", [])
        skills_str = ", ".join(skills)
        certs_str = ", ".join(c.get("certifications", [])) if c.get("certifications") else "N/A"
        langs_str = ", ".join(c.get("languages", [])) if c.get("languages") else "N/A"
        status = c.get("status", "New")
        raw_text = c.get("raw_text", "") or c.get("raw_text_preview", "")
        # Limit raw_text to 30,000 characters to stay within openpyxl cell limits
        raw_text_cell = raw_text[:30000] if raw_text else "N/A"

        row_data_ws2 = [
            f"CAN-{idx:03d}",
            c.get("name", "N/A"),
            c.get("title", "N/A"),
            c.get("profession", "General"),
            c.get("email", "N/A"),
            c.get("phone", "N/A"),
            c.get("location", "N/A"),
            c.get("experience_years", 0),
            skills_str,
            len(skills),
            exp_hist_str,
            edu_str,
            certs_str,
            langs_str,
            proj_str,
            c.get("summary", "N/A"),
            c.get("linkedin", ""),
            c.get("github", ""),
            c.get("portfolio", ""),
            f"{c.get('match_score', 0)}%",
            status,
            c.get("filename", "N/A"),
            c.get("created_at", "N/A"),
            raw_text_cell
        ]

        row_bg = "F8FAFC" if row_idx % 2 == 0 else "FFFFFF"
        for col_idx, val in enumerate(row_data_ws2, start=1):
            cell = ws2.cell(row=row_idx, column=col_idx, value=val)
            cell.font = Font(name=font_family, size=9.5)
            cell.border = thin_border
            cell.fill = PatternFill(start_color=row_bg, end_color=row_bg, fill_type="solid")

            # Alignment and text wrapping
            if col_idx in [1, 8, 10, 20, 21]:
                cell.alignment = Alignment(horizontal="center", vertical="top")
            elif col_idx in [9, 11, 12, 15, 16, 24]:
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            else:
                cell.alignment = Alignment(horizontal="left", vertical="top")

            if col_idx == 21 and status in status_colors:
                cell.fill = PatternFill(start_color=status_colors[status], end_color=status_colors[status], fill_type="solid")
                cell.font = Font(name=font_family, size=9.5, bold=True)

        row_idx += 1

    ws2.freeze_panes = "A5"
    ws2.auto_filter.ref = f"A4:X{max(row_idx-1, 4)}"

    # Specific clean widths for detailed columns
    col_widths = {
        1: 14,   # ID
        2: 24,   # Name
        3: 26,   # Title
        4: 20,   # Profession
        5: 28,   # Email
        6: 20,   # Phone
        7: 20,   # Location
        8: 14,   # Exp Yrs
        9: 35,   # Skills
        10: 12,  # Skills count
        11: 45,  # Work Experience History
        12: 38,  # Education
        13: 26,  # Certifications
        14: 20,  # Languages
        15: 35,  # Projects
        16: 45,  # Summary
        17: 30,  # LinkedIn
        18: 26,  # GitHub
        19: 26,  # Portfolio
        20: 14,  # ATS Match
        21: 16,  # HR Status
        22: 30,  # Filename
        23: 20,  # Date
        24: 50   # Full Raw Text
    }

    for col_idx, width in col_widths.items():
        col_letter = get_column_letter(col_idx)
        ws2.column_dimensions[col_letter].width = width

    wb.save(output_path)
    return output_path


def export_single_candidate_docx(candidate: Dict[str, Any], output_path: str):
    """Export an individual arranged CV to Word (.docx) format."""
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    # Name
    p_name = doc.add_paragraph()
    r_name = p_name.add_run(candidate.get("name", "Candidate Name"))
    r_name.font.name = "Arial"
    r_name.font.size = Pt(22)
    r_name.font.bold = True
    r_name.font.color.rgb = RGBColor(30, 58, 138)
    p_name.paragraph_format.space_after = Pt(2)

    # Title
    p_title = doc.add_paragraph()
    r_title = p_title.add_run(candidate.get("title", "Professional Profile").upper())
    r_title.font.name = "Arial"
    r_title.font.size = Pt(11)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(100, 116, 139)
    p_title.paragraph_format.space_after = Pt(4)

    # Contact Info
    contact_parts = []
    if candidate.get("email"): contact_parts.append(f"Email: {candidate['email']}")
    if candidate.get("phone"): contact_parts.append(f"Phone: {candidate['phone']}")
    if candidate.get("location"): contact_parts.append(f"Location: {candidate['location']}")
    if candidate.get("linkedin"): contact_parts.append(f"LinkedIn: {candidate['linkedin']}")
    if candidate.get("github"): contact_parts.append(f"GitHub: {candidate['github']}")
    if candidate.get("portfolio"): contact_parts.append(f"Portfolio: {candidate['portfolio']}")

    p_contact = doc.add_paragraph(" | ".join(contact_parts))
    if p_contact.runs:
        p_contact.runs[0].font.size = Pt(9.5)
        p_contact.runs[0].font.color.rgb = RGBColor(71, 85, 105)
    p_contact.paragraph_format.space_after = Pt(12)

    def add_sec(title):
        p = doc.add_paragraph()
        r = p.add_run(title.upper())
        r.font.name = "Arial"
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = RGBColor(37, 99, 235)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)

    # Summary
    add_sec("Executive Summary")
    p_sum = doc.add_paragraph(candidate.get("summary", "N/A"))
    p_sum.paragraph_format.space_after = Pt(8)

    # Skills
    add_sec("Core Competencies & Skills")
    skills = candidate.get("skills", [])
    if skills:
        doc.add_paragraph(" • ".join(skills))
    else:
        doc.add_paragraph("Skills not specified.")

    # Experience History
    exp_hist = candidate.get("experience_history", [])
    if exp_hist:
        add_sec("Professional Experience")
        for item in exp_hist:
            p = doc.add_paragraph(style='List Bullet')
            p.add_run(f"{item.get('role_company', 'Role')}: ").bold = True
            p.add_run(f"{item.get('period', '')}\n")
            if item.get("description"):
                p.add_run(f"{item['description']}")

    # Education
    add_sec("Education & Credentials")
    edu_list = candidate.get("education", [])
    if edu_list:
        for edu in edu_list:
            p = doc.add_paragraph(style='List Bullet')
            p.add_run(edu.get('degree', 'Degree')).bold = True
            if edu.get("institution"): p.add_run(f" - {edu['institution']}")
            if edu.get("year"): p.add_run(f" ({edu['year']})")
    else:
        doc.add_paragraph("Education details not detected.")

    # Certifications
    certs = candidate.get("certifications", [])
    if certs:
        add_sec("Certifications & Licenses")
        doc.add_paragraph(" • ".join(certs))

    # Languages
    langs = candidate.get("languages", [])
    if langs:
        add_sec("Languages")
        doc.add_paragraph(" • ".join(langs))

    doc.save(output_path)
    return output_path


def export_single_candidate_pdf(candidate: Dict[str, Any], output_path: str):
    """Export an individual arranged CV to PDF format."""
    pdf = SimpleDocTemplate(output_path, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()

    title_s = ParagraphStyle('DocTitle', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=colors.HexColor('#1E3A8A'))
    sub_s = ParagraphStyle('DocSub', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=11, leading=14, textColor=colors.HexColor('#64748B'))
    contact_s = ParagraphStyle('DocContact', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12, textColor=colors.HexColor('#475569'))
    sec_s = ParagraphStyle('SectionHeader', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=11, leading=14, textColor=colors.HexColor('#2563EB'), spaceBefore=10, spaceAfter=3)
    body_s = ParagraphStyle('Body', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12, textColor=colors.HexColor('#1E293B'))

    story = []
    story.append(Paragraph(candidate.get("name", "Candidate Profile"), title_s))
    story.append(Paragraph((candidate.get("title", "Specialist")).upper(), sub_s))
    story.append(Spacer(1, 4))

    contacts = []
    if candidate.get("email"): contacts.append(f"<b>Email:</b> {candidate['email']}")
    if candidate.get("phone"): contacts.append(f"<b>Phone:</b> {candidate['phone']}")
    if candidate.get("location"): contacts.append(f"<b>Location:</b> {candidate['location']}")
    if candidate.get("experience_years"): contacts.append(f"<b>Exp:</b> {candidate['experience_years']} Yrs")
    if candidate.get("linkedin"): contacts.append(f"<b>LinkedIn:</b> {candidate['linkedin']}")
    story.append(Paragraph(" &nbsp;|&nbsp; ".join(contacts), contact_s))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#CBD5E1'), spaceAfter=8))

    story.append(Paragraph("EXECUTIVE SUMMARY", sec_s))
    story.append(Paragraph(candidate.get("summary", "N/A"), body_s))
    story.append(Spacer(1, 6))

    story.append(Paragraph("CORE SKILLS & EXPERTISE", sec_s))
    skills = candidate.get("skills", [])
    if skills:
        skill_rows = []
        for i in range(0, len(skills), 3):
            chunk = skills[i:i + 3]
            row = [f"• {s}" for s in chunk]
            while len(row) < 3: row.append("")
            skill_rows.append(row)
        t_skills = Table(skill_rows, colWidths=[175, 175, 175])
        t_skills.setStyle(TableStyle([
            ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
            ('FONTSIZE', (0,0), (-1,-1), 8.5),
            ('TEXTCOLOR', (0,0), (-1,-1), colors.HexColor('#334155')),
            ('BOTTOMPADDING', (0,0), (-1,-1), 2),
            ('TOPPADDING', (0,0), (-1,-1), 2),
        ]))
        story.append(t_skills)

    story.append(Spacer(1, 6))
    story.append(Paragraph("EDUCATION & QUALIFICATIONS", sec_s))
    for edu in candidate.get("education", []):
        story.append(Paragraph(f"• <b>{edu.get('degree', '')}</b> — {edu.get('institution', '')} ({edu.get('year', '')})", body_s))

    certs = candidate.get("certifications", [])
    if certs:
        story.append(Spacer(1, 6))
        story.append(Paragraph("CERTIFICATIONS", sec_s))
        story.append(Paragraph(" • ".join(certs), body_s))

    story.append(Spacer(1, 10))
    meta_box = [
        [
            Paragraph(f"<b>Match Score:</b> {candidate.get('match_score', 0)}%", body_s),
            Paragraph(f"<b>Status:</b> {candidate.get('status', 'New')}", body_s),
            Paragraph(f"<b>File:</b> {candidate.get('filename', 'N/A')}", body_s)
        ]
    ]
    t_meta = Table(meta_box, colWidths=[175, 175, 175])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
        ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_meta)

    pdf.build(story)
    return output_path
