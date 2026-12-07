"""Quotation request (RFQ) and vendor quotation submission service."""

from datetime import datetime, timezone

from extensions import db
from app.models.product import Product
from app.models.quotation import Quotation
from app.models.quotation_item import QuotationItem
from app.models.quotation_line import QuotationLine
from app.models.quotation_request import QuotationRequest, QuotationRequestVendor
from app.models.vendor import Vendor
from app.services.notification_service import log_activity, notify_business_team, notify_vendor
from app.utils.currency import calculate_financial_totals
from app.utils.validators import safe_float, safe_int


def _next_sequence_number(model_cls, column_name: str, prefix: str) -> str:
    """Generate a collision-free sequential reference code such as RFQ-2026-0001."""
    year = datetime.now(timezone.utc).year
    pattern = f"{prefix}-{year}-%"
    column = getattr(model_cls, column_name)
    latest = model_cls.query.filter(column.like(pattern)).order_by(model_cls.id.desc()).first()
    next_num = 1
    if latest:
        code = getattr(latest, column_name)
        try:
            next_num = int(code.rsplit("-", 1)[-1]) + 1
        except (ValueError, IndexError):
            next_num = model_cls.query.count() + 1
    candidate = f"{prefix}-{year}-{next_num:04d}"
    while model_cls.query.filter(column == candidate).first() is not None:
        next_num += 1
        candidate = f"{prefix}-{year}-{next_num:04d}"
    return candidate


def generate_rfq_number() -> str:
    """Generate unique RFQ code."""
    return _next_sequence_number(QuotationRequest, "request_number", "RFQ")


def generate_quotation_number() -> str:
    """Generate unique vendor quotation code."""
    return _next_sequence_number(Quotation, "quotation_number", "QTN")


def create_quotation_request(
    business_id: int,
    created_by_id: int,
    header_data: dict,
    items_data: list[dict],
    vendor_ids: list[int],
    currency: str = "USD",
) -> QuotationRequest:
    """Create an RFQ with line items, invite selected vendors, and send alerts."""
    if not items_data:
        raise ValueError("At least one requested product or item is required.")
    if not vendor_ids:
        raise ValueError("Please invite at least one vendor to the quotation request.")

    rfq = QuotationRequest(
        business_id=business_id,
        created_by=created_by_id,
        request_number=generate_rfq_number(),
        title=header_data["title"].strip(),
        description=(header_data.get("description") or "").strip() or None,
        delivery_address=(header_data.get("delivery_address") or "").strip() or None,
        required_by_date=header_data.get("required_by_date"),
        deadline=header_data["deadline"],
        payment_terms=(header_data.get("payment_terms") or "Net 30").strip(),
        currency=currency or "USD",
        status=header_data.get("status", "open"),
    )
    db.session.add(rfq)
    db.session.flush()

    for row in items_data:
        product_id = row.get("product_id")
        product = db.session.get(Product, int(product_id)) if product_id else None
        item_name = (row.get("item_name") or (product.name if product else "")).strip()
        if not item_name:
            continue
        qty = safe_float(row.get("quantity"), default=1.0, minimum=0.01)
        uom = (row.get("unit_of_measure") or (product.unit_of_measure if product else "pcs")).strip()
        target_price = row.get("target_unit_price")
        parsed_target = safe_float(target_price, default=0.0, minimum=0.0) if target_price not in (None, "") else None
        rfq_item = QuotationItem(
            request_id=rfq.id,
            product_id=product.id if product else None,
            item_name=item_name,
            description=(row.get("description") or (product.description if product else "") or "").strip() or None,
            quantity=qty,
            unit_of_measure=uom,
            target_unit_price=parsed_target,
        )
        db.session.add(rfq_item)

    unique_vendor_ids = sorted({int(vid) for vid in vendor_ids if vid})
    for vid in unique_vendor_ids:
        vendor = db.session.get(Vendor, vid)
        if not vendor:
            continue
        invite = QuotationRequestVendor(
            request_id=rfq.id,
            vendor_id=vendor.id,
            response_status="invited",
        )
        db.session.add(invite)
        notify_vendor(
            vendor,
            title=f"New RFQ Invitation: {rfq.request_number}",
            message=f"You have been invited to quote on '{rfq.title}' (deadline {rfq.deadline}).",
            category="rfq",
            link_url=f"/quotations/submit/{rfq.id}",
        )

    log_activity(
        action="rfq_created",
        entity_type="quotation_request",
        entity_id=rfq.id,
        details=f"Created {rfq.request_number} inviting {len(unique_vendor_ids)} vendor(s)",
        user_id=created_by_id,
        business_id=business_id,
    )
    db.session.commit()
    return rfq


def submit_vendor_quotation(
    rfq: QuotationRequest,
    vendor: Vendor,
    line_prices: dict[int, dict],
    tax_rate: float = 0.0,
    discount_amount: float = 0.0,
    shipping_cost: float = 0.0,
    delivery_days: int = 7,
    valid_until=None,
    payment_terms: str | None = None,
    notes: str | None = None,
    attachment_path: str | None = None,
) -> Quotation:
    """Create or update a vendor's quotation strictly for an invited RFQ."""
    if not rfq.is_vendor_invited(vendor.id):
        raise PermissionError("Vendor was not invited to this quotation request.")
    if rfq.status in ("closed", "awarded", "cancelled"):
        raise ValueError("This quotation request is no longer accepting submissions.")

    existing = Quotation.query.filter_by(request_id=rfq.id, vendor_id=vendor.id).first()
    if existing:
        quotation = existing
        QuotationLine.query.filter_by(quotation_id=quotation.id).delete()
    else:
        quotation = Quotation(
            request_id=rfq.id,
            business_id=rfq.business_id,
            vendor_id=vendor.id,
            quotation_number=generate_quotation_number(),
        )
        db.session.add(quotation)
        db.session.flush()

    subtotal = 0.0
    for req_item in rfq.items:
        payload = line_prices.get(req_item.id, {})
        unit_price = safe_float(payload.get("unit_price"), default=0.0, minimum=0.0)
        line_total = round(unit_price * req_item.quantity, 2)
        subtotal += line_total
        line_lead = payload.get("lead_time_days")
        parsed_lead = safe_int(line_lead, default=delivery_days, minimum=1) if line_lead not in (None, "") else None
        q_line = QuotationLine(
            quotation_id=quotation.id,
            request_item_id=req_item.id,
            product_id=req_item.product_id,
            item_name=req_item.item_name,
            quantity=req_item.quantity,
            unit_price=unit_price,
            line_total=line_total,
            lead_time_days=parsed_lead,
            remarks=(payload.get("remarks") or "").strip() or None,
        )
        db.session.add(q_line)

    totals = calculate_financial_totals(
        subtotal=subtotal,
        tax_rate=safe_float(tax_rate, default=0.0, minimum=0.0),
        discount_amount=safe_float(discount_amount, default=0.0, minimum=0.0),
        shipping_cost=safe_float(shipping_cost, default=0.0, minimum=0.0),
    )

    quotation.subtotal = totals["subtotal"]
    quotation.tax_rate = totals["tax_rate"]
    quotation.tax_amount = totals["tax_amount"]
    quotation.discount_amount = totals["discount_amount"]
    quotation.shipping_cost = totals["shipping_cost"]
    quotation.total_amount = totals["total_amount"]
    quotation.delivery_days = safe_int(delivery_days, default=7, minimum=1)
    quotation.valid_until = valid_until
    quotation.payment_terms = (payment_terms or rfq.payment_terms or "Net 30").strip()
    quotation.notes = (notes or "").strip() or None
    if attachment_path:
        quotation.attachment_path = attachment_path
    quotation.status = "submitted"

    invite = QuotationRequestVendor.query.filter_by(request_id=rfq.id, vendor_id=vendor.id).first()
    if invite:
        invite.response_status = "quoted"
        invite.responded_at = datetime.now(timezone.utc).replace(tzinfo=None)

    notify_business_team(
        rfq.business_id,
        title=f"Quotation Received: {quotation.quotation_number}",
        message=f"{vendor.business_name} submitted a quotation for {rfq.request_number} totaling {rfq.currency} {quotation.total_amount:,.2f}.",
        category="quotation",
        link_url=f"/quotations/compare/{rfq.id}",
    )
    log_activity(
        action="quotation_submitted",
        entity_type="quotation",
        entity_id=quotation.id,
        details=f"{vendor.business_name} submitted {quotation.quotation_number} for {rfq.request_number}",
        user_id=vendor.user_id,
        business_id=rfq.business_id,
    )
    db.session.commit()
    return quotation


def close_quotation_request(rfq: QuotationRequest, user_id: int) -> QuotationRequest:
    """Close an open RFQ so no further bids are accepted."""
    if rfq.status == "awarded":
        return rfq
    rfq.status = "closed"
    log_activity(
        action="rfq_closed",
        entity_type="quotation_request",
        entity_id=rfq.id,
        details=f"Closed {rfq.request_number}",
        user_id=user_id,
        business_id=rfq.business_id,
    )
    db.session.commit()
    return rfq
