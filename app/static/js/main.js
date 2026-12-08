/* VendorBridge — Core UI Interactions & Notification Polling */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    const toggleBtn = document.getElementById('sidebarToggleBtn');
    const sidebar = document.getElementById('appSidebar');
    if (toggleBtn && sidebar) {
      toggleBtn.addEventListener('click', function () {
        const isOpen = sidebar.classList.toggle('open');
        toggleBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      });
    }

    // Confirmation guard for destructive or irreversible workflow actions
    document.querySelectorAll('[data-confirm]').forEach(function (el) {
      el.addEventListener('click', function (evt) {
        const msg = el.getAttribute('data-confirm');
        if (msg && !window.confirm(msg)) {
          evt.preventDefault();
        }
      });
    });

    // Close mobile sidebar gracefully when Escape is pressed
    document.addEventListener('keydown', function (evt) {
      if (evt.key === 'Escape' && sidebar && sidebar.classList.contains('open')) {
        sidebar.classList.remove('open');
        if (toggleBtn) toggleBtn.setAttribute('aria-expanded', 'false');
      }
    });

    // Poll unread notification counter for authenticated users
    const badge = document.getElementById('unreadNotifBadge');
    if (badge) {
      const refreshCount = function () {
        fetch('/notifications/count', { headers: { 'Accept': 'application/json' } })
          .then(function (r) { return r.ok ? r.json() : null; })
          .then(function (data) {
            if (!data) return;
            const count = Number(data.unread_count || 0);
            badge.textContent = count;
            badge.style.display = count > 0 ? 'inline-flex' : 'none';
          })
          .catch(function () {});
      };
      setInterval(refreshCount, 45000);
    }
  });
})();

/** Shared tax, clamped-discount, shipping calculator & summary preview formatter. */
window.VBComputeFinancialSummary = function (form, subtotal, ids) {
  const getVal = function (name) {
    const el = form.querySelector('[name="' + name + '"]');
    return Math.max(0, parseFloat(el ? el.value : '0') || 0);
  };
  const taxRate = getVal('tax_rate');
  const discount = getVal('discount_amount');
  const shipping = getVal('shipping_cost');
  const taxable = Math.max(0, subtotal - Math.min(subtotal, discount));
  const tax = taxable * (taxRate / 100);
  const grand = taxable + tax + shipping;
  const setTxt = function (id, val) {
    const el = document.getElementById(id);
    if (el) el.textContent = (Number.isFinite(val) ? val : 0).toFixed(2);
  };
  setTxt(ids.subtotal, subtotal);
  setTxt(ids.tax, tax);
  setTxt(ids.grand, grand);
};
