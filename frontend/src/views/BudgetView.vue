<script setup>
import { ref, computed, onMounted } from 'vue'
import http from '../api/http'
import AppLayout from '../layouts/AppLayout.vue'
import { stepAmountValue } from '../utils/amount'
import { budgetStatusLabel, formatPercent } from '../utils/budget'

const currentMonth = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}` }
const month = ref(currentMonth()), amount = ref(''), data = ref(null), error = ref(''), saved = ref(''), loading = ref(false), saving = ref(false)
const status = computed(() => data.value?.budget_status || 'unset')
const label = computed(() => budgetStatusLabel(status.value))
const usage = computed(() => Number(data.value?.budget_usage || 0))
const barWidth = computed(() => Math.min(Math.max(usage.value, 0), 100) + '%')

const load = async () => {
  loading.value = true; error.value = ''; saved.value = ''
  try {
    data.value = (await http.get('/budget', { params: { month: month.value } })).data
    amount.value = data.value.amount ?? ''
  } catch (e) { error.value = e.msg || '加载失败' } finally { loading.value = false }
}
const stepAmount = delta => { amount.value = stepAmountValue(amount.value, delta) }
const save = async () => {
  error.value = ''; saved.value = ''
  const raw = String(amount.value ?? '').trim()
  if (raw !== '' && (!/^\d+(\.\d{1,2})?$/.test(raw) || Number(raw) > 99999999.99)) { error.value = '预算金额需为非负数字，最多两位小数'; return }
  saving.value = true
  try {
    data.value = (await http.put('/budget', { month: month.value, amount: raw || 0 })).data
    amount.value = data.value.amount ?? ''
    saved.value = '保存成功'
  } catch (e) { error.value = e.msg || '保存失败' } finally { saving.value = false }
}
onMounted(load)
</script>
<template>
  <AppLayout>
    <h2>预算管理</h2>
    <div class="card">
      <label>月份<input type="month" v-model="month" @change="load"></label>
      <label>预算金额<input type="number" min="0" step="any" inputmode="decimal" v-model="amount" @keydown.up.prevent="stepAmount(1)" @keydown.down.prevent="stepAmount(-1)"></label>
      <button type="button" :disabled="saving || loading" @click="save">{{ saving ? '保存中…' : '保存预算' }}</button>
      <p class="hint">预算金额输入框聚焦时，按 ↑ 在个位加 1、按 ↓ 在个位减 1（如 1000.50 → 1001.50 / 999.50），保持两位小数；输入 0 并保存可清除当月预算。</p>
      <p class="success" v-if="saved">{{ saved }}</p>
      <p class="error" v-if="error" role="alert">{{ error }}</p>
      <p v-if="loading">加载中…</p>
      <div v-if="data" class="budget-detail">
        <p>当月支出：{{ Number(data.expense).toFixed(2) }} 元</p>
        <p>预算金额：{{ data.amount != null ? Number(data.amount).toFixed(2) + ' 元' : '未设置' }}</p>
        <p>预算使用率：{{ formatPercent(data.budget_usage) }}</p>
        <p>状态：<strong class="budget-status" :class="'status-' + status">{{ label }}</strong></p>
        <div class="progress"><i :class="'bar-' + status" :style="{ width: barWidth }"></i></div>
        <p v-if="status === 'normal'" class="budget-tip tip-normal">预算正常：当前使用率 {{ formatPercent(data.budget_usage) }}（低于 80%），剩余 {{ Number(data.budget_remaining).toFixed(2) }} 元。</p>
        <p v-else-if="status === 'warning'" class="budget-tip tip-warning">预算预警：当月支出已达到预算的 {{ formatPercent(data.budget_usage) }}（达到 80% 进入预警），剩余 {{ Number(data.budget_remaining).toFixed(2) }} 元，请留意后续开支。</p>
        <p v-else-if="status === 'over'" class="budget-tip tip-over">已超预算：当月支出已达到预算的 {{ formatPercent(data.budget_usage) }}（达到 100% 即为超支），已超出 {{ Number(Math.abs(data.budget_remaining)).toFixed(2) }} 元。</p>
        <p v-else class="budget-tip tip-unset">未设置预算：当前月份尚未设置预算，输入预算金额并保存即可开始跟踪。</p>
        <p class="budget-rule">状态规则：当月支出达到预算的 80% 进入“预算预警”，达到 100% 为“已超预算”；低于 80% 为“正常”。</p>
      </div>
    </div>
  </AppLayout>
</template>
