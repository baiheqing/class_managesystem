// 真实接口：/api/activities
import request from './request'

export const listActivities = (params) => request.get('/activities', { params })
export const createActivity = (payload) => request.post('/activities', payload)
export const updateActivity = (id, payload) => request.put(`/activities/${id}`, payload)
export const deleteActivity = (id) => request.delete(`/activities/${id}`)
