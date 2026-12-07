"""Procurement analytics, reporting, CSV export, and ReportLab PDF report generation."""

from collections import defaultdict
import csv
import io
import os
from flask import current_app
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.delivery import Delivery
from app.models.purchase_order import PurchaseOrder
from app.models.quotation import Quotation
from app.models.quotation_request import QuotationRequest
from app.models.vendor_rating import VendorRating
from app.utils.currency import format_currency


ACTIVE_PO_STATUSES = {"approved", "sent", "partially_received", "received", "closed"}


def get_procurement_reports(business_id: int, currency: str = "USD") -> dict:
    """Aggregate business-isolated KPIs, monthly spend, vendor spend, RFQ savings, and delivery stats."""
    orders = PurchaseOrder.query.filter_by(business_id=business_id).order_by(PurchaseOrder.order_date.asc()).all()
    rfqs = QuotationRequest.query.filter_by(business_id=business_id).order_by(QuotationRequest.created_at.desc()).all()
    deliveries = Delivery.query.filter_by(business_id=business_id).order_by(Delivery.created_at.desc()).all()
    ratings = VendorRating.query.filter_by(business_id=business_id).all()

    committed_orders = [o for o in orders if o.status in ACTIVE_PO_STATUSES]
    pending_orders = [o for o in orders if o.status in ("draft", "pending_approval", "approved", "sent", "partially_received")]
    total_spend = round(sum(o.total_amount for o in committed_orders), 2)

    monthly_map: dict[str, float] = defaultdict(float)
    vendor_spend_map: dict[int, dict] = {}

    for o in committed_orders:
        month_key = o.order_date.strftime("%Y-%m") if o.order_date else "Unknown"
        monthly_map[month_key] += o.total_amount
        if o.vendor_id not in vendor_spend_map:
            vendor_spend_map[o.vendor_id] = {
                "vendor_id": o.vendor_id,
                "vendor_name": o.vendor.business_name if o.vendor else f"Vendor #{o.vendor_id}",
                "order_count": 0,
                "total_spend": 0.0,
                "avg_rating": o.vendor.average_rating if o.vendor else 0.0,
            }
        vendor_spend_map[o.vendor_id]["order_count"] += 1
        vendor_spend_map[o.vendor_id]["total_spend"] = round(
            vendor_spend_map[o.vendor_id]["total_spend"] + o.total_amount, 2
        )

    monthly_labels = sorted(monthly_map.keys())
    monthly_values = [round(monthly_map[m], 2) for m in monthly_labels]

    vendor_breakdown = sorted(vendor_spend_map.values(), key=lambda x: x["total_spend"], reverse=True)

    quotation_comparisons = []
    total_rfq_savings = 0.0
    for rfq in rfqs:
        quotes = Quotation.query.filter_by(request_id=rfq.id).all()
        if not quotes:
            continue
        amounts = [q.total_amount for q in quotes if q.total_amount > 0]
        highest = max(amounts, default=0.0)
        lowest = min(amounts, default=0.0)
        awarded = rfq.awarded_quotation
        chosen_amt = awarded.total_amount if awarded else lowest
        savings = max(0.0, round(highest - chosen_amt, 2))
        total_rfq_savings += savings
        quotation_comparisons.append(
            {
                "rfq": rfq,
                "quote_count": len(quotes),
                "lowest_amount": lowest,
                "highest_amount": highest,
                "awarded_vendor": awarded.vendor.business_name if awarded and awarded.vendor else "Pending",
                "awarded_amount": awarded.total_amount if awarded else 0.0,
                "savings": savings,
            }
        )

    on_time_deliveries = sum(1 for d in deliveries if d.is_on_time is True)
    delayed_deliveries = sum(1 for d in deliveries if d.is_on_time is False)
    discrepancy_deliveries = sum(1 for d in deliveries if d.has_discrepancies)
    avg_vendor_score = round(sum(r.rating for r in ratings) / len(ratings), 2) if ratings else 0.0

    return {
        "currency": currency,
        "total_spend": total_spend,
        "committed_order_count": len(committed_orders),
        "pending_orders": pending_orders,
        "pending_order_count": len(pending_orders),
        "rfq_count": len(rfqs),
        "total_rfq_savings": round(total_rfq_savings, 2),
        "monthly_labels": monthly_labels,
        "monthly_values": monthly_values,
        "vendor_breakdown": vendor_breakdown,
        "quotation_comparisons": quotation_comparisons,
        "deliveries": deliveries,
        "on_time_deliveries": on_time_deliveries,
        "delayed_deliveries": delayed_deliveries,
        "discrepancy_deliveries": discrepancy_deliveries,
        "avg_vendor_score": avg_vendor_score,
        "committed_orders": committed_orders,
    }


def _build_report_rows(report_type: str, summary: dict) -> tuple[str, list[str], list[list[str]]]:
    """Return report title, table headers, and string rows for CSV/PDF export."""
    curr = summary["currency"]
    if report_type == "vendor":
        headers = ["Vendor", "PO Count", "Total Spend", "Avg Rating"]
        rows = [
            [
                row["vendor_name"],
                str(row["order_count"]),
                format_currency(row["total_spend"], curr),
                f"{row['avg_rating']:.2f} / 5",
            ]
            for row in summary["vendor_breakdown"]
        ]
        return "Vendor Spending & Rating Report", headers, rows

    if report_type == "quotation":
        headers = ["RFQ #", "Title", "Quotes", "Lowest Bid", "Awarded Vendor", "Savings"]
        rows = [
            [
                row["rfq"].request_number,
                row["rfq"].title,
                str(row["quote_count"]),
                format_currency(row["lowest_amount"], curr),
                row["awarded_vendor"],
                format_currency(row["savings"], curr),
            ]
            for row in summary["quotation_comparisons"]
        ]
        return "Quotation Comparison & Savings Report", headers, rows

    if report_type == "delivery":
        headers = ["Delivery #", "PO #", "Vendor", "Expected Date", "Delivered Date", "Status", "Discrepancy"]
        rows = [
            [
                d.delivery_number,
                d.order.order_number if d.order else "-",
                d.vendor.business_name if d.vendor else "-",
                str(d.expected_delivery_date or "-"),
                str(d.delivery_date or "-"),
                d.status.replace("_", " ").title(),
                "Yes" if d.has_discrepancies else "No",
            ]
            for d in summary["deliveries"]
        ]
        return "Delivery & Goods Receiving Performance Report", headers, rows

    # Default: spending
    headers = ["PO #", "Order Date", "Vendor", "Status", "Total Amount"]
    rows = [
        [
            o.order_number,
            str(o.order_date),
            o.vendor.business_name if o.vendor else "-",
            o.status.replace("_", " ").title(),
            format_currency(o.total_amount, curr),
        ]
        for o in summary["committed_orders"]
    ]
    return "Procurement Spending Report", headers, rows


def export_report_csv(report_type: str, business_id: int, currency: str = "USD") -> tuple[str, str]:
    """Generate CSV export string for a procurement report and archive it in exports/reports/."""
    summary = get_procurement_reports(business_id, currency=currency)
    _, headers, rows = _build_report_rows(report_type, summary)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    csv_text = buf.getvalue()
    filename = f"vendorbridge_{report_type}_report_biz_{business_id}.csv"

    if current_app:
        export_dir = os.path.join(current_app.config["EXPORT_FOLDER"], "reports")
        os.makedirs(export_dir, exist_ok=True)
        with open(os.path.join(export_dir, filename), "w", encoding="utf-8", newline="") as fh:
            fh.write(csv_text)

    return filename, csv_text


def export_report_pdf(report_type: str, business_id: int, business_name: str, currency: str = "USD") -> tuple[str, bytes]:
    """Generate a PDF report using ReportLab and archive it in exports/reports/."""
    summary = get_procurement_reports(business_id, currency=currency)
    title, headers, rows = _build_report_rows(report_type, summary)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    espresso = colors.HexColor("#1c1917")
    terracotta = colors.HexColor("#b84a27")
    sand = colors.HexColor("#f5f1ea")
    stone_line = colors.HexColor("#d6cfc4")

    h_style = ParagraphStyle("RepTitle", parent=styles["Heading1"], textColor=espresso, fontSize=16, spaceAfter=4)
    sub_style = ParagraphStyle("RepSub", parent=styles["Normal"], textColor=terracotta, fontSize=10, spaceAfter=10)
    note_style = ParagraphStyle("RepNote", parent=styles["Normal"], textColor=espresso, fontSize=9.5, spaceAfter=8)

    elements = [
        Paragraph(f"VendorBridge &mdash; {title}", h_style),
        Paragraph(f"Organization: {business_name} &bull; Total Committed Spend: {format_currency(summary['total_spend'], currency)}", sub_style),
    ]

    table_data = [headers] + (rows if rows else [["No records available for the selected scope"] + [""] * (len(headers) - 1)])
    col_width = (182 * mm) / max(1, len(headers))
    tbl = Table(table_data, colWidths=[col_width] * len(headers))
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), espresso),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, stone_line),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, sand]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.extend([tbl, Spacer(1, 6 * mm), Paragraph("Generated cleanly by VendorBridge Procurement Analytics.", note_style)])
    doc.build(elements)

    pdf_bytes = buffer.getvalue()
    buffer.close()
    filename = f"vendorbridge_{report_type}_report_biz_{business_id}.pdf"

    if current_app:
        export_dir = os.path.join(current_app.config["EXPORT_FOLDER"], "reports")
        os.makedirs(export_dir, exist_ok=True)
        with open(os.path.join(export_dir, filename), "wb") as fh:
            fh.write(pdf_bytes)

    return filename, pdf_bytes
