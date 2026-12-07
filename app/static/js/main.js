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
