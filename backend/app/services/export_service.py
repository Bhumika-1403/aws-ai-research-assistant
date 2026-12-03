import io
import re
from docx import Document
from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from app.schemas import ResearchResponse


def _ascii_safe(text: str) -> str:
    """Normalize common Unicode punctuation so built-in PDF fonts render reliably."""
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u00b7": "-",
        "\u2026": "...",
    }
    cleaned = text or ""
    for src, dst in replacements.items():
        cleaned = cleaned.replace(src, dst)
    return cleaned.encode("latin-1", errors="replace").decode("latin-1")


def safe_filename_slug(question: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", question.lower()).strip("-")
    return (slug[:48] or "research-report").strip("-")


def export_pdf_bytes(entry: ResearchResponse) -> bytes:
    """Generate a cleanly formatted multi-section PDF research report."""
    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def write_block(text: str, line_height: float = 5.5) -> None:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, line_height, _ascii_safe(text), wrapmode="CHAR")

    pdf.set_font("Helvetica", "B", 16)
    write_block("AWS AI Research Assistant Report", 8)
    pdf.set_font("Helvetica", "B", 12)
    write_block(entry.question, 7)
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 9)
    meta = (
        f"Profile: {entry.research_profile} | Depth: {entry.depth.value} | "
        f"Mode: {entry.mode.upper()} | Region: {entry.aws_region} | "
        f"Generated: {entry.generated_at.strftime('%Y-%m-%d %H:%M UTC')}"
    )
    write_block(meta, 5)
    pdf.ln(4)

    def add_heading(title: str) -> None:
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(20, 60, 140)
        write_block(title, 7)
        pdf.set_text_color(20, 20, 20)
        pdf.set_font("Helvetica", "", 10)

    add_heading("1. Executive Summary")
    write_block(entry.executive_summary)
    pdf.ln(3)

    add_heading("2. Key Findings")
    for idx, finding in enumerate(entry.key_findings, start=1):
        cites = " ".join(f"[{n}]" for n in finding.citation_numbers)
        write_block(f"{idx}. {finding.text} {cites}")
    pdf.ln(3)

    add_heading("3. Detailed Explanation")
    write_block(entry.detailed_explanation)
    pdf.ln(3)

    add_heading("4. Technical Architecture")
    write_block(entry.technical_architecture.overview)
    for layer in entry.technical_architecture.layers:
        write_block(f" - {layer}")
    pdf.ln(3)

    add_heading("5. Important Concepts")
    for concept in entry.important_concepts:
        write_block(f" * {concept.term}: {concept.definition}")
    pdf.ln(3)

    add_heading("6. Advantages & Limitations")
    for adv in entry.advantages_and_limitations.advantages:
        write_block(f" + {adv}")
    for lim in entry.advantages_and_limitations.limitations:
        write_block(f" - {lim}")
    pdf.ln(3)

    add_heading("7. Practical Applications")
    for app_item in entry.practical_applications:
        write_block(f" * {app_item}")
    pdf.ln(3)

    add_heading("8. Academic Research Papers")
    if entry.academic_papers:
        for paper in entry.academic_papers:
            authors = ", ".join(paper.authors[:3])
            year = paper.publication_year or "n.d."
            write_block(
                f" * {paper.title} ({authors}, {year} - {paper.venue})\n   {paper.url}"
            )
    else:
        write_block("No live academic papers attached to this brief.")
    pdf.ln(3)

    add_heading("9. Source References & Citations")
    for src in entry.sources:
        tag = "Simulated" if src.is_simulated else src.source_type
        write_block(
            f"[{src.citation_number}] {src.title} ({src.publisher}, {tag})\n    {src.url}"
        )
    pdf.ln(3)

    if entry.follow_up_messages:
        add_heading("10. Follow-up Research Discussion")
        for msg in entry.follow_up_messages:
            speaker = "User" if msg.role == "user" else "Assistant"
            write_block(f"{speaker}: {msg.content}")
        pdf.ln(2)

    return bytes(pdf.output())


def export_docx_bytes(entry: ResearchResponse) -> bytes:
    """Generate a structured Microsoft Word (.docx) report."""
    doc = Document()
    doc.add_heading("AWS AI Research Assistant Report", level=0)
    doc.add_heading(entry.question, level=1)

    meta = doc.add_paragraph()
    meta.add_run(
        f"Researcher Profile: {entry.research_profile} | Depth: {entry.depth.value} | "
        f"Mode: {entry.mode.upper()} | Target Region: {entry.aws_region} | "
        f"Generated: {entry.generated_at.strftime('%Y-%m-%d %H:%M UTC')}"
    ).italic = True

    doc.add_heading("1. Executive Summary", level=2)
    doc.add_paragraph(entry.executive_summary)

    doc.add_heading("2. Key Findings", level=2)
    for finding in entry.key_findings:
        cites = " ".join(f"[{n}]" for n in finding.citation_numbers)
        doc.add_paragraph(f"{finding.text} {cites}", style="List Bullet")

    doc.add_heading("3. Detailed Explanation", level=2)
    for para in entry.detailed_explanation.split("\n\n"):
        if para.strip():
            doc.add_paragraph(para.strip())

    doc.add_heading("4. Technical Architecture", level=2)
    doc.add_paragraph(entry.technical_architecture.overview)
    for layer in entry.technical_architecture.layers:
        doc.add_paragraph(layer, style="List Bullet")
    doc.add_paragraph(f"Data Flow: {entry.technical_architecture.data_flow}")

    doc.add_heading("5. Important Concepts", level=2)
    for concept in entry.important_concepts:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"{concept.term}: ").bold = True
        p.add_run(concept.definition)

    doc.add_heading("6. Advantages & Limitations", level=2)
    doc.add_heading("Advantages", level=3)
    for adv in entry.advantages_and_limitations.advantages:
        doc.add_paragraph(adv, style="List Bullet")
    doc.add_heading("Limitations", level=3)
    for lim in entry.advantages_and_limitations.limitations:
        doc.add_paragraph(lim, style="List Bullet")

    doc.add_heading("7. Practical Applications", level=2)
    for app_item in entry.practical_applications:
        doc.add_paragraph(app_item, style="List Bullet")

    doc.add_heading("8. Academic Research Papers", level=2)
    if entry.academic_papers:
        for paper in entry.academic_papers:
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(paper.title).bold = True
            p.add_run(
                f" — {', '.join(paper.authors)} ({paper.publication_year or 'n.d.'}, {paper.venue})\n"
                f"URL: {paper.url}"
            )
    else:
        doc.add_paragraph("No academic papers retrieved for this brief.")

    doc.add_heading("9. Source References & Citations", level=2)
    for src in entry.sources:
        tag = "Simulated" if src.is_simulated else src.source_type
        doc.add_paragraph(
            f"[{src.citation_number}] {src.title} ({src.publisher}, {tag}) — {src.url}"
        )

    if entry.follow_up_messages:
        doc.add_heading("10. Follow-up Discussion", level=2)
        for msg in entry.follow_up_messages:
            p = doc.add_paragraph()
            p.add_run("User: " if msg.role == "user" else "Assistant: ").bold = True
            p.add_run(msg.content)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def export_xlsx_bytes(entry: ResearchResponse) -> bytes:
    """Generate a structured multi-sheet Excel (.xlsx) workbook."""
    wb = Workbook()
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")

    def style_header(ws) -> None:
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font

    # Sheet 1: Overview & Narrative
    ws_summary = wb.active
    ws_summary.title = "Overview"
    ws_summary.append(["Field", "Value"])
    style_header(ws_summary)
    ws_summary.append(["Question", entry.question])
    ws_summary.append(["Researcher Profile", entry.research_profile])
    ws_summary.append(["Depth", entry.depth.value])
    ws_summary.append(["AI Mode", entry.mode])
    ws_summary.append(["Target AWS Region", entry.aws_region])
    ws_summary.append(["Source Provider", entry.source_provider])
    ws_summary.append(["Generated At", entry.generated_at.isoformat()])
    ws_summary.append(["Executive Summary", entry.executive_summary])
    ws_summary.append(["Detailed Explanation", entry.detailed_explanation])
    ws_summary.append(["Architecture Overview", entry.technical_architecture.overview])
    ws_summary.column_dimensions["A"].width = 24
    ws_summary.column_dimensions["B"].width = 96

    # Sheet 2: Key Findings
    ws_findings = wb.create_sheet("Key Findings")
    ws_findings.append(["#", "Finding", "Citations"])
    style_header(ws_findings)
    for idx, f in enumerate(entry.key_findings, start=1):
        ws_findings.append([idx, f.text, ", ".join(f"[{n}]" for n in f.citation_numbers)])
    ws_findings.column_dimensions["A"].width = 6
    ws_findings.column_dimensions["B"].width = 90
    ws_findings.column_dimensions["C"].width = 18

    # Sheet 3: Academic Papers
    ws_papers = wb.create_sheet("Academic Papers")
    ws_papers.append(["Title", "Authors", "Year", "Venue", "Cited By", "Provider", "URL", "PDF URL"])
    style_header(ws_papers)
    for paper in entry.academic_papers:
        ws_papers.append([
            paper.title,
            ", ".join(paper.authors),
            paper.publication_year or "",
            paper.venue,
            paper.cited_by_count if paper.cited_by_count is not None else "",
            paper.provider,
            paper.url,
            paper.pdf_url or "",
        ])
    for col, width in zip("ABCDEFGH", [48, 32, 8, 28, 10, 12, 42, 42]):
        ws_papers.column_dimensions[col].width = width

    # Sheet 4: Sources & Citations
    ws_sources = wb.create_sheet("Sources")
    ws_sources.append(["Citation", "Title", "Publisher", "Type", "Simulated", "Relevance", "URL", "Excerpt"])
    style_header(ws_sources)
    for src in entry.sources:
        ws_sources.append([
            f"[{src.citation_number}]",
            src.title,
            src.publisher,
            src.source_type,
            "Yes" if src.is_simulated else "No",
            round(src.relevance_score, 2),
            src.url,
            src.snippet,
        ])
    for col, width in zip("ABCDEFGH", [10, 42, 24, 16, 12, 12, 42, 60]):
        ws_sources.column_dimensions[col].width = width

    # Sheet 5: Follow-up Chat
    ws_chat = wb.create_sheet("Follow-ups")
    ws_chat.append(["Timestamp", "Role", "Message", "Citations"])
    style_header(ws_chat)
    for msg in entry.follow_up_messages:
        ws_chat.append([
            msg.created_at.isoformat(),
            msg.role,
            msg.content,
            ", ".join(f"[{n}]" for n in msg.citation_numbers),
        ])
    for col, width in zip("ABCD", [26, 12, 85, 16]):
        ws_chat.column_dimensions[col].width = width

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
