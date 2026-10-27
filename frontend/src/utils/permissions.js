// 角色中文名与权限矩阵，与后端 app/deps.py 的 RequireWriter / RequireDeleter 保持一致
export const ROLE_LABELS = {
  root: '超级管理员',
  teacher: '教师',
  monitor: '班长',
  student: '同学'
}

export const ROLE_OPTIONS = [
  { value: 'root', label: '超级管理员' },
  { value: 'teacher', label: '教师' },
  { value: 'monitor', label: '班长' },
  { value: 'student', label: '同学' }
]

const MATRIX = {
  root: { read: true, write: true, delete: true, manageUsers: true },
  teacher: { read: true, write: true, delete: true, manageUsers: false },
  monitor: { read: true, write: true, delete: false, manageUsers: false },
  student: { read: true, write: false, delete: false, manageUsers: false }
}

export function roleLabel(role) {
  return ROLE_LABELS[role] || role
}

export function can(role, action) {
  const perms = MATRIX[role]
  return !!(perms && perms[action])
}
