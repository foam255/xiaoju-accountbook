<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import http from '../api/http'
import AppLayout from '../layouts/AppLayout.vue'
import { budgetStatusLabel, formatPercent } from '../utils/budget'

const router = useRouter()
const items = ref([]), categories = ref([]), month = ref(''), type = ref('all'), category = ref(''), page = ref(1), pages = ref(1), total = ref(0)
const summary = ref({ income: 0, expense: 0, balance: 0 }), budget = ref(null), error = ref(''), loading = ref(false)
const exporting = ref(false), exportError = ref('')

const currentMonth = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}` }
const filteredCategories = computed(() => type.value === 'all' ? categories.value : categories.value.filter(c => c.type === type.value))

const budgetStatus = computed(() => budget.value?.budget_status || 'unset')
const budgetTitle = computed(() => month.value ? '预算' : '本月预算')
const budgetText = computed(() => {
  if (!budget.value) return '—'
  if (budgetStatus.value === 'unset') return '未设置预算'
  return `${budgetStatusLabel(budgetStatus.value)} · ${formatPercent(budget.value.budget_usage)}`
})
const budgetClass = computed(() => ({ normal: 'badge-ok', warning: 'badge-warn', over: 'badge-over' }[budgetStatus.value] || 'badge-unset'))

const loadCats = async () => { try { categories.value = (await http.get('/categories')).data } catch {} }
const loadBudget = async () => {
  try { budget.value = (await http.get('/budget', { params: { month: month.value || currentMonth() } })).data } catch { budget.value = null }
}
const load = async () => {
  loading.value = true; error.value = ''
  try {
    const r = (await http.get('/records', { params: { month: month.value, type: type.value, category_id: category.value || undefined, page: page.value } })).data
    items.value = r.items; pages.value = r.pagination.pages || 1; total.value = r.pagination.total; summary.value = r.summary
    await loadBudget()
  } catch (e) { error.value = e.msg || '加载失败' } finally { loading.value = false }
}
const search = () => { page.value = 1; load() }
const reset = () => { month.value = ''; type.value = 'all'; category.value = ''; page.value = 1; load() }
const go = p => { if (p < 1 || p > pages.value || p === page.value) return; page.value = p; load() }
const onTypeChange = () => {
  if (!category.value) return
  const c = categories.value.find(x => x.id === category.value)
  if (!c || (type.value !== 'all' && c.type !== type.value)) category.value = ''
}
const remove = async id => {
  if (!confirm('确认删除这条账单？')) return
  try {
    await http.delete('/records/' + id)
    if (items.value.length === 1 && page.value > 1) page.value -= 1
    await load()
  } catch (e) { error.value = e.msg || '删除失败，请稍后重试' }
}

const stamp = () => { const d = new Date(); return `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}` }
const filenameFrom = headers => {
  const cd = headers?.['content-disposition'] || headers?.['Content-Disposition'] || ''
  const m = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(cd)
  return m ? decodeURIComponent(m[1]) : ''
}
const exportCsv = async () => {
  if (exporting.value) return
  exporting.value = true; exportError.value = ''
  try {
    const res = await http.get('/records/export.csv', {
      params: { month: month.value || undefined, type: type.value, category_id: category.value || undefined },
      responseType: 'blob', rawResponse: true,
    })
    const blob = res.data instanceof Blob ? res.data : new Blob([res.data], { type: 'text/csv;charset=utf-8' })
    const name = filenameFrom(res.headers) || `ledger_${month.value || 'all'}_${stamp()}.csv`
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url; a.download = name; a.style.display = 'none'
    document.body.appendChild(a); a.click(); a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 0)
  } catch (e) { exportError.value = e.msg || '导出失败，请稍后重试' } finally { exporting.value = false }
}

onMounted(async () => { await loadCats(); load() })
</script>
<template>
  <AppLayout>
    <div class="page-head">
      <h2>账单明细</h2>
      <div class="add-box">
        <span class="add-box-text">记一笔新收支</span>
        <button type="button" class="export-button btn-secondary" :disabled="exporting" @click="exportCsv">{{ exporting ? '导出中…' : '⬇ 导出 CSV' }}</button>
        <router-link class="button add-button" to="/records/new">＋ 新增记账</router-link>
      </div>
    </div>
    <p v-if="exportError" class="error export-error" role="alert">{{ exportError }}</p>

    <div class="summary">
      <div class="metric">收入 {{ Number(summary.income).toFixed(2) }}</div>
      <div class="metric">支出 {{ Number(summary.expense).toFixed(2) }}</div>
      <div class="metric">结余 {{ Number(summary.balance).toFixed(2) }}</div>
      <div class="metric">{{ budgetTitle }} <span :class="budgetClass">{{ budgetText }}</span></div>
    </div>

    <div class="card filters">
      <input type="month" v-model="month" aria-label="月份">
      <select v-model="type" aria-label="类型" @change="onTypeChange">
        <option value="all">全部类型</option>
        <option value="income">收入</option>
        <option value="expense">支出</option>
      </select>
      <select v-model="category" aria-label="分类">
        <option value="">全部分类</option>
        <option v-for="c in filteredCategories" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
      <button type="button" @click="search">查询</button>
      <button type="button" @click="reset">重置</button>
    </div>

    <p v-if="loading">加载中…</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <div class="card">
      <table>
        <tr><th>日期</th><th>类型</th><th>分类</th><th>金额</th><th>备注</th><th>操作</th></tr>
        <tr v-for="x in items" :key="x.id">
          <td>{{ x.txn_date }}</td>
          <td><span class="badge" :class="x.type === 'income' ? 'badge-income' : 'badge-expense'">{{ x.type === 'income' ? '收入' : '支出' }}</span></td>
          <td>{{ x.category_name }}</td>
          <td>{{ Number(x.amount).toFixed(2) }}</td>
          <td>{{ x.note }}</td>
          <td>
            <button type="button" @click="router.push('/records/' + x.id + '/edit')">编辑</button>
            <button type="button" @click="remove(x.id)">删除</button>
          </td>
        </tr>
      </table>
      <p v-if="!loading && !items.length">暂无数据</p>
      <div class="pager" v-if="pages > 1">
        <button type="button" :disabled="page <= 1 || loading" @click="go(page - 1)">上一页</button>
        <span>第 {{ page }} / {{ pages }} 页（共 {{ total }} 条）</span>
        <button type="button" :disabled="page >= pages || loading" @click="go(page + 1)">下一页</button>
      </div>
    </div>
  </AppLayout>
</template>
