<script setup>
import { computed, onMounted, ref } from 'vue'
import BaseChart from '@/components/BaseChart.vue'
import StatCard from '@/components/StatCard.vue'
import { dashboardStats } from '@/api/dashboard'
import { attendanceStatusLabel, genderLabel } from '@/utils/labels'

const stats = ref(null)
const loading = ref(true)

onMounted(async () => {
  try {
    stats.value = await dashboardStats()
  } finally {
    loading.value = false
  }
})

const cards = computed(() => {
  if (!stats.value) return []
  const c = stats.value.cards
  return [
    { label: '学生总数', value: c.total, hint: `在读 ${c.active} 人` },
    { label: '男女比例', value: `${c.male} : ${c.female}`, hint: '男 : 女' },
    { label: '平均分', value: c.avg_score, hint: '全部成绩' },
    { label: '本周出勤率', value: `${Math.round(c.week_attendance_rate * 100)}%`, hint: '本周考勤' },
    { label: '班级活动', value: c.activities_total, hint: '累计场次' }
  ]
})

const hasData = computed(() => stats.value && stats.value.cards.total > 0)

// 冷色主导的图表色板，与全局强调色 #0e7490 对齐
const palette = ['#0e7490', '#0ea5e9', '#0d9488', '#d97706', '#dc2626', '#7c3aed', '#64748b']

// 成绩分布（柱状图）
const scoreDistOption = computed(() => ({
  color: palette,
  tooltip: { trigger: 'axis' },
  grid: { left: 44, right: 20, top: 28, bottom: 32 },
  xAxis: { type: 'category', data: (stats.value?.score_distribution || []).map((i) => i.range) },
  yAxis: { type: 'value', minInterval: 1 },
  series: [
    {
      type: 'bar',
      data: (stats.value?.score_distribution || []).map((i) => i.count),
      barMaxWidth: 44,
      itemStyle: { borderRadius: [4, 4, 0, 0] }
    }
  ]
}))

// 各学期平均分（折线图）
const semesterAvgOption = computed(() => ({
  color: palette,
  tooltip: { trigger: 'axis', valueFormatter: (v) => `${v} 分` },
  grid: { left: 44, right: 20, top: 28, bottom: 32 },
  xAxis: { type: 'category', data: (stats.value?.semester_avg || []).map((i) => i.semester) },
  yAxis: { type: 'value', scale: true },
  series: [
    {
      type: 'line',
      data: (stats.value?.semester_avg || []).map((i) => i.avg),
      smooth: true,
      symbolSize: 8,
      lineStyle: { width: 3 },
      areaStyle: { opacity: 0.12 }
    }
  ]
}))

// 考勤状态占比（环形图）
const attendanceRatioOption = computed(() => ({
  color: ['#059669', '#d97706', '#7c3aed', '#0ea5e9', '#dc2626'],
  tooltip: { trigger: 'item', formatter: '{b}: {c} 人次（{d}%）' },
  legend: { bottom: 0, itemWidth: 12, itemHeight: 12, textStyle: { fontSize: 12 } },
  series: [
    {
      type: 'pie',
      radius: ['42%', '68%'],
      center: ['50%', '44%'],
      avoidLabelOverlap: true,
      itemStyle: { borderRadius: 6, borderColor: '#ffffff', borderWidth: 2 },
      label: { formatter: '{b}\n{d}%' },
      data: (stats.value?.attendance_ratio || []).map((i) => ({
        name: attendanceStatusLabel[i.status] || i.status,
        value: i.count
      }))
    }
  ]
}))

// 学生性别比例（饼图）
const genderRatioOption = computed(() => ({
  color: ['#0e7490', '#db2777'],
  tooltip: { trigger: 'item', formatter: '{b}: {c} 人（{d}%）' },
  legend: { bottom: 0, itemWidth: 12, itemHeight: 12, textStyle: { fontSize: 12 } },
  series: [
    {
      type: 'pie',
      radius: '68%',
      center: ['50%', '44%'],
      itemStyle: { borderRadius: 6, borderColor: '#ffffff', borderWidth: 2 },
      label: { formatter: '{b}\n{d}%' },
      data: (stats.value?.gender_ratio || []).map((i) => ({
        name: genderLabel[i.gender] || i.gender,
        value: i.count
      }))
    }
  ]
}))

// 近 6 个月活动数量（柱状图）
const activityMonthlyOption = computed(() => ({
  color: palette,
  tooltip: { trigger: 'axis' },
  grid: { left: 44, right: 20, top: 28, bottom: 32 },
  xAxis: { type: 'category', data: (stats.value?.activity_monthly || []).map((i) => i.month) },
  yAxis: { type: 'value', minInterval: 1 },
  series: [
    {
      type: 'bar',
      data: (stats.value?.activity_monthly || []).map((i) => i.count),
      barMaxWidth: 44,
      itemStyle: { borderRadius: [4, 4, 0, 0] }
    }
  ]
}))
</script>

<template>
  <section>
    <div v-if="loading" class="loading">数据加载中…</div>

    <template v-else-if="hasData">
      <div class="stat-grid">
        <StatCard v-for="c in cards" :key="c.label" :label="c.label" :value="c.value" :hint="c.hint" />
      </div>

      <div class="chart-grid">
        <div class="card chart-card wide">
          <h3>成绩分布</h3>
          <BaseChart :option="scoreDistOption" height="300px" />
        </div>
        <div class="card chart-card">
          <h3>各学期平均分</h3>
          <BaseChart :option="semesterAvgOption" height="280px" />
        </div>
        <div class="card chart-card">
          <h3>考勤状态占比</h3>
          <BaseChart :option="attendanceRatioOption" height="280px" />
        </div>
        <div class="card chart-card">
          <h3>学生性别比例</h3>
          <BaseChart :option="genderRatioOption" height="280px" />
        </div>
        <div class="card chart-card">
          <h3>近 6 个月活动数量</h3>
          <BaseChart :option="activityMonthlyOption" height="280px" />
        </div>
      </div>
    </template>

    <div v-else class="card empty">暂无数据，请先添加学生或等待种子数据灌入。</div>
  </section>
</template>
