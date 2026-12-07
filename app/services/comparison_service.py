"""Side-by-side quotation comparison, eligibility check, and award selection service."""

from datetime import date

from extensions import db
from app.models.quotation import Quotation
from app.models.quotation_request import QuotationRequest
from app.services.notification_service import log_activity, notify_vendor


def build_comparison_matrix(rfq: QuotationRequest) -> dict:
    """Analyze all quotations for an RFQ, highlight lowest eligible bid, and score options."""
    quotations = (
        Quotation.query.filter_by(request_id=rfq.id)
        .filter(Quotation.status != "withdrawn")
        .order_by(Quotation.total_amount.asc(), Quotation.delivery_days.asc())
        .all()
    )

    today = date.today()
    expected_item_ids = {item.id for item in rfq.items}

    eligible_quotes = []
    evaluated_quotes = []

    for quote in quotations:
        line_by_item = {line.request_item_id: line for line in quote.lines if line.request_item_id}
        covers_all_items = expected_item_ids.issubset(set(line_by_item.keys())) and all(
            line_by_item[iid].unit_price > 0 for iid in expected_item_ids
        )
        not_expired = quote.valid_until is None or quote.valid_until >= today
        not_rejected = quote.status != "rejected"
        is_eligible = bool(covers_all_items and not_expired and not_rejected and quote.total_amount > 0)

        ineligible_reasons = []
        if not covers_all_items:
            ineligible_reasons.append("Incomplete or zero-priced line items")
        if not not_expired:
            ineligible_reasons.append(f"Expired on {quote.valid_until}")
        if not not_rejected:
            ineligible_reasons.append("Marked rejected")

        if is_eligible:
            eligible_quotes.append(quote)

        evaluated_quotes.append(
            {
                "quotation": quote,
                "vendor": quote.vendor,
                "line_by_item": line_by_item,
                "is_eligible": is_eligible,
                "ineligible_reasons": ineligible_reasons,
                "vendor_rating": quote.vendor.average_rating if quote.vendor else 0.0,
                "is_lowest": False,
                "is_fastest": False,
                "is_best_value": False,
                "value_score": 0.0,
                "delta_vs_lowest": 0.0,
                "delta_percent": 0.0,
            }
        )

    lowest_quote = min(eligible_quotes, key=lambda q: (q.total_amount, q.delivery_days)) if eligible_quotes else None
    fastest_days = min((q.delivery_days for q in eligible_quotes), default=None)
    highest_total = max((q.total_amount for q in eligible_quotes), default=0.0)
    avg_total = (
        round(sum(q.total_amount for q in eligible_quotes) / len(eligible_quotes), 2)
        if eligible_quotes
        else 0.0
    )

    best_value_entry = None
    for entry in evaluated_quotes:
        q = entry["quotation"]
        if lowest_quote and lowest_quote.total_amount > 0:
            entry["delta_vs_lowest"] = round(q.total_amount - lowest_quote.total_amount, 2)
            entry["delta_percent"] = round((entry["delta_vs_lowest"] / lowest_quote.total_amount) * 100.0, 1)

        if entry["is_eligible"] and lowest_quote and fastest_days:
            price_score = min(1.0, lowest_quote.total_amount / max(q.total_amount, 0.01)) * 55.0
            speed_score = min(1.0, fastest_days / max(q.delivery_days, 1)) * 25.0
            rating_base = entry["vendor_rating"] if entry["vendor_rating"] > 0 else 3.2
            rating_score = min(1.0, rating_base / 5.0) * 20.0
            entry["value_score"] = round(price_score + speed_score + rating_score, 1)

            if q.id == lowest_quote.id:
                entry["is_lowest"] = True
            if q.delivery_days == fastest_days:
                entry["is_fastest"] = True
            if best_value_entry is None or entry["value_score"] > best_value_entry["value_score"]:
                best_value_entry = entry

    if best_value_entry is not None:
        best_value_entry["is_best_value"] = True

    item_rows = []
    for req_item in rfq.items:
        unit_prices = []
        for entry in evaluated_quotes:
            line = entry["line_by_item"].get(req_item.id)
            if line and line.unit_price > 0 and entry["is_eligible"]:
                unit_prices.append(line.unit_price)
        min_unit = min(unit_prices) if unit_prices else None
        cells = []
        for entry in evaluated_quotes:
            line = entry["line_by_item"].get(req_item.id)
            is_best_cell = bool(line and min_unit is not None and abs(line.unit_price - min_unit) < 1e-6)
            cells.append({"quotation_id": entry["quotation"].id, "line": line, "is_lowest_unit": is_best_cell})
        item_rows.append({"request_item": req_item, "lowest_unit_price": min_unit, "cells": cells})

    savings_vs_highest = round(highest_total - lowest_quote.total_amount, 2) if lowest_quote else 0.0
    savings_vs_average = round(avg_total - lowest_quote.total_amount, 2) if lowest_quote else 0.0

    return {
        "rfq": rfq,
        "entries": evaluated_quotes,
        "item_rows": item_rows,
        "lowest_quotation": lowest_quote,
        "best_value_quotation": best_value_entry["quotation"] if best_value_entry else None,
        "eligible_count": len(eligible_quotes),
        "total_quotes": len(evaluated_quotes),
        "average_total": avg_total,
        "highest_total": highest_total,
        "savings_vs_highest": max(0.0, savings_vs_highest),
        "savings_vs_average": max(0.0, savings_vs_average),
    }


def select_winning_quotation(
    rfq: QuotationRequest,
    quotation: Quotation,
    actor_user_id: int,
    decision_notes: str | None = None,
) -> Quotation:
    """Award an RFQ to the selected quotation, update competing bids, and notify vendors."""
    if quotation.request_id != rfq.id:
        raise ValueError("Selected quotation does not belong to this RFQ.")

    clean_note = (decision_notes or "Selected following side-by-side commercial and delivery comparison.").strip()

    for other in rfq.quotations.all():
        if other.id == quotation.id:
            other.status = "selected"
            other.decision_notes = clean_note
        elif other.status not in ("withdrawn",):
            other.status = "rejected"
            other.decision_notes = "Another vendor bid was selected for this RFQ."
            notify_vendor(
                other.vendor,
                title=f"RFQ Decision Update: {rfq.request_number}",
                message=f"Thank you for submitting {other.quotation_number}. {rfq.request_number} has been awarded to another supplier.",
                category="quotation",
                link_url=f"/quotations/{other.id}",
            )

    rfq.status = "awarded"
    rfq.awarded_quotation_id = quotation.id

    notify_vendor(
        quotation.vendor,
        title=f"Quotation Awarded: {quotation.quotation_number}",
        message=f"Congratulations! Your quotation {quotation.quotation_number} was selected for {rfq.request_number}.",
        category="quotation",
        link_url=f"/quotations/{quotation.id}",
    )
    log_activity(
        action="quotation_awarded",
        entity_type="quotation",
        entity_id=quotation.id,
        details=f"Awarded {rfq.request_number} to {quotation.vendor.business_name} ({quotation.quotation_number})",
        user_id=actor_user_id,
        business_id=rfq.business_id,
    )
    db.session.commit()
    return quotation
