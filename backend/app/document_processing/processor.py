from __future__ import annotations

import io
import logging
from pathlib import Path
from typing import Tuple

import pymupdf as fitz
from docx import Document as DocxDocument
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

logger = logging.getLogger(__name__)


def extract_text_from_upload(filename: str, content: bytes) -> Tuple[str, str]:
    """Extract readable text from uploaded PDF, DOCX, TXT, or image (best-effort OCR).

    Does NOT claim document authenticity verification.
    Returns (extracted_preview, extraction_method).
    """
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        doc = fitz.open(stream=content, filetype="pdf")
        pages = [page.get_text("text").strip() for page in doc]
        doc.close()
        text = "\n".join(p for p in pages if p).strip()
        return text[:4000], "pymupdf"

    if ext == ".docx":
        docx_doc = DocxDocument(io.BytesIO(content))
        lines = [p.text.strip() for p in docx_doc.paragraphs if p.text.strip()]
        return "\n".join(lines)[:4000], "python-docx"

    if ext in (".txt", ".csv", ".json"):
        return content.decode("utf-8", errors="ignore")[:4000], "plain-text"

    if ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"):
        img = Image.open(io.BytesIO(content))
        width, height = img.size
        # Optional local OCR if pytesseract & tesseract binary exist
        try:
            import pytesseract  # type: ignore

            ocr_text = pytesseract.image_to_string(img).strip()
            if ocr_text:
                return ocr_text[:4000], "pytesseract-ocr"
        except Exception:
            pass
        return (
            f"Image document uploaded ({img.format or ext.upper()}, {width}x{height}px). "
            "No local OCR text extractor was invoked; stored solely for personal checklist organisation.",
            "image-metadata",
        )

    raise ValueError("Unsupported file format. Allowed: PDF, DOCX, TXT, PNG, JPG.")


def parse_scheme_pdf_text(content: bytes) -> dict:
    """Extract structured candidate fields from an official scheme PDF into a pending-review draft."""
    text, _ = extract_text_from_upload("scheme.pdf", content)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    title = lines[0][:160] if lines else "Imported PDF Scheme Draft"
    body = " ".join(lines[1:])[:3000] if len(lines) > 1 else text[:3000]
    return {
        "short_title": title,
        "official_name": title,
        "description": body or "Extracted from uploaded scheme document. Reviewer verification required.",
        "raw_extracted_text": text,
    }


def export_comparison_pdf(schemes: list) -> bytes:
    """Generate a clean comparison PDF table using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=28,
        rightMargin=28,
        topMargin=28,
        bottomMargin=28,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "UrimaiqTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.HexColor("#12345B"),
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "UrimaiqSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#63758A"),
        spaceAfter=12,
    )
    cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=8.5, leading=11)
    hdr_style = ParagraphStyle(
        "HeaderCell", parent=styles["Normal"], fontSize=9, leading=11, textColor=colors.white
    )

    elements = [
        Paragraph("URIMAIQ — Government Scheme Comparison Report", title_style),
        Paragraph(
            "Informational comparison compiled from verified scheme records. Always confirm final terms on the official source portal.",
            sub_style,
        ),
    ]

    headers = [Paragraph("<b>Attribute</b>", hdr_style)] + [
        Paragraph(f"<b>{s.short_title}</b>", hdr_style) for s in schemes
    ]
    rows = [headers]

    def row(label: str, getter):
        vals = [Paragraph(f"<b>{label}</b>", cell_style)]
        for s in schemes:
            raw = getter(s) or "Verify on official portal"
            vals.append(Paragraph(str(raw).replace("&", "&amp;").replace("<", "&lt;"), cell_style))
        rows.append(vals)

    row("Official Scheme Name", lambda s: s.official_name)
    row("Department", lambda s: s.department.name_en if s.department else "")
    row("Government Level", lambda s: s.government_level.title())
    row("Geographic Applicability", lambda s: s.district_applicability or s.state_applicability)
    row("Beneficiary Group", lambda s: ", ".join(s.beneficiary_groups or []))
    row("Eligibility Conditions", lambda s: s.eligibility_summary)
    row("Age Criteria", lambda s: s.age_requirements)
    row("Income Criteria", lambda s: s.income_requirements)
    row("Benefits", lambda s: s.benefits_summary)
    row("Financial Assistance", lambda s: s.benefit_amount_text)
    row(
        "Documents Required",
        lambda s: ", ".join(d.document_name_en for d in s.documents) if s.documents else "See portal",
    )
    row("Application Method", lambda s: s.application_process)
    row(
        "Application Deadline",
        lambda s: s.application_end_date.isoformat() if s.application_end_date else "Ongoing / Check official portal",
    )
    row("Official Source", lambda s: s.official_information_url)
    row(
        "Last Verified Date",
        lambda s: s.last_verified_date.isoformat() if s.last_verified_date else "Pending",
    )

    col_widths = [130] + [int((786 - 130) / max(1, len(schemes)))] * len(schemes)
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12345B")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DFE8F2")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F8FC")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 10))
    elements.append(
        Paragraph(
            "Disclaimer: Side-by-side differences are factual summaries and do not imply that one scheme is universally better or guarantee eligibility.",
            sub_style,
        )
    )
    doc.build(elements)
    return buffer.getvalue()
