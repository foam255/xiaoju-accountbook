<script setup>
import { ref, onMounted } from 'vue'
import http from '../api/http'
import AppLayout from '../layouts/AppLayout.vue'

const items = ref([]), name = ref(''), type = ref('expense'), error = ref('')
const load = async () => { try { items.value = (await http.get('/categories')).data } catch (e) { error.value = e.msg || '加载失败' } }
const add = async () => {
  error.value = ''
  const n = name.value.trim()
  if (!n) { error.value = '请输入分类名称'; return }
  if (n.length > 80) { error.value = '分类名称不能超过 80 个字符'; return }
  try { await http.post('/categories', { name: n, type: type.value }); name.value = ''; load() } catch (e) { error.value = e.msg || '新增失败' }
}
const remove = async c => {
  if (!confirm(`确认删除分类“${c.name}”？`)) return
  try { await http.delete('/categories/' + c.id); load() } catch (e) { error.value = e.msg || '删除失败' }
}
onMounted(load)
</script>
<template>
  <AppLayout>
    <h2>分类管理</h2>
    <div class="card">
      <input v-model="name" placeholder="分类名称" maxlength="80" @keyup.enter="add">
      <select v-model="type"><option value="expense">支出</option><option value="income">收入</option></select>
      <button type="button" @click="add">新增分类</button>
      <p class="error" v-if="error" role="alert">{{ error }}</p>
    </div>
    <div class="category-grid">
      <div class="card">
        <h3>支出分类</h3>
        <ul>
          <li v-for="x in items.filter(x => x.type === 'expense')" :key="x.id">{{ x.name }} <span v-if="x.is_default" class="badge">默认</span><button v-else type="button" @click="remove(x)">删除</button></li>
        </ul>
      </div>
      <div class="card">
        <h3>收入分类</h3>
        <ul>
          <li v-for="x in items.filter(x => x.type === 'income')" :key="x.id">{{ x.name }} <span v-if="x.is_default" class="badge">默认</span><button v-else type="button" @click="remove(x)">删除</button></li>
        </ul>
      </div>
    </div>
  </AppLayout>
</template>
