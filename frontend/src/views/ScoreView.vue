<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import ConfirmDialog from '@/components/ConfirmDialog.vue'
import { createScore, deleteScore, listScores, scoreStats, updateScore } from '@/api/scores'
import { listStudents } from '@/api/students'
import { usePermission } from '@/composables/usePermission'
import { useUiStore } from '@/stores/ui'
import { examTypeLabel } from '@/utils/labels'

const { can } = usePermission()

const ui = useUiStore()

// 课程与学期为界面固定选项（阶段二如后端提供字典接口再改为动态获取）
const courseOptions = ['高等数学', '线性代数', '大学英语', '数据结构', '计算机组成原理']
const semesterOptions = ['2024-2025-1', '2024-2025-2']

const filters = reactive({ student_id: '', course_name: '', semester: '' })
const page = ref(1)
const pageSize = 10
const rows = ref([])
const total = ref(0)
const loading = ref(false)
const stats = ref({ avg: 0, max: 0, min: 0, count: 0 })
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
    const params = {}
    if (filters.student_id) params.student_id = filters.student_id
    if (filters.course_name) params.course_name = filters.course_name
    if (filters.semester) params.semester = filters.semester
    const [data, stat] = await Promise.all([
      listScores({ ...params, page: page.value, page_size: pageSize }),
      scoreStats(params)
    ])
    rows.value = data.items
    total.value = data.total
    stats.value = stat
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

function blankForm() {
  return { student_id: '', course_name: courseOptions[0], semester: semesterOptions[0], score: '', exam_type: 'exam' }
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
    course_name: row.course_name,
    semester: row.semester,
    score: String(row.score),
    exam_type: row.exam_type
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
  if (!form.course_name.trim()) errors.course_name = '课程名称不能为空'
  if (!form.semester.trim()) errors.semester = '学期不能为空'
  const score = Number(form.score)
  if (form.score === '' || Number.isNaN(score)) errors.score = '分数不能为空'
  else if (score < 0 || score > 100) errors.score = '分数需在 0 到 100 之间'
  return Object.keys(errors).length === 0
}

async function submit() {
  if (!validate()) return
  try {
    const payload = { ...form, score: Number(form.score) }
    if (editingId.value) {
      await updateScore(editingId.value, payload)
      ui.success('修改已保存')
    } else {
      await createScore(payload)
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
    const res = await deleteScore(pending.value.id)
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
      <select v-model="filters.course_name" class="select" @change="search">
        <option value="">全部课程</option>
        <option v-for="c in courseOptions" :key="c" :value="c">{{ c }}</option>
      </select>
      <select v-model="filters.semester" class="select" @change="search">
        <option value="">全部学期</option>
        <option v-for="sem in semesterOptions" :key="sem" :value="sem">{{ sem }}</option>
      </select>
      <button class="btn btn-default" type="button" @click="search">查询</button>
      <div class="spacer"></div>
      <button v-if="can('write')" class="btn btn-primary" type="button" @click="openCreate">录入成绩</button>
    </div>

    <div class="table-wrap">
      <div class="stats-line">
        <span>平均分：<strong>{{ stats.avg }}</strong></span>
        <span>最高分：<strong>{{ stats.max }}</strong></span>
        <span>最低分：<strong>{{ stats.min }}</strong></span>
        <span>记录数：<strong>{{ stats.count }}</strong></span>
      </div>
      <div v-if="loading" class="loading">加载中…</div>
      <template v-else>
        <table v-if="rows.length" class="table">
          <thead>
            <tr>
              <th>学号</th>
              <th>姓名</th>
              <th>课程</th>
              <th>学期</th>
              <th>分数</th>
              <th>考试类型</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.id">
              <td class="num">{{ row.student_no }}</td>
              <td>{{ row.student_name }}</td>
              <td>{{ row.course_name }}</td>
              <td>{{ row.semester }}</td>
              <td class="num">{{ row.score }}</td>
              <td>{{ examTypeLabel[row.exam_type] || row.exam_type }}</td>
              <td class="actions">
                <button v-if="can('write')" class="btn-text" type="button" @click="openEdit(row)">编辑</button>
                <button v-if="can('delete')" class="btn-text danger" type="button" @click="askDelete(row)">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else class="empty">暂无成绩记录</div>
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
          {{ editingId ? '编辑成绩' : '录入成绩' }}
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
              <label>课程名称 *</label>
              <input v-model="form.course_name" class="input" list="course-options" />
              <datalist id="course-options">
                <option v-for="c in courseOptions" :key="c" :value="c" />
              </datalist>
              <span v-if="errors.course_name" class="field-error">{{ errors.course_name }}</span>
            </div>
            <div class="form-row">
              <label>学期 *</label>
              <input v-model="form.semester" class="input" list="semester-options" placeholder="如 2024-2025-1" />
              <datalist id="semester-options">
                <option v-for="sem in semesterOptions" :key="sem" :value="sem" />
              </datalist>
              <span v-if="errors.semester" class="field-error">{{ errors.semester }}</span>
            </div>
            <div class="form-row">
              <label>分数 *</label>
              <input v-model="form.score" type="number" min="0" max="100" step="0.1" class="input" />
              <span v-if="errors.score" class="field-error">{{ errors.score }}</span>
            </div>
            <div class="form-row">
              <label>考试类型</label>
              <select v-model="form.exam_type" class="select">
                <option value="exam">考试</option>
                <option value="assessment">考查</option>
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

    <!-- 删除确认 -->
    <ConfirmDialog
      v-model="confirmVisible"
      title="删除确认"
      :message="`确定删除「${pending?.student_name || ''} ${pending?.course_name || ''}」的成绩记录吗？`"
      @confirm="confirmDelete"
    />
  </section>
</template>
