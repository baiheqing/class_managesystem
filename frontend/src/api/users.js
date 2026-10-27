// 真实接口：/api/users（仅 root 角色可访问）
import request from './request'

export const listUsers = (params) => request.get('/users', { params })
export const createUser = (payload) => request.post('/users', payload)
export const updateUser = (id, payload) => request.put(`/users/${id}`, payload)
export const deleteUser = (id) => request.delete(`/users/${id}`)
