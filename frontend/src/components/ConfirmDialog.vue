<script setup>
defineProps({
  modelValue: { type: Boolean, default: false },
  title: { type: String, default: '确认操作' },
  message: { type: String, default: '' },
  confirmText: { type: String, default: '确定删除' },
  cancelText: { type: String, default: '取消' }
})

const emit = defineEmits(['update:modelValue', 'confirm'])

const close = () => emit('update:modelValue', false)
</script>

<template>
  <div v-if="modelValue" class="dialog-mask" @click.self="close">
    <div class="dialog dialog-sm">
      <div class="dialog-header">{{ title }}</div>
      <div class="dialog-body">
        <p class="dialog-message">{{ message }}</p>
      </div>
      <div class="dialog-footer">
        <button class="btn btn-default" type="button" @click="close">{{ cancelText }}</button>
        <button class="btn btn-danger" type="button" @click="emit('confirm')">{{ confirmText }}</button>
      </div>
    </div>
  </div>
</template>
