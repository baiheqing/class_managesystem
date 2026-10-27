import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { title: '数据看板' }
  },
  {
    path: '/students',
    name: 'students',
    component: () => import('@/views/StudentView.vue'),
    meta: { title: '学生管理' }
  },
  {
    path: '/scores',
    name: 'scores',
    component: () => import('@/views/ScoreView.vue'),
    meta: { title: '成绩管理' }
  },
  {
    path: '/attendances',
    name: 'attendances',
    component: () => import('@/views/AttendanceView.vue'),
    meta: { title: '考勤管理' }
  },
  {
    path: '/activities',
    name: 'activities',
    component: () => import('@/views/ActivityView.vue'),
    meta: { title: '班级活动' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 顶栏标题跟随路由
router.afterEach((to) => {
  const base = '班级事务管理系统'
  document.title = to.meta && to.meta.title ? `${to.meta.title} · ${base}` : base
})

export default router
