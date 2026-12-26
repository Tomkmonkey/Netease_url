<script setup>
import { onBeforeUnmount, ref, watch } from 'vue';

const props = defineProps({
  open: { type: Boolean, default: false },
  label: { type: String, default: '' },
  variant: { type: String, default: 'modal' }, // 'modal' | 'drawer'
});

const emit = defineEmits(['close']);
const dialogRef = ref(null);
let previousOverflow = '';
let locked = false;

function lockScroll(shouldLock) {
  const root = document.documentElement;
  if (shouldLock && !locked) {
    previousOverflow = root.style.overflow;
    root.style.overflow = 'hidden';
    root.classList.add('dialog-open');
    locked = true;
  } else if (!shouldLock && locked) {
    root.style.overflow = previousOverflow || '';
    root.classList.remove('dialog-open');
    locked = false;
  }
}

function sync(open) {
  const el = dialogRef.value;
  if (!el) return;
  if (open) {
    lockScroll(true);
    if (!el.open) {
      if (typeof el.showModal === 'function') el.showModal();
      else el.setAttribute('open', '');
    }
  } else {
    if (el.open) {
      if (typeof el.close === 'function') el.close();
      else el.removeAttribute('open');
    }
    lockScroll(false);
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
  lockScroll(false);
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
    :class="variant === 'drawer' ? 'base-drawer' : 'base-modal'"
    :aria-label="label"
    @cancel="onCancel"
    @click="onBackdropClick"
  >
    <slot />
  </dialog>
</template>
