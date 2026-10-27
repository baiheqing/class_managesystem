// 真实接口：/api/dashboard/stats
import request from './request'

export const dashboardStats = () => request.get('/dashboard/stats')
