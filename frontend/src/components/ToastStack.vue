<script setup>
import AppIcon from './AppIcon.vue';
import { useToast } from '../composables/useToast';

const { toasts, dismiss } = useToast();
const iconByType = {
  success: 'check-circle',
  error: 'alert-circle',
  info: 'info',
};
</script>

<template>
  <div class="toast-stack" aria-live="polite" aria-atomic="false">
    <TransitionGroup name="toast">
      <div
        v-for="toast in toasts"
        :key="toast.id"
        class="toast"
        :class="`is-${toast.type}`"
        role="status"
      >
        <AppIcon :name="iconByType[toast.type] || 'info'" :size="17" class="toast-icon" />
        <span class="toast-msg" :title="toast.message">{{ toast.message }}</span>
        <button type="button" class="toast-close" aria-label="关闭提示" @click="dismiss(toast.id)">
          <AppIcon name="x" :size="14" :stroke-width="2.25" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-stack {
  position: fixed;
  left: 50%;
  bottom: calc(24px + env(safe-area-inset-bottom));
  z-index: 100;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  width: max-content;
  max-width: calc(100vw - 32px);
  transform: translateX(-50%);
  pointer-events: none;
}

.toast {
  pointer-events: auto;
  display: flex;
  align-items: flex-start;
  gap: 9px;
  max-width: min(460px, calc(100vw - 32px));
  padding: 11px 10px 11px 14px;
  border-radius: 15px;
  background: var(--ink);
  color: #fbf8f2;
  font-size: 13.5px;
  line-height: 1.5;
  box-shadow:
    0 12px 32px rgba(23, 19, 14, 0.24),
    0 2px 6px rgba(23, 19, 14, 0.14);
}

.toast-icon {
  flex: none;
  margin-top: 2px;
  color: #e6d9c2;
}

.toast.is-success .toast-icon {
  color: #92d6a8;
}

.toast.is-error .toast-icon {
  color: #ffae9b;
}

.toast-msg {
  display: -webkit-box;
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  overflow-wrap: anywhere;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
}

.toast-close {
  display: grid;
  place-items: center;
  flex: none;
  width: 24px;
  height: 24px;
  margin: -2px 0;
  padding: 0;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: rgba(251, 248, 242, 0.6);
  cursor: pointer;
  transition:
    background-color 0.16s ease,
    color 0.16s ease;
}

.toast-close:hover {
  background: rgba(251, 248, 242, 0.12);
  color: #ffffff;
}

.toast-close:focus-visible {
  outline: 2px solid #fbf8f2;
  outline-offset: 1px;
}

.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 0.22s ease,
    transform 0.22s cubic-bezier(0.22, 0.8, 0.36, 1);
}

.toast-enter-from {
  opacity: 0;
  transform: translateY(10px) scale(0.97);
}

.toast-leave-to {
  opacity: 0;
  transform: translateY(6px) scale(0.97);
}

.toast-move {
  transition: transform 0.22s ease;
}

@media (max-width: 640px) {
  .toast-stack {
    bottom: calc(16px + env(safe-area-inset-bottom));
  }
}
</style>
