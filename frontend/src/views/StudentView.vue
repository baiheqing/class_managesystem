<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import { createStudent, deleteStudent, getStudentDetail, listStudents, updateStudent } from '@/api/students'
import { usePermission } from '@/composables/usePermission'
import { useUiStore } from '@/stores/ui'
import { attendanceStatusLabel, genderLabel, studentStatusLabel } from '@/utils/labels'

const ui = useUiStore()
const { can } = usePermission()

const filters = reactive({ q: '', gender: '', status: '' })
const page = ref(1)
const pageSize = 10
const rows = ref([])
const total = ref(0)
const loading = ref(false)

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

// 页码窗口：当前页前后各 2 页，最多 5 个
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
    if (filters.gender) params.gender = filters.gender
    if (filters.status) params.status = filters.status
    const data = await listStudents(params)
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

function blankForm() {
  return {
    student_id: '',
    name: '',
    gender: 'male',
    class_name: '计算机2401',
    phone: '',
    email: '',
    dormitory: '',
    enrollment_date: '2024-09-01',
    status: 'active'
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
    student_id: row.student_id,
    name: row.name,
    gender: row.gender,
    class_name: row.class_name,
    phone: row.phone,
    email: row.email,
    dormitory: row.dormitory,
    enrollment_date: row.enrollment_date,
    status: row.status
  })
  clearErrors()
  formVisible.value = true
}

function clearErrors() {
  Object.keys(errors).forEach((k) => delete errors[k])
}

function validate() {
  clearErrors()
  if (!form.student_id.trim()) errors.student_id = '学号不能为空'
  if (!form.name.trim()) errors.name = '姓名不能为空'
  if (!form.enrollment_date) errors.enrollment_date = '入学日期不能为空'
  if (form.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) errors.email = '邮箱格式不正确'
  return Object.keys(errors).length === 0
}

async function submit() {
  if (!validate()) return
  try {
    if (editingId.value) {
      await updateStudent(editingId.value, { ...form })
      ui.success('修改已保存')
    } else {
      await createStudent({ ...form })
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
    const res = await deleteStudent(pending.value.id)
    ui.success(res.detail || '删除成功')
    confirmVisible.value = false
    // 删掉当前页最后一条时回退一页
    if (rows.value.length === 1 && page.value > 1) page.value -= 1
    load()
  } catch (e) {
    ui.error(e.message || '删除失败')
  }
}

// ---------- 详情 ----------
const detailVisible = ref(false)
const detail = ref(null)

async function openDetail(row) {
  detail.value = await getStudentDetail(row.id)
  detailVisible.value = true
}
</script>

<template>
  <section>
    <div class="toolbar">
      <input v-model="filters.q" class="input search" placeholder="搜索学号或姓名" @keyup.enter="search" />
      <select v-model="filters.gender" class="select" @change="search">
        <option value="">全部性别</option>
        <option value="male">男</option>
        <option value="female">女</option>
      </select>
      <select v-model="filters.status" class="select" @change="search">
        <option value="">全部状态</option>
        <option value="active">在读</option>
        <option value="suspended">休学</option>
        <option value="graduated">毕业</option>
      </select>
      <button class="btn btn-default" type="button" @click="search">查询</button>
      <div class="spacer"></div>
      <button v-if="can('write')" class="btn btn-primary" type="button" @click="openCreate">新增学生</button>
    </div>

    <div class="table-wrap">
      <div v-if="loading" class="loading">加载中…</div>
      <template v-else>
        <table v-if="rows.length" class="table">
          <thead>
            <tr>
              <th>学号</th>
              <th>姓名</th>
              <th>性别</th>
              <th>班级</th>
              <th>电话</th>
              <th>邮箱</th>
              <th>宿舍</th>
              <th>学籍状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.id">
              <td class="num">{{ row.student_id }}</td>
              <td>{{ row.name }}</td>
              <td>{{ genderLabel[row.gender] || row.gender }}</td>
              <td>{{ row.class_name }}</td>
              <td>{{ row.phone || '-' }}</td>
              <td>{{ row.email || '-' }}</td>
              <td>{{ row.dormitory || '-' }}</td>
              <td>{{ studentStatusLabel[row.status] || row.status }}</td>
              <td class="actions">
                <button class="btn-text" type="button" @click="openDetail(row)">详情</button>
                <button v-if="can('write')" class="btn-text" type="button" @click="openEdit(row)">编辑</button>
                <button v-if="can('delete')" class="btn-text danger" type="button" @click="askDelete(row)">
                  删除
                </button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else class="empty">暂无学生记录</div>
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
          {{ editingId ? '编辑学生' : '新增学生' }}
          <button class="btn-text" type="button" @click="formVisible = false">关闭</button>
        </div>
        <div class="dialog-body">
          <div class="form-grid">
            <div class="form-row">
              <label>学号 *</label>
              <input v-model="form.student_id" class="input" placeholder="如 20240101" />
              <span v-if="errors.student_id" class="field-error">{{ errors.student_id }}</span>
            </div>
            <div class="form-row">
              <label>姓名 *</label>
              <input v-model="form.name" class="input" placeholder="如 张伟" />
              <span v-if="errors.name" class="field-error">{{ errors.name }}</span>
            </div>
            <div class="form-row">
              <label>性别</label>
              <select v-model="form.gender" class="select">
                <option value="male">男</option>
                <option value="female">女</option>
              </select>
            </div>
            <div class="form-row">
              <label>班级</label>
              <input v-model="form.class_name" class="input" />
            </div>
            <div class="form-row">
              <label>联系电话</label>
              <input v-model="form.phone" class="input" placeholder="选填" />
            </div>
            <div class="form-row">
              <label>电子邮箱</label>
              <input v-model="form.email" class="input" placeholder="选填" />
              <span v-if="errors.email" class="field-error">{{ errors.email }}</span>
            </div>
            <div class="form-row">
              <label>宿舍</label>
              <input v-model="form.dormitory" class="input" placeholder="选填" />
            </div>
            <div class="form-row">
              <label>入学日期 *</label>
              <input v-model="form.enrollment_date" type="date" class="input" />
              <span v-if="errors.enrollment_date" class="field-error">{{ errors.enrollment_date }}</span>
            </div>
            <div class="form-row">
              <label>学籍状态</label>
              <select v-model="form.status" class="select">
                <option value="active">在读</option>
                <option value="suspended">休学</option>
                <option value="graduated">毕业</option>
              </select>
            </div>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="btn btn-default" type="button" @click="formVisible = false">取消</button>
          <button class="btn btn-primary" type="button" @click="submit">保存</button>
        </div>
      </div>
    </div>

    <!-- 详情弹窗 -->
    <div v-if="detailVisible" class="dialog-mask" @click.self="detailVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          学生详情
          <button class="btn-text" type="button" @click="detailVisible = false">关闭</button>
        </div>
        <div class="dialog-body" v-if="detail">
          <p class="dialog-message">
            {{ detail.name }}（{{ detail.student_id }}）· {{ genderLabel[detail.gender] }} · {{ detail.class_name }} ·
            {{ studentStatusLabel[detail.status] }} · {{ detail.dormitory || '暂无宿舍' }}
          </p>
          <div class="detail-block">
            <h4>成绩记录</h4>
            <div class="table-wrap" v-if="detail.scores.length">
              <table class="table">
                <thead>
                  <tr>
                    <th>课程</th>
                    <th>学期</th>
                    <th>分数</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="s in detail.scores" :key="s.id">
                    <td>{{ s.course_name }}</td>
                    <td>{{ s.semester }}</td>
                    <td class="num">{{ s.score }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div v-else class="empty">暂无成绩记录</div>
          </div>
          <div class="detail-block">
            <h4>最近考勤</h4>
            <div class="table-wrap" v-if="detail.attendances.length">
              <table class="table">
                <thead>
                  <tr>
                    <th>日期</th>
                    <th>状态</th>
                    <th>备注</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="a in detail.attendances" :key="a.id">
                    <td class="num">{{ a.date }}</td>
                    <td>{{ attendanceStatusLabel[a.status] || a.status }}</td>
                    <td>{{ a.remark || '-' }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div v-else class="empty">暂无考勤记录</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 删除确认 -->
    <ConfirmDialog
      v-model="confirmVisible"
      title="删除确认"
      :message="`确定删除学生「${pending?.name || ''}」吗？将同时删除其成绩与考勤记录。`"
      @confirm="confirmDelete"
    />
  </section>
</template>
