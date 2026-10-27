<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import { createActivity, deleteActivity, listActivities, updateActivity } from '@/api/activities'
import { useUiStore } from '@/stores/ui'
import { usePermission } from '@/composables/usePermission'
import { activityCategoryLabel, activityStatusLabel } from '@/utils/labels'

const { can } = usePermission()

const ui = useUiStore()

const categoryOptions = ['meeting', 'league', 'volunteer', 'contest', 'sports']
const statusOptions = ['planned', 'ongoing', 'done', 'cancelled']

const filters = reactive({ q: '', category: '', status: '' })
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
    // 空筛选参数不发请求，避免后端枚举校验报 422
    const params = { page: page.value, page_size: pageSize }
    if (filters.q) params.q = filters.q
    if (filters.category) params.category = filters.category
    if (filters.status) params.status = filters.status
    const data = await listActivities(params)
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
const errors = reactive({})

function today() {
  return new Date().toISOString().slice(0, 10)
}

function blankForm() {
  return {
    title: '',
    category: 'meeting',
    date: today(),
    location: '',
    organizer: '',
    status: 'planned',
    description: ''
  }
}

const form = reactive(blankForm())

function openCreate() {
  editingId.value = null
  Object.assign(form, blankForm())
  clearErrors()
  formVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  Object.assign(form, {
    title: row.title,
    category: row.category,
    date: row.date,
    location: row.location,
    organizer: row.organizer,
    status: row.status,
    description: row.description
  })
  clearErrors()
  formVisible.value = true
}

function clearErrors() {
  Object.keys(errors).forEach((k) => delete errors[k])
}

function validate() {
  clearErrors()
  if (!form.title.trim()) errors.title = '活动标题不能为空'
  if (!form.date) errors.date = '活动日期不能为空'
  return Object.keys(errors).length === 0
}

async function submit() {
  if (!validate()) return
  try {
    if (editingId.value) {
      await updateActivity(editingId.value, { ...form })
      ui.success('修改已保存')
    } else {
      await createActivity({ ...form })
      ui.success('新增成功')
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
    const res = await deleteActivity(pending.value.id)
    ui.success(res.detail || '删除成功')
    confirmVisible.value = false
    if (rows.value.length === 1 && page.value > 1) page.value -= 1
    load()
  } catch (e) {
    ui.error(e.message || '删除失败')
  }
}
</script>

<template>
  <section>
    <div class="toolbar">
      <input v-model="filters.q" class="input search" placeholder="搜索活动标题" @keyup.enter="search" />
      <select v-model="filters.category" class="select" @change="search">
        <option value="">全部类型</option>
        <option v-for="c in categoryOptions" :key="c" :value="c">{{ activityCategoryLabel[c] }}</option>
      </select>
      <select v-model="filters.status" class="select" @change="search">
        <option value="">全部状态</option>
        <option v-for="st in statusOptions" :key="st" :value="st">{{ activityStatusLabel[st] }}</option>
      </select>
      <button class="btn btn-default" type="button" @click="search">查询</button>
      <div class="spacer"></div>
      <button v-if="can('write')" class="btn btn-primary" type="button" @click="openCreate">新增活动</button>
    </div>

    <div class="table-wrap">
      <div v-if="loading" class="loading">加载中…</div>
      <template v-else>
        <table v-if="rows.length" class="table">
          <thead>
            <tr>
              <th>标题</th>
              <th>类型</th>
              <th>日期</th>
              <th>地点</th>
              <th>负责人</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.id">
              <td>{{ row.title }}</td>
              <td>{{ activityCategoryLabel[row.category] || row.category }}</td>
              <td class="num">{{ row.date }}</td>
              <td>{{ row.location || '-' }}</td>
              <td>{{ row.organizer || '-' }}</td>
              <td>{{ activityStatusLabel[row.status] || row.status }}</td>
              <td class="actions">
                <button v-if="can('write')" class="btn-text" type="button" @click="openEdit(row)">编辑</button>
                <button v-if="can('delete')" class="btn-text danger" type="button" @click="askDelete(row)">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else class="empty">暂无活动记录</div>
      </template>
    </div>

    <div v-if="!loading && total > 0" class="pagination">
      <span class="page-info">共 {{ total }} 条</span>
      <button type="button" :disabled="page === 1" @click="goto(page - 1)">上一页</button>
      <button
        v-for="p in visiblePages"
        :key="p"
        type="button"
        :class="{ active: p === page }"
        @click="goto(p)"
      >
        {{ p }}
      </button>
      <button type="button" :disabled="page === totalPages" @click="goto(page + 1)">下一页</button>
    </div>

    <!-- 新增 / 编辑弹窗 -->
    <div v-if="formVisible" class="dialog-mask" @click.self="formVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          {{ editingId ? '编辑活动' : '新增活动' }}
          <button class="btn-text" type="button" @click="formVisible = false">关闭</button>
        </div>
        <div class="dialog-body">
          <div class="form-grid">
            <div class="form-row full">
              <label>活动标题 *</label>
              <input v-model="form.title" class="input" placeholder="如 新学期班会" />
              <span v-if="errors.title" class="field-error">{{ errors.title }}</span>
            </div>
            <div class="form-row">
              <label>活动类型</label>
              <select v-model="form.category" class="select">
                <option v-for="c in categoryOptions" :key="c" :value="c">{{ activityCategoryLabel[c] }}</option>
              </select>
            </div>
            <div class="form-row">
              <label>活动日期 *</label>
              <input v-model="form.date" type="date" class="input" />
              <span v-if="errors.date" class="field-error">{{ errors.date }}</span>
            </div>
            <div class="form-row">
              <label>地点</label>
              <input v-model="form.location" class="input" placeholder="选填" />
            </div>
            <div class="form-row">
              <label>负责人</label>
              <input v-model="form.organizer" class="input" placeholder="选填" />
            </div>
            <div class="form-row">
              <label>状态</label>
              <select v-model="form.status" class="select">
                <option v-for="st in statusOptions" :key="st" :value="st">{{ activityStatusLabel[st] }}</option>
              </select>
            </div>
            <div class="form-row full">
              <label>活动描述</label>
              <textarea v-model="form.description" class="textarea" placeholder="选填"></textarea>
            </div>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="btn btn-default" type="button" @click="formVisible = false">取消</button>
          <button class="btn btn-primary" type="button" @click="submit">保存</button>
        </div>
      </div>
    </div>

    <!-- 删除确认 -->
    <ConfirmDialog
      v-model="confirmVisible"
      title="删除确认"
      :message="`确定删除活动「${pending?.title || ''}」吗？`"
      @confirm="confirmDelete"
    />
  </section>
</template>
