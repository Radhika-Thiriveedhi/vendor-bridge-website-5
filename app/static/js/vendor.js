/**
 * VendorBridge — Vendor Directory Quick Filtering
 * Performs live client-side filtering across vendor cards.
 */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    const quickFilter = document.getElementById('vendorQuickFilter');
    const items = document.querySelectorAll('.vb-vendor-item');
    if (!quickFilter || !items.length) return;

    quickFilter.addEventListener('input', function () {
      const q = quickFilter.value.trim().toLowerCase();
      items.forEach(function (card) {
        const text = (card.getAttribute('data-search') || card.textContent).toLowerCase();
        card.style.display = text.includes(q) ? '' : 'none';
      });
    });
  });
})();
