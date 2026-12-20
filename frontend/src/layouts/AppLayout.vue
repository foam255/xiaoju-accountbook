<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import http from '../api/http'
import { readUser, saveUser, endSession } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const user = ref(readUser())
const loggingOut = ref(false)
const username = computed(() => user.value?.username || '')

const tabs = [
  { to: '/records', label: '账单', prefix: '/records' },
  { to: '/stats', label: '统计', prefix: '/stats' },
  { to: '/budget', label: '预算', prefix: '/budget' },
  { to: '/categories', label: '分类', prefix: '/categories' },
]
const isActive = (prefix) => route.path === prefix || route.path.startsWith(prefix + '/')

onMounted(async () => {
  // 旧版本只保存了 token，没有 user 时向 /auth/me 补取用户名
  if (username.value) return
  try {
    const me = (await http.get('/auth/me')).data
    user.value = me
    saveUser(me)
  } catch {
    /* 401 由拦截器统一清理并跳转登录页 */
  }
})

const logout = async () => {
  if (loggingOut.value) return
  loggingOut.value = true
  try {
    await http.post('/auth/logout')
  } catch {
    /* 令牌失效或网络异常也要完成本地清理 */
  } finally {
    endSession()
    loggingOut.value = false
    router.replace('/login')
  }
}
</script>

<template>
  <header class="app-topbar">
    <div class="app-topbar-inner">
      <router-link class="brand" to="/records">
        <span class="brand-mark" aria-hidden="true">¥</span>
        <span>小橘记账本</span>
      </router-link>
      <nav class="tab-nav" aria-label="主导航">
        <router-link
          v-for="tab in tabs"
          :key="tab.to"
          :to="tab.to"
          class="tab-item"
          :class="{ active: isActive(tab.prefix) }"
          :aria-current="isActive(tab.prefix) ? 'page' : undefined"
        >{{ tab.label }}</router-link>
      </nav>
      <div class="topbar-user">
        <span class="topbar-user-name" :title="username">{{ username }}</span>
        <button type="button" class="logout-btn" :disabled="loggingOut" @click="logout">{{ loggingOut ? '退出中…' : '退出' }}</button>
      </div>
    </div>
  </header>
  <main class="page app-page">
    <slot />
  </main>
</template>
