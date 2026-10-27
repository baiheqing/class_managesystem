// 真实接口：/api/students
import request from './request'

export const listStudents = (params) => request.get('/students', { params })
export const getStudentDetail = (id) => request.get(`/students/${id}`)
export const createStudent = (payload) => request.post('/students', payload)
export const updateStudent = (id, payload) => request.put(`/students/${id}`, payload)
export const deleteStudent = (id) => request.delete(`/students/${id}`)
