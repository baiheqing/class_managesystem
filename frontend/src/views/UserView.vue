<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import { createUser, deleteUser, listUsers, updateUser } from '@/api/users'
import { useUiStore } from '@/stores/ui'
import { ROLE_LABELS } from '@/utils/permissions'

const ui = useUiStore()

const filters = reactive({ q: '' })
const page = ref(1)
const pageSize = 10
const rows = ref([])
const total = ref(0)
const loading = ref(false)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

const visiblePages = computed(() => {
  const pages = []
  let start = Math.max(1, page.value - 2)
  let end = Math.min(totalPages.value, start + 4)
  start = Math.max(1, end - 4)
  for (let p = start; p <= end; p++) pages.push(p)
  return pages
})

async function load() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize }
    if (filters.q) params.q = filters.q
    const data = await listUsers(params)
    rows.value = data.items
    total.value = data.total
  } catch (e) {
    ui.error(e.message || '加载失败')
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function goto(p) {
  if (p < 1 || p > totalPages.value || p === page.value) return
  page.value = p
  load()
}

onMounted(load)

// ---------- 新增 / 编辑 ----------
const formVisible = ref(false)
const editingId = ref(null)
const errors = ref({})

function blankForm() {
  return {
    username: '',
    password: '',
    real_name: '',
    role: 'student',
    status: 'active'
  }
}

const form = ref(blankForm())

function openCreate() {
  editingId.value = null
  errors.value = {}
  form.value = blankForm()
  formVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  errors.value = {}
  // 编辑时不回显密码，留空表示不修改
  form.value = {
    username: row.username,
    password: '',
    real_name: row.real_name,
    role: row.role,
    status: row.status
  }
  formVisible.value = true
}

function validate() {
  errors.value = {}
  if (!editingId.value && form.value.username.trim().length < 3) {
    errors.value.username = '登录名至少 3 个字符'
  }
  if (!editingId.value && form.value.password.length < 6) {
    errors.value.password = '初始密码至少 6 位'
  }
  if (editingId.value && form.value.password && form.value.password.length < 6) {
    errors.value.password = '新密码至少 6 位'
  }
  return Object.keys(errors.value).length === 0
}

async function submit() {
  if (!validate()) return
  try {
    if (editingId.value) {
      const payload = {
        real_name: form.value.real_name,
        role: form.value.role,
        status: form.value.status
      }
      // 只有填了才提交密码字段
      if (form.value.password) payload.password = form.value.password
      await updateUser(editingId.value, payload)
      ui.success('用户已更新')
    } else {
      await createUser({
        username: form.value.username.trim(),
        password: form.value.password,
        real_name: form.value.real_name,
        role: form.value.role
      })
      ui.success('用户已创建')
    }
    formVisible.value = false
    load()
  } catch (e) {
    ui.error(e.message || '保存失败')
  }
}

// ---------- 删除 ----------
const confirmVisible = ref(false)
const pending = ref(null)

function askDelete(row) {
  pending.value = row
  confirmVisible.value = true
}

async function confirmDelete() {
  try {
    await deleteUser(pending.value.id)
    ui.success('用户已删除')
    load()
  } catch (e) {
    ui.error(e.message || '删除失败')
  }
}
</script>

<template>
  <section>
    <div class="toolbar">
      <input
        v-model="filters.q"
        class="input search"
        placeholder="搜索登录名或姓名"
        @keyup.enter="search"
      />
      <button class="btn btn-default" type="button" @click="search">查询</button>
      <div class="spacer"></div>
      <button class="btn btn-primary" type="button" @click="openCreate">新增用户</button>
    </div>

    <div class="table-wrap">
      <div v-if="loading" class="loading">加载中…</div>
      <template v-else>
        <table v-if="rows.length" class="table">
          <thead>
            <tr>
              <th>ID</th>
              <th>登录名</th>
              <th>姓名</th>
              <th>角色</th>
              <th>状态</th>
              <th>创建时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.id">
              <td class="num">{{ row.id }}</td>
              <td>{{ row.username }}</td>
              <td>{{ row.real_name || '-' }}</td>
              <td>
                <span class="role-tag" :class="`role-${row.role}`">{{ ROLE_LABELS[row.role] || row.role }}</span>
              </td>
              <td>{{ row.status === 'active' ? '正常' : '已禁用' }}</td>
              <td class="num">{{ row.created_at ? row.created_at.replace('T', ' ').slice(0, 16) : '-' }}</td>
              <td class="actions">
                <button class="btn-text" type="button" @click="openEdit(row)">编辑</button>
                <button class="btn-text danger" type="button" @click="askDelete(row)">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else class="empty">暂无用户记录</div>
      </template>
    </div>

    <div v-if="!loading && total > 0" class="pagination">
      <span class="page-info">共 {{ total }} 条</span>
      <button type="button" :disabled="page === 1" @click="goto(page - 1)">上一页</button>
      <button v-for="p in visiblePages" :key="p" type="button" :class="{ active: p === page }" @click="goto(p)">
        {{ p }}
      </button>
      <button type="button" :disabled="page === totalPages" @click="goto(page + 1)">下一页</button>
    </div>

    <!-- 新增 / 编辑弹窗 -->
    <div v-if="formVisible" class="dialog-mask" @click.self="formVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          {{ editingId ? '编辑用户' : '新增用户' }}
          <button class="btn-text" type="button" @click="formVisible = false">关闭</button>
        </div>
        <div class="dialog-body">
          <div class="form-grid">
            <div class="form-row">
              <label>登录名 *</label>
              <input
                v-model="form.username"
                class="input"
                placeholder="至少 3 个字符"
                :disabled="!!editingId"
              />
              <span v-if="errors.username" class="field-error">{{ errors.username }}</span>
            </div>
            <div class="form-row">
              <label>姓名</label>
              <input v-model="form.real_name" class="input" placeholder="选填" />
            </div>
            <div class="form-row">
              <label>角色</label>
              <select v-model="form.role" class="select">
                <option value="root">超级管理员</option>
                <option value="teacher">教师</option>
                <option value="monitor">班长</option>
                <option value="student">同学</option>
              </select>
            </div>
            <div class="form-row">
              <label>状态</label>
              <select v-model="form.status" class="select">
                <option value="active">正常</option>
                <option value="disabled">禁用</option>
              </select>
            </div>
            <div class="form-row">
              <label>{{ editingId ? '新密码' : '初始密码 *' }}</label>
              <input v-model="form.password" class="input" type="password" placeholder="至少 6 位" />
              <span v-if="errors.password" class="field-error">{{ errors.password }}</span>
            </div>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="btn btn-default" type="button" @click="formVisible = false">取消</button>
          <button class="btn btn-primary" type="button" @click="submit">保存</button>
        </div>
      </div>
    </div>

    <ConfirmDialog
      v-model="confirmVisible"
      title="删除确认"
      :message="`确定删除用户「${pending?.username || ''}」吗？`"
      @confirm="confirmDelete"
    />
  </section>
</template>
