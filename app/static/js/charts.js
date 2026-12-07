/* VendorBridge — Chart.js Palette & Visualization Helpers (Warm Earthy Tones) */
window.VBCharts = (function () {
  const PALETTE = ['#b84a27', '#1f6f54', '#c97b1e', '#7c3a5a', '#44403c', '#657b3c'];

  function _toSafeSeries(values) {
    return (values || []).map(function (v) { const n = Number(v); return Number.isFinite(n) ? n : 0; });
  }

  function _renderAxisChart(canvas, chartType, labels, datasetConfig) {
    if (!canvas || typeof Chart === 'undefined') return;
    new Chart(canvas, {
      type: chartType,
      data: { labels: labels.length ? labels : ['No Data'], datasets: [datasetConfig] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true } }
      }
    });
  }

  /** Render monthly procurement spend trend line chart. */
  function renderSpendTrend(canvas, labels, values) {
    _renderAxisChart(canvas, 'line', labels, {
      label: 'Procurement Spend',
      data: values && values.length ? _toSafeSeries(values) : [0],
      borderColor: '#b84a27',
      backgroundColor: 'rgba(184, 74, 39, 0.14)',
      borderWidth: 2.5,
      tension: 0.32,
      fill: true,
      pointBackgroundColor: '#1c1917',
      pointRadius: 4
    });
  }

  function renderVendorSpend(canvas, labels, values, labelText) {
    _renderAxisChart(canvas, 'bar', labels, {
      label: labelText || 'Spend',
      data: values && values.length ? _toSafeSeries(values) : [0],
      backgroundColor: labels.map(function (_, i) { return PALETTE[i % PALETTE.length]; }),
      borderRadius: 6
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
      options: { responsive: true, maintainAspectRatio: false }
    });
  }

  return {
    renderSpendTrend: renderSpendTrend,
    renderVendorSpend: renderVendorSpend,
    renderDeliveryBreakdown: renderDeliveryBreakdown
  };
})();
