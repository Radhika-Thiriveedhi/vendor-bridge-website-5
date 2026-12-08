/**
 * VendorBridge — Vendor Directory Quick Filtering
 * Performs live client-side filtering across vendor cards.
 */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    const quickFilter = document.getElementById('vendorQuickFilter');
    const items = document.querySelectorAll('.vb-vendor-item');
    if (!quickFilter || !items.length) return;

    const countEl = document.getElementById('vendorFilterCount');
    quickFilter.addEventListener('input', function () {
      const q = quickFilter.value.trim().toLowerCase();
      let visible = 0;
      items.forEach(function (card) {
        const text = (card.getAttribute('data-search') || card.textContent).toLowerCase();
        const show = text.includes(q);
        card.style.display = show ? '' : 'none';
        if (show) visible += 1;
      });
      if (countEl) countEl.textContent = String(visible);
    });
  });
})();
