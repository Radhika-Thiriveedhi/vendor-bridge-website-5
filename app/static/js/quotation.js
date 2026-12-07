/**
 * VendorBridge — Dynamic RFQ Builder & Vendor Quote Total Calculator
 * Wires dynamic product row templates and vendor bid calculation.
 */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    // 1. Dynamic RFQ Line Items (create_request.html)
    const addItemBtn = document.getElementById('addRfqItemBtn');
    const itemContainer = document.getElementById('rfqItemsBody');
    const templateRow = document.getElementById('rfqItemTemplate');

    const wireProductSelect = function (row) {
      const sel = row.querySelector('.rfq-product-select');
      const nameInput = row.querySelector('.rfq-item-name');
      const uomInput = row.querySelector('.rfq-item-uom');
      const priceInput = row.querySelector('.rfq-item-target');
      if (sel) {
        sel.addEventListener('change', function () {
          const opt = sel.options[sel.selectedIndex];
          if (opt && opt.value) {
            if (nameInput && !nameInput.value.trim()) nameInput.value = opt.dataset.name || '';
            if (nameInput && opt.dataset.name) nameInput.value = opt.dataset.name;
            if (uomInput && opt.dataset.uom) uomInput.value = opt.dataset.uom;
            if (priceInput && opt.dataset.price) priceInput.value = opt.dataset.price;
          }
        });
      }
      const removeBtn = row.querySelector('.remove-row-btn');
      if (removeBtn) {
        removeBtn.addEventListener('click', function () {
          if (itemContainer.querySelectorAll('tr').length > 1) {
            row.remove();
          }
        });
      }
    };

    if (itemContainer) {
      itemContainer.querySelectorAll('tr').forEach(wireProductSelect);
    }

    if (addItemBtn && itemContainer && templateRow) {
      addItemBtn.addEventListener('click', function () {
        const clone = templateRow.content.cloneNode(true);
        const tr = clone.querySelector('tr');
        itemContainer.appendChild(tr);
        wireProductSelect(tr);
      });
    }

    // 2. Vendor Quote Submission Live Totals (submit_quotation.html)
    const quoteForm = document.getElementById('vendorQuoteForm');
    if (quoteForm) {
      const recalcQuote = function () {
        let subtotal = 0;
        quoteForm.querySelectorAll('.quote-line-row').forEach(function (row) {
          const qty = parseFloat(row.dataset.qty || '0') || 0;
          const unitInput = row.querySelector('.quote-unit-price');
          const lineCell = row.querySelector('.quote-line-total');
          const price = Math.max(0, parseFloat(unitInput ? unitInput.value : '0') || 0);
          const lineTotal = qty * price;
          subtotal += lineTotal;
          if (lineCell) lineCell.textContent = lineTotal.toFixed(2);
        });
        if (window.VBComputeFinancialSummary) {
          window.VBComputeFinancialSummary(quoteForm, subtotal, { subtotal: 'quoteSubtotalPreview', tax: 'quoteTaxPreview', grand: 'quoteGrandPreview' });
        }
      };

      quoteForm.addEventListener('input', recalcQuote);
      recalcQuote();
    }
  });
})();
