<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import http from '../api/http'
import AppLayout from '../layouts/AppLayout.vue'
import { budgetStatusLabel, formatPercent } from '../utils/budget'

const currentMonth = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}` }
const month = ref(currentMonth()), type = ref('all'), category = ref(''), categories = ref([]), data = ref(null), loading = ref(false), error = ref('')
const pieEl = ref(), barEl = ref(), lineEl = ref(); let pie, bar, line

const categoryOptions = computed(() => type.value === 'all' ? categories.value : categories.value.filter(c => c.type === type.value))
const status = computed(() => data.value?.summary?.budget_status || 'unset')
const statusText = computed(() => budgetStatusLabel(status.value))
const usage = computed(() => Number(data.value?.summary?.budget_usage || 0))
const barWidth = computed(() => Math.min(Math.max(usage.value, 0), 100) + '%')

const loadCats = async () => { try { categories.value = (await http.get('/categories')).data } catch {} }

// 沿用原有 ECharts 配色与三图布局：环图 + 柱图 + 折线图；仅按统计口径动态切换标题与系列
const draw = () => {
  if (!data.value) return
  const d = data.value
  pie ||= echarts.init(pieEl.value); bar ||= echarts.init(barEl.value); line ||= echarts.init(lineEl.value)
  const label = d.focus_type === 'income' ? '收入' : '支出'
  pie.setOption({
    title: { text: `${label}分类占比`, left: 'center' },
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    series: [{ type: 'pie', radius: ['35%', '65%'], data: d.pie.items.length ? d.pie.items : [{ name: '当月暂无数据', value: 0 }] }],
  }, true)
  const series = []
  if (d.bar.visible_types.includes('income')) series.push({ name: '收入', type: 'bar', data: d.bar.income })
  if (d.bar.visible_types.includes('expense')) series.push({ name: '支出', type: 'bar', data: d.bar.expense })
  bar.setOption({
    title: { text: d.bar.visible_types.length === 2 ? '近6个月收支对比' : `近6个月${label}趋势` },
    tooltip: { trigger: 'axis' }, legend: { top: 24 },
    xAxis: { type: 'category', data: d.bar.months }, yAxis: { type: 'value' }, series,
  }, true)
  line.setOption({
    title: { text: `${label}每日趋势` },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: d.line.days }, yAxis: { type: 'value' },
    series: [{ name: label, type: 'line', smooth: true, areaStyle: {}, data: d.line.values }],
  }, true)
}

const load = async () => {
  loading.value = true; error.value = ''
  try {
    data.value = (await http.get('/stats', { params: { month: month.value, type: type.value, category_id: category.value || undefined } })).data
    await nextTick(); draw()
  } catch (e) { error.value = e.msg || '加载失败' } finally { loading.value = false }
}

// 点击分段按钮立即重新请求 /api/stats 并刷新三张图，不整页刷新
const setType = next => {
  if (type.value === next) return
  type.value = next
  if (category.value) {
    const c = categories.value.find(x => x.id === category.value)
    if (!c || (next !== 'all' && c.type !== next)) category.value = ''
  }
  load()
}

const resize = () => { pie?.resize(); bar?.resize(); line?.resize() }
onMounted(async () => { await loadCats(); await load() })
onBeforeUnmount(() => { pie?.dispose(); bar?.dispose(); line?.dispose(); window.removeEventListener('resize', resize) })
window.addEventListener('resize', resize)
</script>
<template>
  <AppLayout>
    <h2>统计图表</h2>
    <div class="card filters">
      <div class="type-switch" role="group" aria-label="统计类型切换">
        <span class="type-switch-label">统计口径</span>
        <button type="button" class="seg-btn" :class="{ active: type === 'all' }" :aria-pressed="type === 'all'" @click="setType('all')">全部</button>
        <button type="button" class="seg-btn" :class="{ active: type === 'expense' }" :aria-pressed="type === 'expense'" @click="setType('expense')">支出</button>
        <button type="button" class="seg-btn" :class="{ active: type === 'income' }" :aria-pressed="type === 'income'" @click="setType('income')">收入</button>
      </div>
      <input type="month" v-model="month" aria-label="月份" @change="load">
      <select v-model="category" aria-label="分类" @change="load">
        <option value="">全部分类</option>
        <option v-for="c in categoryOptions" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
      <button type="button" @click="load">查询</button>
    </div>
    <p v-if="loading">加载中…</p>
    <p v-if="error" class="error" role="alert">{{ error }} <button type="button" @click="load">重试</button></p>
    <template v-if="data">
      <div class="summary">
        <div class="metric">收入 {{ Number(data.summary.income).toFixed(2) }}</div>
        <div class="metric">支出 {{ Number(data.summary.expense).toFixed(2) }}</div>
        <div class="metric">结余 {{ Number(data.summary.balance).toFixed(2) }}</div>
        <div class="metric">预算 <span class="budget-status" :class="'status-' + status">{{ statusText }}</span> {{ formatPercent(usage) }}</div>
      </div>
      <div class="budget-bar" :class="'budget-bar-' + status">
        <b>预算状态：{{ statusText }} {{ formatPercent(usage) }}</b>
        <div class="progress"><i :class="'bar-' + status" :style="{ width: barWidth }"></i></div>
        <p v-if="status === 'normal'" class="budget-tip tip-normal">预算正常：当月支出 {{ Number(data.summary.expense).toFixed(2) }} 元，使用率 {{ formatPercent(usage) }}（低于 80%），剩余 {{ Number(data.summary.budget_remaining).toFixed(2) }} 元。</p>
        <p v-else-if="status === 'warning'" class="budget-tip tip-warning">预算预警：当月支出已达到预算的 {{ formatPercent(usage) }}（达到 80% 进入预警），剩余 {{ Number(data.summary.budget_remaining).toFixed(2) }} 元，请留意后续开支。</p>
        <p v-else-if="status === 'over'" class="budget-tip tip-over">已超预算：当月支出已达到预算的 {{ formatPercent(usage) }}（达到 100% 即为超支），已超出 {{ Number(Math.abs(data.summary.budget_remaining)).toFixed(2) }} 元。</p>
        <p v-else class="budget-tip tip-unset">未设置预算：所选月份尚未设置预算，可在“预算”页设置后查看预警进度。</p>
        <p class="budget-rule">规则：当月支出达到预算 80% 进入预算预警，达到 100% 为已超预算。</p>
      </div>
      <div class="charts">
        <div ref="pieEl" class="chart"></div>
        <div ref="barEl" class="chart"></div>
        <div ref="lineEl" class="chart wide"></div>
      </div>
    </template>
  </AppLayout>
</template>
