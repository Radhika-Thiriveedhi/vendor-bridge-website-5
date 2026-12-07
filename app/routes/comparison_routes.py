"""Side-by-side quotation comparison matrix and award decision routes."""

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user

from extensions import db
from app.forms.quotation_forms import AwardQuotationForm
from app.models.quotation import Quotation
from app.models.quotation_request import QuotationRequest
from app.services.comparison_service import build_comparison_matrix, select_winning_quotation
from app.utils.decorators import procurement_team_required
from app.utils.permissions import ensure_business_record_access

bp = Blueprint("comparison", __name__, url_prefix="/quotations")


@bp.route("/compare/<int:request_id>")
@procurement_team_required
def compare_quotations(request_id):
    """Render side-by-side quotation comparison matrix with eligibility & savings metrics."""
    rfq = db.session.get(QuotationRequest, request_id)
    if not rfq:
        abort(404)
    ensure_business_record_access(rfq.business_id)
    matrix = build_comparison_matrix(rfq)
    award_form = AwardQuotationForm()
    return render_template(
        "quotations/compare_quotations.html",
        rfq=rfq,
        matrix=matrix,
        award_form=award_form,
    )


@bp.route("/compare/<int:request_id>/award", methods=["POST"])
@procurement_team_required
def award_quotation(request_id):
    """Select the winning quotation and record decision notes for the RFQ."""
    rfq = db.session.get(QuotationRequest, request_id)
    if not rfq:
        abort(404)
    ensure_business_record_access(rfq.business_id)

    quotation_id = request.form.get("quotation_id", type=int)
    decision_notes = request.form.get("decision_notes", "")
    quotation = db.session.get(Quotation, quotation_id) if quotation_id else None
    if not quotation or quotation.request_id != rfq.id:
        flash("Please choose a valid quotation for this RFQ.", "danger")
        return redirect(url_for("comparison.compare_quotations", request_id=rfq.id))

    select_winning_quotation(rfq, quotation, current_user.id, decision_notes=decision_notes)
    flash(
        f"Awarded {rfq.request_number} to {quotation.vendor.business_name} ({quotation.quotation_number}).",
        "success",
    )
    return redirect(url_for("comparison.compare_quotations", request_id=rfq.id))


@bp.route("/compare/<int:request_id>/api")
@procurement_team_required
def comparison_api(request_id):
    """Provide structured comparison metrics JSON for charts and interactive sorting."""
    rfq = db.session.get(QuotationRequest, request_id)
    if not rfq:
        abort(404)
    ensure_business_record_access(rfq.business_id)
    matrix = build_comparison_matrix(rfq)
    return jsonify(
        {
            "request_number": rfq.request_number,
            "lowest_quotation_id": matrix["lowest_quotation"].id if matrix["lowest_quotation"] else None,
            "savings_vs_highest": matrix["savings_vs_highest"],
            "quotes": [
                {
                    "id": e["quotation"].id,
                    "quotation_number": e["quotation"].quotation_number,
                    "vendor_name": e["vendor"].business_name,
                    "total_amount": e["quotation"].total_amount,
                    "delivery_days": e["quotation"].delivery_days,
                    "value_score": e["value_score"],
                    "is_eligible": e["is_eligible"],
                    "is_lowest": e["is_lowest"],
                    "is_best_value": e["is_best_value"],
                }
                for e in matrix["entries"]
            ],
        }
    )
