<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { register } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const form = reactive({ username: '', real_name: '', password: '', confirm: '' })
const errors = reactive({ username: '', real_name: '', password: '', confirm: '' })
const message = ref('')
const submitting = ref(false)

function validate() {
  errors.username = form.username.trim().length >= 3 ? '' : '登录名至少 3 个字符'
  errors.password = form.password.length >= 6 ? '' : '密码至少 6 位'
  errors.confirm = form.confirm === form.password ? '' : '两次输入的密码不一致'
  return !errors.username && !errors.password && !errors.confirm
}

async function submit() {
  message.value = ''
  if (!validate()) return
  submitting.value = true
  try {
    // 自助注册固定为同学角色，提升角色需由管理员在用户管理里操作
    await auth.register(form.username.trim(), form.password, form.real_name.trim())
    router.replace('/')
  } catch (e) {
    message.value = e.message || '注册失败，请稍后重试'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-brand">
        <div class="auth-logo">班</div>
        <div>
          <h1>注册账号</h1>
          <p class="auth-sub">注册后默认获得「同学」只读权限</p>
        </div>
      </div>

      <form class="auth-form" @submit.prevent="submit">
        <div class="form-row">
          <label for="reg-username">登录名 *</label>
          <input
            id="reg-username"
            v-model.trim="form.username"
            class="input"
            placeholder="至少 3 个字符"
            autocomplete="username"
          />
          <span v-if="errors.username" class="field-error">{{ errors.username }}</span>
        </div>

        <div class="form-row">
          <label for="reg-name">姓名</label>
          <input id="reg-name" v-model.trim="form.real_name" class="input" placeholder="选填" />
        </div>

        <div class="form-row">
          <label for="reg-password">密码 *</label>
          <input
            id="reg-password"
            v-model="form.password"
            class="input"
            type="password"
            placeholder="至少 6 位"
            autocomplete="new-password"
          />
          <span v-if="errors.password" class="field-error">{{ errors.password }}</span>
        </div>

        <div class="form-row">
          <label for="reg-confirm">确认密码 *</label>
          <input
            id="reg-confirm"
            v-model="form.confirm"
            class="input"
            type="password"
            placeholder="再输一次密码"
            autocomplete="new-password"
          />
          <span v-if="errors.confirm" class="field-error">{{ errors.confirm }}</span>
        </div>

        <p v-if="message" class="auth-error">{{ message }}</p>

        <button class="btn btn-primary btn-block" type="submit" :disabled="submitting">
          {{ submitting ? '注册中…' : '注册' }}
        </button>
      </form>

      <div class="auth-switch">
        已有账号？<router-link :to="{ name: 'login' }">返回登录</router-link>
      </div>
    </div>
  </div>
</template>
