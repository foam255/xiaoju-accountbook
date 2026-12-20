<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import http from '../api/http'
import AppLayout from '../layouts/AppLayout.vue'
import { stepAmountValue } from '../utils/amount'

const router = useRouter(), route = useRoute(), id = route.params.id, editing = !!id
const todayLocal = () => { const d = new Date(), p = n => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}` }
const type = ref('expense'), category_id = ref(''), amount = ref(''), txn_date = ref(todayLocal()), note = ref(''), categories = ref([]), error = ref(''), saving = ref(false), loading = ref(editing)
const filtered = computed(() => categories.value.filter(x => x.type === type.value))

const onTypeChange = () => { if (category_id.value && !filtered.value.some(c => c.id === category_id.value)) category_id.value = '' }
const stepAmount = delta => { amount.value = stepAmountValue(amount.value, delta) }

onMounted(async () => {
  try {
    categories.value = (await http.get('/categories')).data
    if (editing) {
      const r = (await http.get('/records/' + id)).data
      type.value = r.type; category_id.value = r.category_id; amount.value = Number(r.amount).toFixed(2); txn_date.value = r.txn_date; note.value = r.note
    }
  } catch (e) { error.value = e.msg || '加载失败' } finally { loading.value = false }
})

const validate = () => {
  const a = String(amount.value ?? '').trim()
  if (!category_id.value || !a || !txn_date.value) return '请完整填写金额、分类和日期'
  if (!/^\d+(\.\d{1,2})?$/.test(a) || Number(a) > 99999999.99) return '金额需为非负数字，最多两位小数'
  if (!filtered.value.some(c => c.id === Number(category_id.value))) return '请选择与类型匹配的分类'
  if (note.value.length > 255) return '备注不能超过 255 个字符'
  return ''
}

const save = async () => {
  error.value = ''
  const msg = validate()
  if (msg) { error.value = msg; return }
  saving.value = true
  try {
    const body = { type: type.value, category_id: Number(category_id.value), amount: String(amount.value).trim(), txn_date: txn_date.value, note: note.value }
    if (editing) await http.put('/records/' + id, body); else await http.post('/records', body)
    router.push('/records')
  } catch (e) { error.value = e.msg || '保存失败' } finally { saving.value = false }
}
</script>
<template>
  <AppLayout>
    <div class="card form-card">
      <h2>{{ editing ? '编辑账单' : '新增账单' }}</h2>
      <p v-if="loading">加载中…</p>
      <template v-else>
        <label>类型<select v-model="type" @change="onTypeChange"><option value="expense">支出</option><option value="income">收入</option></select></label>
        <label>分类<select v-model="category_id"><option value="">请选择分类</option><option v-for="c in filtered" :key="c.id" :value="c.id">{{ c.name }}</option></select></label>
        <label>金额<input v-model="amount" type="number" min="0" step="any" inputmode="decimal" @keydown.up.prevent="stepAmount(1)" @keydown.down.prevent="stepAmount(-1)"></label>
        <p class="hint">金额输入框聚焦时，按 ↑ 在个位加 1、按 ↓ 在个位减 1（如 23.58 → 24.58 / 22.58），不会按 0.01 步进；也可直接输入最多两位小数。</p>
        <label>日期<input v-model="txn_date" type="date"></label>
        <label>备注<input v-model="note" maxlength="255"></label>
        <p class="error" v-if="error" role="alert">{{ error }}</p>
        <button type="button" :disabled="saving" @click="save">{{ saving ? '保存中…' : '保存' }}</button>
      </template>
      <p class="error" v-if="error && loading" role="alert">{{ error }}</p>
    </div>
  </AppLayout>
</template>
