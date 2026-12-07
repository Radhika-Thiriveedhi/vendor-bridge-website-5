/* VendorBridge — Side-by-Side Quotation Comparison Matrix Interactions */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    const selectBtns = document.querySelectorAll('.select-quote-btn');
    const targetInput = document.getElementById('awardQuotationIdInput');
    const chosenLabel = document.getElementById('awardSelectedLabel');
    const awardPanel = document.getElementById('awardDecisionPanel');

    const summaryCards = document.querySelectorAll('.vb-quote-summary-card');
    selectBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (targetInput) targetInput.value = btn.dataset.quoteId || '';
        summaryCards.forEach(function (c) { c.classList.remove('is-selected'); });
        const parentCard = btn.closest('.vb-quote-summary-card');
        if (parentCard) parentCard.classList.add('is-selected');
        if (chosenLabel) {
          chosenLabel.textContent = (btn.dataset.quoteNumber || '') + ' — ' + (btn.dataset.vendorName || '');
        }
        if (awardPanel) {
          awardPanel.scrollIntoView({ behavior: 'smooth', block: 'center' });
          awardPanel.classList.add('border-2');
        }
      });
    });

    const chartEl = document.getElementById('comparisonTotalChart');
    if (chartEl && typeof window.VBCharts !== 'undefined') {
      const requestId = chartEl.dataset.requestId;
      if (requestId) {
        fetch('/quotations/compare/' + requestId + '/api', { headers: { 'Accept': 'application/json' } })
          .then(function (r) { return r.ok ? r.json() : null; })
          .then(function (data) {
            if (!data || !data.quotes || !data.quotes.length) return;
            window.VBCharts.renderVendorSpend(
              chartEl,
              data.quotes.map(function (q) { return q.vendor_name; }),
              data.quotes.map(function (q) { return q.total_amount; }),
              'Quoted Total'
            );
          })
          .catch(function () { if (chosenLabel && !chosenLabel.textContent) chosenLabel.textContent = 'Select a quote above'; });
      }
    }
  });
})();
