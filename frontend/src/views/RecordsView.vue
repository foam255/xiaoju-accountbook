<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import http from '../api/http'
const router = useRouter()
const items = ref([]), categories = ref([]), month = ref(''), type = ref('all'), category = ref(''), page = ref(1), pages = ref(1), total = ref(0)
const summary = ref({ income: 0, expense: 0, balance: 0 }), error = ref(''), loading = ref(false)
const loadCats = async () => { try { categories.value = (await http.get('/categories')).data } catch {} }
const load = async () => { loading.value = true; error.value = ''; try { const r = (await http.get('/records', { params: { month: month.value, type: type.value, category_id: category.value || undefined, page: page.value } })).data; items.value = r.items; pages.value = r.pagination.pages || 1; total.value = r.pagination.total; summary.value = r.summary } catch (e) { error.value = e.msg || '加载失败' } finally { loading.value = false } }
const reset = () => { month.value = ''; type.value = 'all'; category.value = ''; page.value = 1; load() }
const remove = async id => { if (confirm('确认删除这条账单？')) { await http.delete('/records/' + id); load() } }
onMounted(async () => { await loadCats(); load() })
</script>
<template>
  <div class="page"><nav><router-link to="/records">账单</router-link><router-link to="/stats">统计</router-link><router-link to="/budget">预算</router-link><router-link to="/categories">分类</router-link><a href="/login" @click="localStorage.removeItem('token')">退出</a></nav>
    <h2>账单明细</h2><div class="summary"><div class="metric">收入 {{ Number(summary.income).toFixed(2) }}</div><div class="metric">支出 {{ Number(summary.expense).toFixed(2) }}</div><div class="metric">结余 {{ Number(summary.balance).toFixed(2) }}</div></div>
    <div class="card filters"><input type="month" v-model="month"><select v-model="type"><option value="all">全部类型</option><option value="income">收入</option><option value="expense">支出</option></select><select v-model="category"><option value="">全部分类</option><option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option></select><button @click="page=1;load()">查询</button><button @click="reset">重置</button><router-link class="button" to="/records/new">新增记账</router-link></div>
    <p v-if="loading">加载中…</p><p v-if="error" class="error">{{ error }}</p><div class="card"><table><tr><th>日期</th><th>类型</th><th>分类</th><th>金额</th><th>备注</th><th>操作</th></tr><tr v-for="x in items" :key="x.id"><td>{{ x.txn_date }}</td><td>{{ x.type==='income'?'收入':'支出' }}</td><td>{{ x.category_name }}</td><td>{{ Number(x.amount).toFixed(2) }}</td><td>{{ x.note }}</td><td><button @click="router.push('/records/'+x.id+'/edit')">编辑</button><button @click="remove(x.id)">删除</button></td></tr></table><p v-if="!loading&&!items.length">暂无数据</p><div class="pager" v-if="pages>1"><button :disabled="page<=1" @click="page--;load()">上一页</button><span>第 {{ page }} / {{ pages }} 页（共 {{ total }} 条）</span><button :disabled="page>=pages" @click="page++;load()">下一页</button></div></div>
  </div>
</template>
