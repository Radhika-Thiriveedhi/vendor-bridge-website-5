"""Procurement analytics, report views, JSON summaries, and CSV/PDF export routes."""

from flask import Blueprint, Response, abort, jsonify, render_template

from app.services.report_service import export_report_csv, export_report_pdf, get_procurement_reports
from app.utils.decorators import procurement_team_required
from app.utils.permissions import get_current_business

bp = Blueprint("reports", __name__, url_prefix="/reports")


@bp.route("/")
@procurement_team_required
def dashboard():
    """Reports & analytics hub scoped to the authenticated business."""
    business = get_current_business()
    summary = get_procurement_reports(business.id, currency=business.currency)
    return render_template("reports/reports_dashboard.html", business=business, summary=summary)


@bp.route("/spending")
@procurement_team_required
def spending_report():
    """Monthly and total procurement spending breakdown."""
    business = get_current_business()
    summary = get_procurement_reports(business.id, currency=business.currency)
    return render_template("reports/spending_report.html", business=business, summary=summary)


@bp.route("/vendors")
@procurement_team_required
def vendor_report():
    """Vendor-wise spending and performance summary report."""
    business = get_current_business()
    summary = get_procurement_reports(business.id, currency=business.currency)
    return render_template("reports/vendor_report.html", business=business, summary=summary)


@bp.route("/quotations")
@procurement_team_required
def quotation_report():
    """Quotation comparison and cost savings analysis report."""
    business = get_current_business()
    summary = get_procurement_reports(business.id, currency=business.currency)
    return render_template("reports/quotation_report.html", business=business, summary=summary)


@bp.route("/deliveries")
@procurement_team_required
def delivery_report():
    """On-time delivery and goods discrepancy report."""
    business = get_current_business()
    summary = get_procurement_reports(business.id, currency=business.currency)
    return render_template("reports/delivery_report.html", business=business, summary=summary)


@bp.route("/export/<string:report_type>/<string:fmt>")
@procurement_team_required
def export_report(report_type, fmt):
    """Download procurement report as CSV or PDF."""
    if report_type not in ("spending", "vendor", "quotation", "delivery"):
        abort(404)
    business = get_current_business()
    if fmt == "csv":
        filename, csv_text = export_report_csv(report_type, business.id, currency=business.currency)
        return Response(
            csv_text,
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    if fmt == "pdf":
        filename, pdf_bytes = export_report_pdf(
            report_type,
            business.id,
            business_name=business.business_name,
            currency=business.currency,
        )
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    abort(404)


@bp.route("/api/summary")
@procurement_team_required
def api_summary():
    """JSON metrics summary for Chart.js visualizations."""
    business = get_current_business()
    summary = get_procurement_reports(business.id, currency=business.currency)
    return jsonify(
        {
            "total_spend": summary["total_spend"],
            "committed_order_count": summary["committed_order_count"],
            "pending_order_count": summary["pending_order_count"],
            "total_rfq_savings": summary["total_rfq_savings"],
            "monthly_labels": summary["monthly_labels"],
            "monthly_values": summary["monthly_values"],
            "vendor_breakdown": summary["vendor_breakdown"],
            "on_time_deliveries": summary["on_time_deliveries"],
            "delayed_deliveries": summary["delayed_deliveries"],
            "discrepancy_deliveries": summary["discrepancy_deliveries"],
        }
    )
