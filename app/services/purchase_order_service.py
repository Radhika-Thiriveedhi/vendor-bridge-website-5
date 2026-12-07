"""Purchase Order creation, approval workflow, quotation conversion, and PDF generation."""

from datetime import date, timedelta
import io
import os
from flask import current_app
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from extensions import db
from app.models.product import Product
from app.models.purchase_order import PurchaseOrder
from app.models.purchase_order_item import PurchaseOrderItem
from app.models.quotation import Quotation
from app.services.notification_service import log_activity, notify_business_team, notify_vendor
from app.services.quotation_service import _next_sequence_number
from app.utils.currency import calculate_financial_totals, format_currency
from app.utils.validators import safe_float


def generate_order_number() -> str:
    """Generate unique Purchase Order number such as PO-2026-0001."""
    return _next_sequence_number(PurchaseOrder, "order_number", "PO")


def create_purchase_order(
    business_id: int,
    created_by_user,
    vendor_id: int,
    items_data: list[dict],
    header_data: dict,
    quotation: Quotation | None = None,
) -> PurchaseOrder:
    """Create a new Purchase Order with server-verified financial totals."""
    if not items_data:
        raise ValueError("A purchase order must contain at least one line item.")

    initial_status = header_data.get("status") or (
        "approved" if created_by_user.role == "business_owner" and header_data.get("auto_approve") else "pending_approval"
    )
    if initial_status not in ("draft", "pending_approval", "approved"):
        initial_status = "pending_approval"

    po = PurchaseOrder(
        business_id=business_id,
        vendor_id=vendor_id,
        quotation_id=quotation.id if quotation else None,
        created_by=created_by_user.id,
        approved_by=created_by_user.id if initial_status == "approved" else None,
        order_number=generate_order_number(),
        title=(header_data.get("title") or f"Procurement Order").strip(),
        order_date=header_data.get("order_date") or date.today(),
        expected_delivery_date=header_data.get("expected_delivery_date"),
        shipping_address=(header_data.get("shipping_address") or "").strip() or None,
        payment_terms=(header_data.get("payment_terms") or "Net 30").strip(),
        currency=(header_data.get("currency") or "USD").strip(),
        status=initial_status,
        notes=(header_data.get("notes") or "").strip() or None,
    )
    db.session.add(po)
    db.session.flush()

    subtotal = 0.0
    for row in items_data:
        product_id = row.get("product_id")
        product = db.session.get(Product, int(product_id)) if product_id else None
        item_name = (row.get("item_name") or (product.name if product else "")).strip()
        if not item_name:
            continue
        qty = safe_float(row.get("quantity"), default=1.0, minimum=0.01)
        unit_price = safe_float(row.get("unit_price"), default=0.0, minimum=0.0)
        line_total = round(qty * unit_price, 2)
        subtotal += line_total
        po_item = PurchaseOrderItem(
            order_id=po.id,
            product_id=product.id if product else None,
            item_name=item_name,
            sku=(row.get("sku") or (product.sku if product else "") or "").strip() or None,
            unit_of_measure=(row.get("unit_of_measure") or (product.unit_of_measure if product else "pcs")).strip(),
            quantity=qty,
            unit_price=unit_price,
            tax_percent=safe_float(row.get("tax_percent"), default=0.0, minimum=0.0),
            line_total=line_total,
        )
        db.session.add(po_item)

    totals = calculate_financial_totals(
        subtotal=subtotal,
        tax_rate=safe_float(header_data.get("tax_rate"), default=0.0, minimum=0.0),
        discount_amount=safe_float(header_data.get("discount_amount"), default=0.0, minimum=0.0),
        shipping_cost=safe_float(header_data.get("shipping_cost"), default=0.0, minimum=0.0),
    )
    po.subtotal = totals["subtotal"]
    po.tax_rate = totals["tax_rate"]
    po.tax_amount = totals["tax_amount"]
    po.discount_amount = totals["discount_amount"]
    po.shipping_cost = totals["shipping_cost"]
    po.total_amount = totals["total_amount"]

    if po.status == "pending_approval":
        notify_business_team(
            business_id,
            title=f"PO Awaiting Approval: {po.order_number}",
            message=f"{po.order_number} ({po.currency} {po.total_amount:,.2f}) was created and awaits owner approval.",
            category="purchase_order",
            link_url=f"/purchase-orders/{po.id}",
            exclude_user_id=created_by_user.id,
        )

    log_activity(
        action="purchase_order_created",
        entity_type="purchase_order",
        entity_id=po.id,
        details=f"Created {po.order_number} ({po.status}) for {po.currency} {po.total_amount:,.2f}",
        user_id=created_by_user.id,
        business_id=business_id,
    )
    db.session.commit()
    return po


def create_po_from_quotation(quotation: Quotation, actor_user) -> PurchaseOrder:
    """Convert an awarded/selected quotation directly into a Purchase Order."""
    existing = PurchaseOrder.query.filter_by(quotation_id=quotation.id).first()
    if existing:
        return existing

    rfq = quotation.request
    items_data = []
    for q_line in quotation.lines:
        items_data.append(
            {
                "product_id": q_line.product_id,
                "item_name": q_line.item_name,
                "sku": q_line.product.sku if q_line.product else None,
                "unit_of_measure": q_line.request_item.unit_of_measure if q_line.request_item else "pcs",
                "quantity": q_line.quantity,
                "unit_price": q_line.unit_price,
            }
        )

    expected_date = date.today() + timedelta(days=max(1, quotation.delivery_days or 7))
    header_data = {
        "title": f"{rfq.title} (from {quotation.quotation_number})",
        "order_date": date.today(),
        "expected_delivery_date": expected_date,
        "shipping_address": rfq.delivery_address or quotation.business.address,
        "payment_terms": quotation.payment_terms or rfq.payment_terms or "Net 30",
        "currency": rfq.currency or quotation.business.currency or "USD",
        "tax_rate": quotation.tax_rate,
        "discount_amount": quotation.discount_amount,
        "shipping_cost": quotation.shipping_cost,
        "status": "approved" if actor_user.role == "business_owner" else "pending_approval",
        "notes": f"Generated from RFQ {rfq.request_number} / Quotation {quotation.quotation_number}.",
    }
    return create_purchase_order(
        business_id=quotation.business_id,
        created_by_user=actor_user,
        vendor_id=quotation.vendor_id,
        items_data=items_data,
        header_data=header_data,
        quotation=quotation,
    )


def update_purchase_order(po: PurchaseOrder, items_data: list[dict], header_data: dict, actor_user) -> PurchaseOrder:
    """Update editable PO fields and line items while preserving server-side totals."""
    if po.status not in ("draft", "pending_approval", "rejected"):
        raise ValueError("Only draft, pending, or rejected purchase orders can be edited.")

    po.title = header_data.get("title", po.title).strip()
    po.expected_delivery_date = header_data.get("expected_delivery_date", po.expected_delivery_date)
    po.shipping_address = (header_data.get("shipping_address") or "").strip() or po.shipping_address
    po.payment_terms = (header_data.get("payment_terms") or po.payment_terms).strip()
    po.notes = (header_data.get("notes") or "").strip() or None

    po.items.clear()
    db.session.flush()
    subtotal = 0.0
    for row in items_data:
        item_name = (row.get("item_name") or "").strip()
        if not item_name:
            continue
        qty = safe_float(row.get("quantity"), default=1.0, minimum=0.01)
        unit_price = safe_float(row.get("unit_price"), default=0.0, minimum=0.0)
        line_total = round(qty * unit_price, 2)
        subtotal += line_total
        db.session.add(
            PurchaseOrderItem(
                order_id=po.id,
                product_id=row.get("product_id"),
                item_name=item_name,
                sku=(row.get("sku") or "").strip() or None,
                unit_of_measure=(row.get("unit_of_measure") or "pcs").strip(),
                quantity=qty,
                unit_price=unit_price,
                line_total=line_total,
            )
        )

    totals = calculate_financial_totals(
        subtotal=subtotal,
        tax_rate=safe_float(header_data.get("tax_rate"), default=po.tax_rate, minimum=0.0),
        discount_amount=safe_float(header_data.get("discount_amount"), default=po.discount_amount, minimum=0.0),
        shipping_cost=safe_float(header_data.get("shipping_cost"), default=po.shipping_cost, minimum=0.0),
    )
    po.subtotal = totals["subtotal"]
    po.tax_rate = totals["tax_rate"]
    po.tax_amount = totals["tax_amount"]
    po.discount_amount = totals["discount_amount"]
    po.shipping_cost = totals["shipping_cost"]
    po.total_amount = totals["total_amount"]

    if header_data.get("resubmit"):
        po.status = "pending_approval"

    log_activity(
        action="purchase_order_updated",
        entity_type="purchase_order",
        entity_id=po.id,
        details=f"Updated {po.order_number}",
        user_id=actor_user.id,
        business_id=po.business_id,
    )
    db.session.commit()
    return po


PO_ALLOWED_TRANSITIONS = {
    "draft": {"pending_approval", "approved", "cancelled"},
    "pending_approval": {"approved", "rejected", "cancelled"},
    "approved": {"sent", "cancelled"},
    "rejected": {"pending_approval", "cancelled"},
    "sent": {"partially_received", "received", "closed", "cancelled"},
    "partially_received": {"received", "closed"},
    "received": {"closed"},
}


def is_valid_po_transition(current_status: str, target_status: str) -> bool:
    """Return True if a Purchase Order can legally transition to target_status."""
    return target_status in PO_ALLOWED_TRANSITIONS.get(current_status, set())


def transition_purchase_order_status(po: PurchaseOrder, target_status: str, actor_user, notes: str | None = None) -> PurchaseOrder:
    """Apply validated PO workflow state transitions and emit notifications."""
    if not is_valid_po_transition(po.status, target_status):
        raise ValueError(f"Cannot transition order from '{po.status}' to '{target_status}'.")

    po.status = target_status
    if notes:
        po.approval_notes = notes.strip()

    if target_status == "approved":
        po.approved_by = actor_user.id
        notify_business_team(
            po.business_id,
            title=f"PO Approved: {po.order_number}",
            message=f"{po.order_number} was approved by {actor_user.name} and is ready to dispatch to {po.vendor.business_name}.",
            category="purchase_order",
            link_url=f"/purchase-orders/{po.id}",
            exclude_user_id=actor_user.id,
        )
        notify_vendor(
            po.vendor,
            title=f"Approved Purchase Order: {po.order_number}",
            message=f"{po.business.business_name} approved PO {po.order_number} ({po.currency} {po.total_amount:,.2f}).",
            category="purchase_order",
            link_url=f"/purchase-orders/{po.id}",
        )
    elif target_status == "sent":
        notify_vendor(
            po.vendor,
            title=f"New Purchase Order Issued: {po.order_number}",
            message=f"{po.business.business_name} issued PO {po.order_number}. Please schedule dispatch.",
            category="purchase_order",
            link_url=f"/purchase-orders/{po.id}",
        )
    elif target_status == "rejected":
        notify_business_team(
            po.business_id,
            title=f"PO Rejected: {po.order_number}",
            message=f"{po.order_number} was rejected. Reason: {po.approval_notes or 'Review commercial terms.'}",
            category="purchase_order",
            link_url=f"/purchase-orders/{po.id}",
            exclude_user_id=actor_user.id,
        )

    log_activity(
        action=f"purchase_order_{target_status}",
        entity_type="purchase_order",
        entity_id=po.id,
        details=f"PO {po.order_number} transitioned to {target_status}",
        user_id=actor_user.id,
        business_id=po.business_id,
    )
    db.session.commit()
    return po


def generate_purchase_order_pdf(po: PurchaseOrder, archive: bool = True) -> bytes:
    """Build a crisp printable PDF for a Purchase Order using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    espresso = colors.HexColor("#1c1917")
    terracotta = colors.HexColor("#b84a27")
    sand = colors.HexColor("#f5f1ea")
    stone_line = colors.HexColor("#d6cfc4")

    title_style = ParagraphStyle("POTitle", parent=styles["Heading1"], textColor=espresso, fontSize=18, spaceAfter=4)
    sub_style = ParagraphStyle("POSub", parent=styles["Normal"], textColor=terracotta, fontSize=10, spaceAfter=12)
    normal = ParagraphStyle("PONorm", parent=styles["Normal"], textColor=espresso, fontSize=9.5, leading=13)

    elements = [
        Paragraph(f"PURCHASE ORDER &mdash; {po.order_number}", title_style),
        Paragraph(f"Issued by {po.business.business_name} &bull; Status: {po.status.replace('_', ' ').title()}", sub_style),
    ]

    meta_data = [
        [
            Paragraph(
                f"<b>Buyer Organization</b><br/>{po.business.business_name}<br/>"
                f"{po.business.address or ''}<br/>{po.business.email}",
                normal,
            ),
            Paragraph(
                f"<b>Vendor / Supplier</b><br/>{po.vendor.business_name}<br/>"
                f"{po.vendor.address or ''}<br/>{po.vendor.email}",
                normal,
            ),
            Paragraph(
                f"<b>Order Metadata</b><br/>Order Date: {po.order_date}<br/>"
                f"Expected Delivery: {po.expected_delivery_date or 'TBD'}<br/>"
                f"Payment Terms: {po.payment_terms or 'Net 30'}",
                normal,
            ),
        ]
    ]
    meta_table = Table(meta_data, colWidths=[60 * mm, 60 * mm, 58 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), sand),
                ("BOX", (0, 0), (-1, -1), 0.6, stone_line),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.extend([meta_table, Spacer(1, 10 * mm)])

    line_rows = [["#", "Item Description", "UOM", "Qty", "Unit Price", "Line Total"]]
    for idx, item in enumerate(po.items, start=1):
        line_rows.append(
            [
                str(idx),
                item.item_name,
                item.unit_of_measure,
                f"{item.quantity:g}",
                format_currency(item.unit_price, po.currency),
                format_currency(item.line_total, po.currency),
            ]
        )

    item_table = Table(line_rows, colWidths=[10 * mm, 76 * mm, 18 * mm, 18 * mm, 28 * mm, 28 * mm])
    item_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), espresso),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.5, stone_line),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, sand]),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.extend([item_table, Spacer(1, 6 * mm)])

    summary_rows = [
        ["Subtotal", format_currency(po.subtotal, po.currency)],
        [f"Discount", f"-{format_currency(po.discount_amount, po.currency)}"],
        [f"Tax ({po.tax_rate:g}%)", format_currency(po.tax_amount, po.currency)],
        ["Shipping", format_currency(po.shipping_cost, po.currency)],
        ["Grand Total", format_currency(po.total_amount, po.currency)],
    ]
    summary_table = Table(summary_rows, colWidths=[42 * mm, 36 * mm], hAlign="RIGHT")
    summary_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), terracotta),
                ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, stone_line),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(summary_table)

    if po.notes:
        elements.extend([Spacer(1, 8 * mm), Paragraph(f"<b>Order Notes:</b> {po.notes}", normal)])

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    if archive and current_app:
        export_dir = os.path.join(current_app.config["EXPORT_FOLDER"], "purchase_orders")
        os.makedirs(export_dir, exist_ok=True)
        with open(os.path.join(export_dir, f"{po.order_number}.pdf"), "wb") as fh:
            fh.write(pdf_bytes)

    return pdf_bytes
