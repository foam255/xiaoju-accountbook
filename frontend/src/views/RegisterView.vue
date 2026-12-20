<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '../api/http'

const router = useRouter()
const username = ref('')
const password = ref('')
const confirm = ref('')
const error = ref('')
const loading = ref(false)

const submit = async () => {
  if (loading.value) return
  error.value = ''
  const name = username.value.trim()
  if (!name) {
    error.value = '请输入用户名'
    return
  }
  if (name.length > 80) {
    error.value = '用户名不能超过 80 个字符'
    return
  }
  if (!password.value || password.value.length < 6) {
    error.value = '密码至少需要 6 位'
    return
  }
  if (password.value !== confirm.value) {
    error.value = '两次输入的密码不一致'
    return
  }
  loading.value = true
  try {
    await http.post('/auth/register', { username: name, password: password.value, confirm_password: confirm.value })
    router.replace('/login')
  } catch (e) {
    error.value = e.msg || '注册失败，请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>
<template>
  <div class="auth">
    <div class="card auth-card">
      <h1>注册账号</h1>
      <form class="auth-form" @submit.prevent="submit">
        <div class="form-list">
          <div class="form-row">
            <label for="register-username">用户名</label>
            <input id="register-username" v-model="username" name="username" autocomplete="username" maxlength="80" placeholder="请输入用户名">
          </div>
          <div class="form-row">
            <label for="register-password">密码</label>
            <input id="register-password" v-model="password" name="password" type="password" autocomplete="new-password" placeholder="至少 6 位">
          </div>
          <div class="form-row">
            <label for="register-confirm">确认密码</label>
            <input id="register-confirm" v-model="confirm" name="confirm_password" type="password" autocomplete="new-password" placeholder="请再次输入密码">
          </div>
        </div>
        <p v-if="error" class="error form-error" role="alert">{{ error }}</p>
        <div class="auth-actions">
          <button type="submit" :disabled="loading">{{ loading ? '注册中…' : '注册' }}</button>
          <router-link class="button btn-secondary" to="/login">登录</router-link>
        </div>
      </form>
    </div>
  </div>
</template>
