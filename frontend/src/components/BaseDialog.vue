<script setup>
import { onBeforeUnmount, ref, watch } from 'vue';
import { lockPageScroll, unlockPageScroll } from '../lib/scrollLock';

const props = defineProps({
  open: { type: Boolean, default: false },
  label: { type: String, default: '' },
  variant: { type: String, default: 'modal' }, // 'modal' | 'drawer'
  compact: { type: Boolean, default: false },
});

const emit = defineEmits(['close']);
const dialogRef = ref(null);
let scrollLocked = false;

function acquireLock() {
  if (scrollLocked) return;
  lockPageScroll();
  scrollLocked = true;
}

function releaseLock() {
  if (!scrollLocked) return;
  unlockPageScroll();
  scrollLocked = false;
}

function sync(open) {
  const el = dialogRef.value;
  if (!el) return;
  if (open) {
    acquireLock();
    if (!el.open) {
      if (typeof el.showModal === 'function') el.showModal();
      else el.setAttribute('open', '');
    }
  } else {
    if (el.open) {
      if (typeof el.close === 'function') el.close();
      else el.removeAttribute('open');
    }
    releaseLock();
  }
}

watch(
  () => props.open,
  (open) => sync(open),
  { immediate: true, flush: 'post' },
);

onBeforeUnmount(() => {
  const el = dialogRef.value;
  if (el?.open) el.close?.();
  releaseLock();
});

function onCancel(event) {
  event.preventDefault();
  emit('close');
}

function onBackdropClick(event) {
  if (event.target === dialogRef.value) emit('close');
}
</script>

<template>
  <dialog
    ref="dialogRef"
    class="base-dialog"
    :class="[variant === 'drawer' ? 'base-drawer' : 'base-modal', { 'is-compact': compact }]"
    :aria-label="label"
    @cancel="onCancel"
    @click="onBackdropClick"
  >
    <slot />
  </dialog>
</template>
