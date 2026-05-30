import re
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Preformatted,
)
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER


def render_book_to_pdf(book_title: str, markdown_content: str, output_path: str):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        left_margin=20 * mm,
        right_margin=20 * mm,
        top_margin=20 * mm,
        bottom_margin=20 * mm,
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="BookTitle",
        fontSize=28,
        leading=34,
        spaceAfter=20,
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="H1",
        fontSize=20,
        leading=26,
        spaceBefore=20,
        spaceAfter=12,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="H2",
        fontSize=16,
        leading=20,
        spaceBefore=16,
        spaceAfter=8,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="H3",
        fontSize=13,
        leading=17,
        spaceBefore=12,
        spaceAfter=6,
        fontName="Helvetica-Bold",
    ))
    styles.add(ParagraphStyle(
        name="Body",
        fontSize=10,
        leading=14,
        spaceAfter=6,
        fontName="Helvetica",
    ))
    styles.add(ParagraphStyle(
        name="CodeBlock",
        fontSize=8,
        leading=10,
        fontName="Courier",
        backColor=colors.Color(0.95, 0.95, 0.95),
        leftIndent=10,
        spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name="BulletItem",
        fontSize=10,
        leading=14,
        leftIndent=20,
        spaceAfter=4,
        fontName="Helvetica",
    ))

    story = []
    story.append(Paragraph(book_title, styles["BookTitle"]))
    story.append(Spacer(1, 20))

    for line in markdown_content.split("\n"):
        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 6))
            continue

        if stripped.startswith("```"):
            continue

        if stripped.startswith("### "):
            story.append(Paragraph(stripped[4:], styles["H3"]))
        elif stripped.startswith("## "):
            story.append(Paragraph(stripped[3:], styles["H2"]))
        elif stripped.startswith("# "):
            story.append(Paragraph(stripped[2:], styles["H1"]))
        elif stripped.startswith("- ") or stripped.startswith("* "):
            text = _render_inline(stripped[2:])
            story.append(Paragraph(f"\u2022 {text}", styles["BulletItem"]))
        elif re.match(r"^\d+\.\s", stripped):
            parts = stripped.split(". ", 1)
            num = parts[0]
            text = _render_inline(parts[1] if len(parts) > 1 else "")
            story.append(Paragraph(f"{num}. {text}", styles["BulletItem"]))
        elif stripped.startswith("    ") or stripped.startswith("\t"):
            story.append(Preformatted(stripped, styles["CodeBlock"]))
        else:
            text = _render_inline(stripped)
            story.append(Paragraph(text, styles["Body"]))

    doc.build(story)


def _render_inline(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`", r"<font face='Courier' color='#333'>\1</font>", text)
    text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)
    return text
