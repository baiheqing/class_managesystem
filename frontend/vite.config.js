import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  resolve: {
    // @ 指向 src/，便于按模块引用
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    port: 5173,
    // 固定绑定 IPv4 回环：不指定时 Node 可能解析到 ::1，导致 127.0.0.1:5173 拒连
    host: '127.0.0.1',
    proxy: {
      // 阶段二启用：FastAPI 跑在 8000 端口
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true
      }
    }
  }
})
