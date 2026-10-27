import { defineStore } from 'pinia'
import { fetchMe, login as loginApi, register as registerApi } from '@/api/auth'

const TOKEN_KEY = 'classms_token'

// 登录态：token 存 localStorage 刷新不丢，用户信息随 token 拉取
export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: null,
    ready: false
  }),

  getters: {
    isLoggedIn: (state) => !!state.token,
    role: (state) => (state.user && state.user.role) || '',
    displayName: (state) => (state.user && (state.user.real_name || state.user.username)) || ''
  },

  actions: {
    setToken(token) {
      this.token = token
      if (token) {
        localStorage.setItem(TOKEN_KEY, token)
      } else {
        localStorage.removeItem(TOKEN_KEY)
      }
    },

    async login(username, password) {
      const data = await loginApi(username, password)
      this.setToken(data.access_token)
      this.user = data.user
      this.ready = true
      return data.user
    },

    async register(username, password, realName) {
      const data = await registerApi(username, password, realName)
      this.setToken(data.access_token)
      this.user = data.user
      this.ready = true
      return data.user
    },

    // 用已有 token 换取用户信息；token 失效时清理并返回 false
    async restore() {
      if (!this.token) {
        this.ready = true
        return false
      }
      try {
        this.user = await fetchMe()
        return true
      } catch {
        this.clear()
        return false
      } finally {
        this.ready = true
      }
    },

    clear() {
      this.setToken('')
      this.user = null
      this.ready = true
    },

    logout() {
      this.clear()
    }
  }
})
