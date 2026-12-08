"""Shared ReportLab styling, canvas construction, and archive writer utilities."""

import io
import os
from flask import current_app
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

VB_ESPRESSO = colors.HexColor("#1c1917")
VB_TERRACOTTA = colors.HexColor("#b84a27")
VB_SAND = colors.HexColor("#f5f1ea")
VB_STONE_LINE = colors.HexColor("#d6cfc4")


def create_pdf_canvas(margins_mm: tuple[int, int, int, int] = (14, 14, 16, 16)):
    """Initialize an in-memory A4 ReportLab SimpleDocTemplate and base stylesheet."""
    right_m, left_m, top_m, bottom_m = margins_mm
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=right_m * mm,
        leftMargin=left_m * mm,
        topMargin=top_m * mm,
        bottomMargin=bottom_m * mm,
    )
    return buffer, doc, getSampleStyleSheet()


def make_heading_style(name: str, parent_key: str, color, font_size: float, space_after: float = 4, leading: float | None = None):
    """Create a ReportLab ParagraphStyle tied to the default stylesheet."""
    styles = getSampleStyleSheet()
    kwargs = {"parent": styles[parent_key], "textColor": color, "fontSize": font_size, "spaceAfter": space_after}
    if leading is not None:
        kwargs["leading"] = leading
    return ParagraphStyle(name, **kwargs)


def build_data_table_style(font_size: float = 8.5, pad: int = 5, right_align_from_col: int | None = None) -> TableStyle:
    """Return consistent warm earthy table header and alternating-row formatting."""
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), VB_ESPRESSO),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("GRID", (0, 0), (-1, -1), 0.5, VB_STONE_LINE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, VB_SAND]),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
    ]
    if right_align_from_col is not None:
        commands.append(("ALIGN", (right_align_from_col, 1), (-1, -1), "RIGHT"))
    return TableStyle(commands)


def finalize_and_archive_pdf(
    doc: SimpleDocTemplate,
    buffer: io.BytesIO,
    elements: list,
    export_subdir: str,
    filename: str,
    archive: bool = True,
) -> bytes:
    """Render flowables to bytes and optionally archive the PDF under EXPORT_FOLDER."""
    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    if archive and current_app:
        export_dir = os.path.join(current_app.config["EXPORT_FOLDER"], export_subdir)
        os.makedirs(export_dir, exist_ok=True)
        with open(os.path.join(export_dir, filename), "wb") as fh:
            fh.write(pdf_bytes)
    return pdf_bytes
