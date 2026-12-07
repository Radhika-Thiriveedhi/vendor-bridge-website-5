/* VendorBridge — Chart.js Palette & Visualization Helpers (Warm Earthy Tones) */
window.VBCharts = (function () {
  const PALETTE = [
    '#b84a27', // Terracotta
    '#1f6f54', // Forest Sage
    '#c97b1e', // Ochre Gold
    '#7c3a5a', // Warm Plum
    '#44403c', // Espresso Stone
    '#657b3c'  // Olive Moss
  ];

  function _toSafeSeries(values) {
    return (values || []).map(function (v) { const n = Number(v); return Number.isFinite(n) ? n : 0; });
  }

  /** Render monthly procurement spend trend line chart. */
  function renderSpendTrend(canvas, labels, values) {
    if (!canvas || typeof Chart === 'undefined') return;
    new Chart(canvas, {
      type: 'line',
      data: {
        labels: labels.length ? labels : ['No Data'],
        datasets: [{
          label: 'Procurement Spend',
          data: values && values.length ? _toSafeSeries(values) : [0],
          borderColor: '#b84a27',
          backgroundColor: 'rgba(184, 74, 39, 0.14)',
          borderWidth: 2.5,
          tension: 0.32,
          fill: true,
          pointBackgroundColor: '#1c1917',
          pointRadius: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true } }
      }
    });
  }

  function renderVendorSpend(canvas, labels, values, labelText) {
    if (!canvas || typeof Chart === 'undefined') return;
    new Chart(canvas, {
      type: 'bar',
      data: {
        labels: labels.length ? labels : ['No Data'],
        datasets: [{
          label: labelText || 'Spend',
          data: values && values.length ? _toSafeSeries(values) : [0],
          backgroundColor: labels.map(function (_, i) { return PALETTE[i % PALETTE.length]; }),
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true } }
      }
    });
  }

  function renderDeliveryBreakdown(canvas, onTime, delayed, issues) {
    if (!canvas || typeof Chart === 'undefined') return;
    new Chart(canvas, {
      type: 'doughnut',
      data: {
        labels: ['On-Time', 'Delayed', 'Discrepancy Reported'],
        datasets: [{
          data: _toSafeSeries([onTime, delayed, issues]),
          backgroundColor: ['#1f6f54', '#c97b1e', '#9f2d2d'],
          borderWidth: 1
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false
      }
    });
  }

  return {
    renderSpendTrend: renderSpendTrend,
    renderVendorSpend: renderVendorSpend,
    renderDeliveryBreakdown: renderDeliveryBreakdown
  };
})();
