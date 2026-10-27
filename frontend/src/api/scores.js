// 真实接口：/api/scores
import request from './request'

export const listScores = (params) => request.get('/scores', { params })
export const scoreStats = (params) => request.get('/scores/stats', { params })
export const createScore = (payload) => request.post('/scores', payload)
export const updateScore = (id, payload) => request.put(`/scores/${id}`, payload)
export const deleteScore = (id) => request.delete(`/scores/${id}`)
