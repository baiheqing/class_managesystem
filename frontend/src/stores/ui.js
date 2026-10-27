import { defineStore } from 'pinia'

let seq = 0

// 全局消息提示（成功/失败），3 秒自动消失
export const useUiStore = defineStore('ui', {
  state: () => ({ toasts: [] }),
  actions: {
    push(message, type = 'success') {
      const id = ++seq
      this.toasts.push({ id, message, type })
      setTimeout(() => this.remove(id), 3000)
    },
    success(message) {
      this.push(message, 'success')
    },
    error(message) {
      this.push(message, 'error')
    },
    remove(id) {
      this.toasts = this.toasts.filter((t) => t.id !== id)
    }
  }
})
