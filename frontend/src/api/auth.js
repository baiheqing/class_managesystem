// 真实接口：/api/auth
import request from './request'

export const login = (username, password) => request.post('/auth/login', { username, password })
export const register = (username, password, realName) =>
  request.post('/auth/register', { username, password, real_name: realName })
export const fetchMe = () => request.get('/auth/me')
