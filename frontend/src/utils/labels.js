// 枚举值的中文标签（后端返回原始枚举值，前端统一在此映射）

export const genderLabel = { male: '男', female: '女' }

export const studentStatusLabel = {
  active: '在读',
  suspended: '休学',
  graduated: '毕业'
}

export const examTypeLabel = { exam: '考试', assessment: '考查' }

export const attendanceStatusLabel = {
  present: '出勤',
  late: '迟到',
  early_leave: '早退',
  leave: '请假',
  absent: '缺勤'
}

export const activityCategoryLabel = {
  meeting: '班会',
  league: '团建',
  volunteer: '志愿服务',
  contest: '竞赛',
  sports: '文体'
}

export const activityStatusLabel = {
  planned: '筹备中',
  ongoing: '进行中',
  done: '已完成',
  cancelled: '已取消'
}
