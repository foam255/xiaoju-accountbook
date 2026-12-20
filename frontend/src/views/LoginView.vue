<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../api/http'
import { saveSession } from '../stores/auth'

const router = useRouter()
const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

const submit = async () => {
  if (loading.value) return
  error.value = ''
  const name = username.value.trim()
  if (!name || !password.value) {
    error.value = '请输入用户名和密码'
    return
  }
  loading.value = true
  try {
    const res = await http.post('/auth/login', { username: name, password: password.value })
    saveSession(res.data.access_token, res.data.user)
    router.replace('/records')
  } catch (e) {
    error.value = e.msg || '登录失败，请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>
<template>
  <div class="auth">
    <div class="card auth-card">
      <h1>小橘记账本</h1>
      <form class="auth-form" @submit.prevent="submit">
        <div class="form-list">
          <div class="form-row">
            <label for="login-username">用户名</label>
            <input id="login-username" v-model="username" name="username" autocomplete="username" placeholder="请输入用户名">
          </div>
          <div class="form-row">
            <label for="login-password">密码</label>
            <input id="login-password" v-model="password" name="password" type="password" autocomplete="current-password" placeholder="请输入密码">
          </div>
        </div>
        <p v-if="error" class="error form-error" role="alert">{{ error }}</p>
        <div class="auth-actions">
          <button type="submit" :disabled="loading">{{ loading ? '登录中…' : '登录' }}</button>
          <router-link class="button btn-secondary" to="/register">注册</router-link>
        </div>
      </form>
    </div>
  </div>
</template>
