/**
 * 金额输入框的方向键步进工具。
 * 规则：↑ 在个位加 1 元，↓ 在个位减 1 元（不是浏览器默认的 step 0.01 步进），结果保持两位小数且不小于 0。
 * 例：23.58 ↑ → 24.58；23.58 ↓ → 22.58；空值 ↑ → 1.00；空值 ↓ → 0.00。
 */
const MAX_CENTS = 99999999.99 * 100;

export function stepAmountValue(raw, delta) {
  const text = String(raw ?? '').trim();
  const value = Number(text);
  const step = Math.trunc(Number(delta) || 0);
  // 空值或无法解析的内容从 0.00 起步
  let cents = text === '' || !Number.isFinite(value) ? 0 : Math.round(value * 100);
  cents += step * 100;
  if (cents < 0) cents = 0;
  if (cents > MAX_CENTS) cents = MAX_CENTS;
  return (cents / 100).toFixed(2);
}
