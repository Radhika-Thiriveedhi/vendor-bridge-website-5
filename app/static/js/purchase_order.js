/**
 * VendorBridge — Purchase Order Line Builder & Financial Calculator
 * Computes subtotal, clamped discounts, tax, and grand total live in browser.
 */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('purchaseOrderForm');
    const tbody = document.getElementById('poItemsBody');
    const addBtn = document.getElementById('addPoItemBtn');
    const tpl = document.getElementById('poItemTemplate');
    if (!form || !tbody) return;

    const recalcPO = function () {
      let subtotal = 0;
      tbody.querySelectorAll('tr').forEach(function (row) {
        const qty = Math.max(0, parseFloat((row.querySelector('.po-qty') || {}).value || '0') || 0);
        const price = Math.max(0, parseFloat((row.querySelector('.po-price') || {}).value || '0') || 0);
        const line = qty * price;
        subtotal += line;
        const lineSpan = row.querySelector('.po-line-total');
        if (lineSpan) lineSpan.textContent = line.toFixed(2);
      });

      const taxRate = Math.max(0, parseFloat((form.querySelector('[name="tax_rate"]') || {}).value || '0') || 0);
      const discount = Math.max(0, parseFloat((form.querySelector('[name="discount_amount"]') || {}).value || '0') || 0);
      const shipping = Math.max(0, parseFloat((form.querySelector('[name="shipping_cost"]') || {}).value || '0') || 0);
      const taxable = Math.max(0, subtotal - Math.min(subtotal, discount));
      const tax = taxable * (taxRate / 100);
      const grand = taxable + tax + shipping;

      const setTxt = function (id, val) {
        const el = document.getElementById(id);
        if (el) el.textContent = (Number.isFinite(val) ? val : 0).toFixed(2);
      };
      setTxt('poSubtotalPreview', subtotal);
      setTxt('poTaxPreview', tax);
      setTxt('poGrandPreview', grand);
    };

    const wireRow = function (row) {
      const sel = row.querySelector('.po-product-select');
      const nameInput = row.querySelector('.po-name');
      const skuInput = row.querySelector('.po-sku');
      const uomInput = row.querySelector('.po-uom');
      const priceInput = row.querySelector('.po-price');

      if (sel) {
        sel.addEventListener('change', function () {
          const opt = sel.options[sel.selectedIndex];
          if (opt && opt.value) {
            if (nameInput && opt.dataset.name) nameInput.value = opt.dataset.name;
            if (skuInput && opt.dataset.sku) skuInput.value = opt.dataset.sku;
            if (uomInput && opt.dataset.uom) uomInput.value = opt.dataset.uom;
            if (priceInput && opt.dataset.price) priceInput.value = opt.dataset.price;
            recalcPO();
          }
        });
      }
      const rmBtn = row.querySelector('.remove-row-btn');
      if (rmBtn) {
        rmBtn.addEventListener('click', function () {
          if (tbody.querySelectorAll('tr').length > 1) {
            row.remove();
            recalcPO();
          }
        });
      }
    };

    tbody.querySelectorAll('tr').forEach(wireRow);

    if (addBtn && tpl) {
      addBtn.addEventListener('click', function () {
        const clone = tpl.content.cloneNode(true);
        const tr = clone.querySelector('tr');
        tbody.appendChild(tr);
        wireRow(tr);
        recalcPO();
      });
    }

    form.addEventListener('input', recalcPO);
    recalcPO();
  });
})();
