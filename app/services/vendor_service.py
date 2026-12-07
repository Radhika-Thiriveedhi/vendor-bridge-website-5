"""Vendor management, multi-business linking, and history service."""

from sqlalchemy import or_

from extensions import db
from app.models.delivery import Delivery
from app.models.purchase_order import PurchaseOrder
from app.models.quotation import Quotation
from app.models.quotation_request import QuotationRequest, QuotationRequestVendor
from app.models.vendor import BusinessVendor, Vendor
from app.models.vendor_contact import VendorContact
from app.models.vendor_rating import VendorRating
from app.services.notification_service import log_activity


def get_vendors_for_business(
    business_id: int,
    search: str | None = None,
    status: str | None = None,
    category: str | None = None,
) -> list[dict]:
    """Return vendors accessible to the business (linked or verified platform suppliers)."""
    linked_rows = BusinessVendor.query.filter_by(business_id=business_id).all()
    link_map = {row.vendor_id: row for row in linked_rows}
    linked_ids = list(link_map.keys())

    query = Vendor.query.filter(
        or_(
            Vendor.id.in_(linked_ids) if linked_ids else False,
            Vendor.created_by_business_id == business_id,
            (Vendor.is_verified.is_(True)) & (Vendor.status == "active"),
        )
    )

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Vendor.business_name.ilike(term),
                Vendor.email.ilike(term),
                Vendor.category_focus.ilike(term),
                Vendor.city.ilike(term),
            )
        )
    if category:
        query = query.filter(Vendor.category_focus.ilike(f"%{category.strip()}%"))
    if status:
        if status == "preferred":
            pref_ids = [vid for vid, link in link_map.items() if link.is_preferred]
            query = query.filter(Vendor.id.in_(pref_ids) if pref_ids else False)
        else:
            query = query.filter(Vendor.status == status)

    vendors = query.order_by(Vendor.business_name.asc()).all()
    results = []
    for vendor in vendors:
        link = link_map.get(vendor.id)
        results.append(
            {
                "vendor": vendor,
                "link": link,
                "is_linked": link is not None,
                "is_preferred": bool(link and link.is_preferred),
                "relationship_status": link.relationship_status if link else "marketplace",
                "average_rating": vendor.average_rating,
                "rating_count": vendor.rating_count,
            }
        )
    return results


def create_vendor_for_business(
    business_id: int,
    user_id: int,
    data: dict,
    document_path: str | None = None,
    contact_data: dict | None = None,
) -> Vendor:
    """Create a vendor record and associate it with the creating business."""
    vendor = Vendor(
        created_by_business_id=business_id,
        business_name=data["business_name"].strip(),
        registration_number=(data.get("registration_number") or "").strip() or None,
        tax_id=(data.get("tax_id") or "").strip() or None,
        email=data["email"].strip().lower(),
        phone=(data.get("phone") or "").strip() or None,
        website=(data.get("website") or "").strip() or None,
        address=(data.get("address") or "").strip() or None,
        city=(data.get("city") or "").strip() or None,
        country=(data.get("country") or "India").strip(),
        category_focus=(data.get("category_focus") or "").strip() or None,
        payment_terms=(data.get("payment_terms") or "Net 30").strip(),
        lead_time_days=int(data.get("lead_time_days") or 7),
        description=(data.get("description") or "").strip() or None,
        document_path=document_path,
        status=data.get("status", "active"),
        is_verified=bool(data.get("is_verified", False)),
    )
    db.session.add(vendor)
    db.session.flush()

    link = BusinessVendor(
        business_id=business_id,
        vendor_id=vendor.id,
        relationship_status="active",
        is_preferred=bool(data.get("is_preferred", False)),
        notes=(data.get("notes") or "").strip() or None,
    )
    db.session.add(link)

    if contact_data and contact_data.get("name"):
        contact = VendorContact(
            vendor_id=vendor.id,
            name=contact_data["name"].strip(),
            designation=(contact_data.get("designation") or "Account Manager").strip(),
            email=(contact_data.get("email") or vendor.email).strip(),
            phone=(contact_data.get("phone") or vendor.phone),
            is_primary=True,
        )
        db.session.add(contact)

    log_activity(
        action="vendor_created",
        entity_type="vendor",
        entity_id=vendor.id,
        details=f"Added supplier {vendor.business_name}",
        user_id=user_id,
        business_id=business_id,
    )
    db.session.commit()
    return vendor


def ensure_business_vendor_link(business_id: int, vendor_id: int) -> BusinessVendor:
    """Link an existing platform vendor to a buyer business if not already linked."""
    link = BusinessVendor.query.filter_by(business_id=business_id, vendor_id=vendor_id).first()
    if link is None:
        link = BusinessVendor(
            business_id=business_id,
            vendor_id=vendor_id,
            relationship_status="active",
        )
        db.session.add(link)
        db.session.commit()
    return link


def get_vendor_business_history(business_id: int, vendor_id: int) -> dict:
    """Return procurement history for a vendor strictly scoped to one business."""
    rfqs = (
        QuotationRequest.query.join(QuotationRequestVendor)
        .filter(
            QuotationRequest.business_id == business_id,
            QuotationRequestVendor.vendor_id == vendor_id,
        )
        .order_by(QuotationRequest.created_at.desc())
        .all()
    )
    quotations = (
        Quotation.query.filter_by(business_id=business_id, vendor_id=vendor_id)
        .order_by(Quotation.submitted_at.desc())
        .all()
    )
    orders = (
        PurchaseOrder.query.filter_by(business_id=business_id, vendor_id=vendor_id)
        .order_by(PurchaseOrder.created_at.desc())
        .all()
    )
    deliveries = (
        Delivery.query.filter_by(business_id=business_id, vendor_id=vendor_id)
        .order_by(Delivery.created_at.desc())
        .all()
    )
    ratings = (
        VendorRating.query.filter_by(business_id=business_id, vendor_id=vendor_id)
        .order_by(VendorRating.created_at.desc())
        .all()
    )
    total_spend = round(
        sum(o.total_amount for o in orders if o.status not in ("draft", "rejected", "cancelled")),
        2,
    )
    return {
        "rfqs": rfqs,
        "quotations": quotations,
        "orders": orders,
        "deliveries": deliveries,
        "ratings": ratings,
        "total_spend": total_spend,
    }
