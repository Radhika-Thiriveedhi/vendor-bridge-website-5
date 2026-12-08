/**
 * VendorBridge — Goods Receiving Discrepancy Assistant
 * Live line-level status badges for partial, damaged, and missing quantities.
 */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('goodsReceiptForm');
    if (!form) return;

    const updateWarnings = function () {
      form.querySelectorAll('.receipt-line-row').forEach(function (row) {
        const dispatched = Math.max(0, parseFloat(row.dataset.dispatched || '0') || 0);
        const recvEl = row.querySelector('.recv-qty');
        const dmgEl = row.querySelector('.dmg-qty');
        const missEl = row.querySelector('.miss-qty');
        const badge = row.querySelector('.condition-preview');
        const recv = Math.max(0, parseFloat(recvEl ? recvEl.value : '0') || 0);
        const dmg = Math.max(0, parseFloat(dmgEl ? dmgEl.value : '0') || 0);
        const miss = Math.max(0, parseFloat(missEl ? missEl.value : '0') || 0);

        if (!badge) return;
        if (dmg > 0 || miss > 0) {
          badge.textContent = 'Issue Flagged';
          badge.className = 'vb-badge vb-badge-issue_reported condition-preview';
        } else if (recv < dispatched) {
          badge.textContent = 'Partial Receipt';
          badge.className = 'vb-badge vb-badge-partially_received condition-preview';
        } else {
          badge.textContent = 'Full & Good';
          badge.className = 'vb-badge vb-badge-received condition-preview';
        }
      });
    };

    form.addEventListener('input', updateWarnings);
    updateWarnings();
  });
})();
