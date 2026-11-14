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
    wb = Workbook()
    ws = wb.active
    ws.title = "Candidates Master"
    ws.views.sheetView[0].showGridLines = True

    # Title
    ws.merge_cells("A1:L1")
    title_cell = ws["A1"]
    title_cell.value = "HR TALENT ACQUISITION - CANDIDATE PARSER & ATS DATABASE"
    title_cell.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    title_cell.fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:L2")
    sub_cell = ws["A2"]
    sub_cell.value = f"Total Parsed Profiles: {len(candidates)} | Exported from HR CV Intelligence System"
    sub_cell.font = Font(name="Calibri", size=10, italic=True, color="64748B")
    sub_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 20

    headers = [
        "Candidate ID",
        "Full Name",
        "Job Title",
        "Profession Category",
        "Email",
        "Phone",
        "Location",
        "Experience (Yrs)",
        "Key Skills",
        "Education & Degrees",
        "Certifications",
        "HR Status",
        "ATS Match (%)"
    ]

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin', color="CBD5E1"),
        right=Side(style='thin', color="CBD5E1"),
        top=Side(style='thin', color="CBD5E1"),
        bottom=Side(style='thin', color="CBD5E1")
    )

    ws.row_dimensions[4].height = 28
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    status_colors = {
        "Shortlisted": "DCFCE7",
        "Interviewing": "FEF3C7",
        "New": "E0E7FF",
        "On Hold": "F3F4F6",
        "Rejected": "FEE2E2"
    }

    row_idx = 5
    for idx, c in enumerate(candidates, start=1):
        ws.row_dimensions[row_idx].height = 22

        skills_str = ", ".join(c.get("skills", []))
        edu_list = c.get("education", [])
        edu_str = "; ".join([f"{e.get('degree','')} ({e.get('year','')})".strip() for e in edu_list]) if edu_list else "N/A"
        certs_str = ", ".join(c.get("certifications", [])) if c.get("certifications") else "N/A"
        status = c.get("status", "New")

        row_data = [
            f"CAN-{idx:03d}",
            c.get("name", "N/A"),
            c.get("title", "N/A"),
            c.get("profession", "General"),
            c.get("email", "N/A"),
            c.get("phone", "N/A"),
            c.get("location", "N/A"),
            c.get("experience_years", 0),
            skills_str,
            edu_str,
            certs_str,
            status,
            f"{c.get('match_score', 0)}%"
        ]

        row_bg = "F8FAFC" if row_idx % 2 == 0 else "FFFFFF"
        for col_idx, val in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = Font(name="Calibri", size=10)
            cell.border = thin_border
            cell.fill = PatternFill(start_color=row_bg, end_color=row_bg, fill_type="solid")

            if col_idx in [1, 8, 12, 13]:
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

            if col_idx == 12 and status in status_colors:
                cell.fill = PatternFill(start_color=status_colors[status], end_color=status_colors[status], fill_type="solid")
                cell.font = Font(name="Calibri", size=10, bold=True)

        row_idx += 1

    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = max(len(str(cell.value or "")) for cell in col if cell.row >= 4)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 40)

    wb.save(output_path)
    return output_path


def export_single_candidate_docx(candidate: Dict[str, Any], output_path: str):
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

    # Contact
    contact_parts = []
    if candidate.get("email"): contact_parts.append(f"Email: {candidate['email']}")
    if candidate.get("phone"): contact_parts.append(f"Phone: {candidate['phone']}")
    if candidate.get("location"): contact_parts.append(f"Location: {candidate['location']}")
    if candidate.get("linkedin"): contact_parts.append(f"LinkedIn: {candidate['linkedin']}")

    p_contact = doc.add_paragraph(" | ".join(contact_parts))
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
    doc.add_paragraph(candidate.get("summary", "N/A"))

    # Skills
    add_sec("Core Skills & Competencies")
    skills = candidate.get("skills", [])
    doc.add_paragraph(" • ".join(skills) if skills else "N/A")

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
