import { createRouter, createWebHistory } from 'vue-router'
import MainLayout from '@/components/MainLayout.vue'
import DashboardView from '@/views/DashboardView.vue'
import StudentView from '@/views/StudentView.vue'
import ScoreView from '@/views/ScoreView.vue'
import AttendanceView from '@/views/AttendanceView.vue'
import ActivityView from '@/views/ActivityView.vue'
import UserView from '@/views/UserView.vue'
import LoginView from '@/views/LoginView.vue'
import RegisterView from '@/views/RegisterView.vue'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: { public: true, title: '登录' }
  },
  {
    path: '/register',
    name: 'register',
    component: RegisterView,
    meta: { public: true, title: '注册' }
  },
  {
    path: '/',
    component: MainLayout,
    children: [
      {
        path: '',
        name: 'dashboard',
        component: DashboardView,
        meta: { title: '数据看板' }
      },
      {
        path: 'students',
        name: 'students',
        component: StudentView,
        meta: { title: '学生管理' }
      },
      {
        path: 'scores',
        name: 'scores',
        component: ScoreView,
        meta: { title: '成绩管理' }
      },
      {
        path: 'attendances',
        name: 'attendances',
        component: AttendanceView,
        meta: { title: '考勤管理' }
      },
      {
        path: 'activities',
        name: 'activities',
        component: ActivityView,
        meta: { title: '班级活动' }
      },
      {
        path: 'users',
        name: 'users',
        component: UserView,
        meta: { title: '用户管理', roles: ['root'] }
      }
    ]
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
