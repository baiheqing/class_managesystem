import axios from 'axios'

// 统一请求实例：开发期经 Vite 代理转发到 FastAPI（127.0.0.1:8000）
const request = axios.create({
  baseURL: '/api',
  timeout: 15000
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
    return Promise.reject(new Error(message))
  }
)

export default request
