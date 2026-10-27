<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { usePermission } from '@/composables/usePermission'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const { can, roleText } = usePermission()

const navItems = [
  { name: 'dashboard', label: '数据看板', to: '/' },
  { name: 'students', label: '学生管理', to: '/students' },
  { name: 'scores', label: '成绩管理', to: '/scores' },
  { name: 'attendances', label: '考勤管理', to: '/attendances' },
  { name: 'activities', label: '班级活动', to: '/activities' }
]

// 用户管理仅对具备该权限的角色展示
const visibleNavItems = computed(() =>
  can('manageUsers') ? navItems.concat([{ name: 'users', label: '用户管理', to: '/users' }]) : navItems
)

const pageTitle = computed(() => (route.meta && route.meta.title) || '数据看板')

function logout() {
  auth.logout()
  router.push({ name: 'login' })
}
</script>

<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="brand">班级事务管理系统</div>
      <nav class="nav">
        <router-link
          v-for="item in visibleNavItems"
          :key="item.name"
          :to="item.to"
          class="nav-item"
          :class="{ active: route.name === item.name }"
        >
          {{ item.label }}
        </router-link>
      </nav>
      <div class="sidebar-footer">ClassMS v2.0</div>
    </aside>

    <div class="main">
      <header class="topbar">
        <div class="page-title">{{ pageTitle }}</div>
        <div class="topbar-user">
          <span class="user-name">{{ auth.displayName }}</span>
          <span class="role-tag" :class="`role-${auth.role}`">{{ roleText }}</span>
          <button class="btn-text" type="button" @click="logout">退出</button>
        </div>
      </header>

      <main class="content">
        <router-view />
      </main>

      <footer class="footer">班级事务管理系统 · Vue 3 + FastAPI 前后端分离演示</footer>
    </div>
  </div>
</template>
