/**
 * VendorBridge — Dashboard Chart Loader
 * Fetches role-scoped monthly spend & vendor spend analytics via JSON API.
 */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    const spendCanvas = document.getElementById('dashboardSpendChart');
    const vendorCanvas = document.getElementById('dashboardVendorChart');
    if (!spendCanvas && !vendorCanvas) return;
    if (typeof window.VBCharts === 'undefined') return;

    fetch('/dashboard/api/charts', { headers: { 'Accept': 'application/json' } })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (payload) {
        if (!payload || typeof payload !== 'object') return;
        if (spendCanvas) {
          window.VBCharts.renderSpendTrend(spendCanvas, payload.monthly_labels || [], payload.monthly_values || []);
        }
        if (vendorCanvas) {
          window.VBCharts.renderVendorSpend(vendorCanvas, payload.vendor_names || [], payload.vendor_spend || []);
        }
      })
      .catch(function () {});
  });
})();
