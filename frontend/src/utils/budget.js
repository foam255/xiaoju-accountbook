/**
 * 预算状态展示层中文化。
 * 后端 API 字段值保持 normal / warning / over / unset 英文兼容测试与接口约定，
 * 只在界面展示时翻译成中文，避免在页面上裸露英文状态。
 */
export const BUDGET_STATUS_LABELS = {
  normal: '正常',
  warning: '预算预警',
  over: '已超预算',
  unset: '未设置预算',
};

export function budgetStatusLabel(status) {
  return BUDGET_STATUS_LABELS[status] || BUDGET_STATUS_LABELS.unset;
}

export function formatPercent(usage) {
  const n = Number(usage);
  return `${(Number.isFinite(n) ? n : 0).toFixed(1)}%`;
}
