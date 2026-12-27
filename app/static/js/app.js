/* 小范围交互增强：页面主体不依赖 JS 也能完成所有业务操作。 */
(function () {
  'use strict';

  function syncCategoryOptions(typeSelect) {
    var form = typeSelect.closest('form');
    if (!form) return;
    var categorySelect = form.querySelector('[data-record-category]');
    if (!categorySelect) return;
    var type = typeSelect.value;
    var selected = categorySelect.options[categorySelect.selectedIndex];
    var selectedMismatch = false;
    Array.prototype.forEach.call(categorySelect.options, function (option) {
      if (!option.value) return;
      var matches = type === 'all' || option.dataset.type === type;
      option.hidden = !matches;
      option.disabled = !matches;
      if (!matches && option.selected) selectedMismatch = true;
    });
    if (selectedMismatch || (selected && selected.value && (selected.disabled || selected.hidden))) {
      categorySelect.value = '';
    }
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-record-type]'), function (select) {
    syncCategoryOptions(select);
    select.addEventListener('change', function () { syncCategoryOptions(select); });
  });

  function stepAmountValue(raw, delta) {
    var text = String(raw == null ? '' : raw).trim();
    var value = Number(text);
    var step = Math.trunc(Number(delta) || 0);
    var cents = text === '' || !Number.isFinite(value) ? 0 : Math.round(value * 100);
    cents += step * 100;
    if (cents < 0) cents = 0;
    var maxCents = Math.round(99999999.99 * 100);
    if (cents > maxCents) cents = maxCents;
    return (cents / 100).toFixed(2);
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-amount-step]'), function (input) {
    input.addEventListener('keydown', function (event) {
      if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
      event.preventDefault();
      input.value = stepAmountValue(input.value, event.key === 'ArrowUp' ? 1 : -1);
    });
  });

  Array.prototype.forEach.call(document.querySelectorAll('[data-auto-submit]'), function (control) {
    control.addEventListener('change', function () {
      if (control.form) control.form.submit();
    });
  });

  Array.prototype.forEach.call(document.querySelectorAll('form[data-confirm]'), function (form) {
    form.addEventListener('submit', function (event) {
      if (!window.confirm(form.dataset.confirm || '确认执行该操作？')) event.preventDefault();
    });
  });

  // 若浏览器从往返缓存恢复旧页面，强制重新加载，让服务端按当前会话重新鉴权
  window.addEventListener('pageshow', function (event) {
    if (event.persisted) window.location.reload();
  });
})();
