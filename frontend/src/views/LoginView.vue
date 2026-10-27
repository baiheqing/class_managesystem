<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { login } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const form = reactive({ username: '', password: '' })
const errors = reactive({ username: '', password: '' })
const message = ref('')
const submitting = ref(false)

// 课堂演示账号，与后端 app/seed.py 的 DEMO_USERS 一致
const demoAccounts = [
  { username: 'root', password: 'Root@123456', role: '超级管理员' },
  { username: 'teacher', password: 'Teacher@123456', role: '教师' },
  { username: 'monitor', password: 'Monitor@123456', role: '班长' },
  { username: 'student', password: 'Student@123456', role: '同学' }
]

function validate() {
  errors.username = form.username.trim() ? '' : '请输入登录名'
  errors.password = form.password ? '' : '请输入密码'
  return !errors.username && !errors.password
}

async function submit() {
  message.value = ''
  if (!validate()) return
  submitting.value = true
  try {
    await auth.login(form.username.trim(), form.password)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    router.replace(redirect)
  } catch (e) {
    message.value = e.message || '登录失败，请稍后重试'
  } finally {
    submitting.value = false
  }
}

function fill(account) {
  form.username = account.username
  form.password = account.password
  message.value = ''
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-brand">
        <div class="auth-logo">班</div>
        <div>
          <h1>班级事务管理系统</h1>
          <p class="auth-sub">Class Affairs Management System</p>
        </div>
      </div>

      <form class="auth-form" @submit.prevent="submit">
        <div class="form-row">
          <label for="login-username">登录名</label>
          <input
            id="login-username"
            v-model.trim="form.username"
            class="input"
            placeholder="请输入登录名"
            autocomplete="username"
          />
          <span v-if="errors.username" class="field-error">{{ errors.username }}</span>
        </div>

        <div class="form-row">
          <label for="login-password">密码</label>
          <input
            id="login-password"
            v-model="form.password"
            class="input"
            type="password"
            placeholder="请输入密码"
            autocomplete="current-password"
          />
          <span v-if="errors.password" class="field-error">{{ errors.password }}</span>
        </div>

        <p v-if="message" class="auth-error">{{ message }}</p>

        <button class="btn btn-primary btn-block" type="submit" :disabled="submitting">
          {{ submitting ? '登录中…' : '登录' }}
        </button>
      </form>

      <div class="auth-switch">
        还没有账号？<router-link :to="{ name: 'register' }">立即注册</router-link>
      </div>

      <div class="auth-demo">
        <div class="auth-demo-title">演示账号</div>
        <table class="auth-demo-table">
          <tbody>
            <tr v-for="item in demoAccounts" :key="item.username">
              <td class="num">{{ item.username }}</td>
              <td class="num">{{ item.password }}</td>
              <td>{{ item.role }}</td>
              <td>
                <button class="btn-text" type="button" @click="fill(item)">填入</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
