<script setup>
import { onBeforeUnmount, onMounted, ref, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: { type: Object, required: true },
  height: { type: String, default: '320px' }
})

const container = ref(null)
let chart = null
let observer = null

const render = () => {
  if (chart) chart.setOption(props.option, { notMerge: true })
}

onMounted(async () => {
  await nextTick()
  chart = echarts.init(container.value)
  render()
  // 容器尺寸变化（含窗口 resize）时自适应重绘
  observer = new ResizeObserver(() => {
    if (chart) chart.resize()
  })
  observer.observe(container.value)
})

watch(() => props.option, render, { deep: true })

onBeforeUnmount(() => {
  if (observer) observer.disconnect()
  if (chart) chart.dispose()
  chart = null
})
</script>

<template>
  <div ref="container" class="base-chart" :style="{ height }"></div>
</template>
