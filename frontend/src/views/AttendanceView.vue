<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import { createAttendance, deleteAttendance, listAttendances, updateAttendance } from '@/api/attendances'
import { listStudents } from '@/api/students'
import { usePermission } from '@/composables/usePermission'
import { useUiStore } from '@/stores/ui'
import { attendanceStatusLabel } from '@/utils/labels'

const { can } = usePermission()

const ui = useUiStore()

const statusOptions = ['present', 'late', 'early_leave', 'leave', 'absent']

const filters = reactive({ student_id: '', status: '', date_from: '', date_to: '' })
const page = ref(1)
const pageSize = 10
const rows = ref([])
const total = ref(0)
const loading = ref(false)
const students = ref([])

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
    // 空筛选参数不发请求，避免后端枚举/日期校验报 422
    const params = { page: page.value, page_size: pageSize }
    if (filters.student_id) params.student_id = filters.student_id
    if (filters.status) params.status = filters.status
    if (filters.date_from) params.date_from = filters.date_from
    if (filters.date_to) params.date_to = filters.date_to
    const data = await listAttendances(params)
    rows.value = data.items
    total.value = data.total
  } catch (e) {
    ui.error(e.message || '加载失败')
  } finally {
    loading.value = false
  }
}

async function loadStudents() {
  const data = await listStudents({ page: 1, page_size: 100 })
  students.value = data.items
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

onMounted(() => {
  loadStudents()
  load()
})

// ---------- 新增 / 编辑 ----------
const formVisible = ref(false)
const editingId = ref(null)
const errors = reactive({})

function today() {
  return new Date().toISOString().slice(0, 10)
}

function blankForm() {
  return { student_id: '', date: today(), status: 'present', remark: '' }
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
    student_id: String(row.student_id),
    date: row.date,
    status: row.status,
    remark: row.remark
  })
  clearErrors()
  formVisible.value = true
}

function clearErrors() {
  Object.keys(errors).forEach((k) => delete errors[k])
}

function validate() {
  clearErrors()
  if (!form.student_id) errors.student_id = '请选择学生'
  if (!form.date) errors.date = '考勤日期不能为空'
  return Object.keys(errors).length === 0
}

async function submit() {
  if (!validate()) return
  try {
    if (editingId.value) {
      await updateAttendance(editingId.value, { ...form })
      ui.success('修改已保存')
    } else {
      await createAttendance({ ...form })
      ui.success('登记成功')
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
    const res = await deleteAttendance(pending.value.id)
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
      <select v-model="filters.student_id" class="select" @change="search">
        <option value="">全部学生</option>
        <option v-for="s in students" :key="s.id" :value="String(s.id)">{{ s.name }}（{{ s.student_id }}）</option>
      </select>
      <select v-model="filters.status" class="select" @change="search">
        <option value="">全部状态</option>
        <option v-for="st in statusOptions" :key="st" :value="st">{{ attendanceStatusLabel[st] }}</option>
      </select>
      <label class="form-label">从</label>
      <input v-model="filters.date_from" type="date" class="input" @change="search" />
      <label class="form-label">到</label>
      <input v-model="filters.date_to" type="date" class="input" @change="search" />
      <button class="btn btn-default" type="button" @click="search">查询</button>
      <div class="spacer"></div>
      <button v-if="can('write')" class="btn btn-primary" type="button" @click="openCreate">登记考勤</button>
    </div>

    <div class="table-wrap">
      <div v-if="loading" class="loading">加载中…</div>
      <template v-else>
        <table v-if="rows.length" class="table">
          <thead>
            <tr>
              <th>日期</th>
              <th>学号</th>
              <th>姓名</th>
              <th>状态</th>
              <th>备注</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.id">
              <td class="num">{{ row.date }}</td>
              <td class="num">{{ row.student_no }}</td>
              <td>{{ row.student_name }}</td>
              <td>{{ attendanceStatusLabel[row.status] || row.status }}</td>
              <td>{{ row.remark || '-' }}</td>
              <td class="actions">
                <button v-if="can('write')" class="btn-text" type="button" @click="openEdit(row)">编辑</button>
                <button v-if="can('delete')" class="btn-text danger" type="button" @click="askDelete(row)">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else class="empty">暂无考勤记录</div>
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
          {{ editingId ? '编辑考勤' : '登记考勤' }}
          <button class="btn-text" type="button" @click="formVisible = false">关闭</button>
        </div>
        <div class="dialog-body">
          <div class="form-grid">
            <div class="form-row full">
              <label>学生 *</label>
              <select v-model="form.student_id" class="select">
                <option value="">请选择学生</option>
                <option v-for="s in students" :key="s.id" :value="String(s.id)">{{ s.name }}（{{ s.student_id }}）</option>
              </select>
              <span v-if="errors.student_id" class="field-error">{{ errors.student_id }}</span>
            </div>
            <div class="form-row">
              <label>考勤日期 *</label>
              <input v-model="form.date" type="date" class="input" />
              <span v-if="errors.date" class="field-error">{{ errors.date }}</span>
            </div>
            <div class="form-row">
              <label>考勤状态</label>
              <select v-model="form.status" class="select">
                <option v-for="st in statusOptions" :key="st" :value="st">{{ attendanceStatusLabel[st] }}</option>
              </select>
            </div>
            <div class="form-row full">
              <label>备注</label>
              <input v-model="form.remark" class="input" placeholder="选填" />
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
      :message="`确定删除「${pending?.student_name || ''} ${pending?.date || ''}」的考勤记录吗？`"
      @confirm="confirmDelete"
    />
  </section>
</template>
