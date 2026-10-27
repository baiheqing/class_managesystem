import { setUnauthorizedHandler } from '@/api/request'
import { useAuthStore } from '@/stores/auth'

// 登录态守卫：未登录进登录页，角色不符回首页
export function setupRouterGuard(router) {
  // 令牌失效或过期时清理登录态并回登录页
  setUnauthorizedHandler(() => {
    const auth = useAuthStore()
    // 登录接口自身的 401（用户名或密码错误）不触发跳转
    if (!auth.token) return
    auth.logout()
    router.push({ name: 'login' })
  })

  router.beforeEach(async (to) => {
    const auth = useAuthStore()
    // 首次导航时用本地 token 换取用户信息
    if (!auth.ready) {
      await auth.restore()
    }

    if (to.meta.public) {
      // 已登录再进登录/注册页没有意义，直接送首页
      return auth.isLoggedIn ? { name: 'dashboard' } : true
    }

    if (!auth.isLoggedIn) {
      return { name: 'login', query: { redirect: to.fullPath } }
    }

    if (to.meta.roles && !to.meta.roles.includes(auth.role)) {
      return { name: 'dashboard' }
    }

    return true
  })
}
