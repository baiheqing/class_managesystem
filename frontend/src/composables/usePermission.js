import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { can as canDo, roleLabel as labelOf } from '@/utils/permissions'

// 在组件里按当前登录角色判断能否执行某操作，例如 v-if="can('write')"
export function usePermission() {
  const auth = useAuthStore()

  const role = computed(() => (auth.user && auth.user.role) || '')
  const roleText = computed(() => labelOf(role.value))

  return {
    role,
    roleText,
    can: (action) => canDo(role.value, action)
  }
}
