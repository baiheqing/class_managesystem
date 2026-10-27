// 真实接口：/api/attendances
import request from './request'

export const listAttendances = (params) => request.get('/attendances', { params })
export const createAttendance = (payload) => request.post('/attendances', payload)
export const updateAttendance = (id, payload) => request.put(`/attendances/${id}`, payload)
export const deleteAttendance = (id) => request.delete(`/attendances/${id}`)
