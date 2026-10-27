import axios from 'axios'

const TOKEN_KEY = 'classms_token'

// 401 时的处理函数由 router 注册，避免 request -> auth store -> api/auth -> request 的循环依赖
let unauthorizedHandler = null
export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = fn
}

// 统一请求实例：开发期经 Vite 代理转发到 FastAPI（127.0.0.1:8000）
const request = axios.create({
  baseURL: '/api',
  timeout: 15000
})

// 请求拦截：带上登录令牌
request.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：直接返回业务数据
request.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const data = error.response && error.response.data
    let message = '网络异常，请稍后重试'
    if (data && data.detail) {
      // FastAPI 校验失败时 detail 是数组，业务错误时是字符串
      message = Array.isArray(data.detail) ? data.detail.map((item) => item.msg).join('；') : String(data.detail)
    }
    // 令牌失效或过期：清理登录态并跳回登录页
    if (error.response && error.response.status === 401 && unauthorizedHandler) {
      unauthorizedHandler()
    }
    return Promise.reject(new Error(message))
  }
)

export default request
