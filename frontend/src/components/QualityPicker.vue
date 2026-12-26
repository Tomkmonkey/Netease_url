<script setup>
import { nextTick, ref } from 'vue';
import { QUALITIES } from '../lib/qualities';

const props = defineProps({
  modelValue: { type: String, required: true },
});

const emit = defineEmits(['update:modelValue']);
const groupRef = ref(null);

function select(id) {
  if (id !== props.modelValue) emit('update:modelValue', id);
}

function onKeydown(event) {
  const keys = ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp'];
  if (!keys.includes(event.key)) return;
  event.preventDefault();

  const direction = event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : -1;
  const currentIndex = QUALITIES.findIndex((quality) => quality.id === props.modelValue);
  const nextIndex = (currentIndex + direction + QUALITIES.length) % QUALITIES.length;
  const next = QUALITIES[nextIndex];
  select(next.id);

  nextTick(() => {
    groupRef.value?.querySelector(`[data-quality="${next.id}"]`)?.focus();
  });
}
</script>

<template>
  <div
    ref="groupRef"
    class="quality-row"
    role="radiogroup"
    aria-label="下载音质"
    @keydown="onKeydown"
  >
    <span class="quality-label" aria-hidden="true">音质</span>
    <div class="quality-options">
      <button
        v-for="quality in QUALITIES"
        :key="quality.id"
        type="button"
        role="radio"
        class="quality-chip"
        :class="{ 'is-selected': modelValue === quality.id }"
        :data-quality="quality.id"
        :aria-checked="modelValue === quality.id"
        :tabindex="modelValue === quality.id ? 0 : -1"
        @click="select(quality.id)"
      >
        <span class="chip-format">{{ quality.format }}</span>
        <span class="chip-detail">{{ quality.detail }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.quality-row {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-top: 30px;
}

.quality-label {
  flex: none;
  width: 31px;
  font-size: 13px;
  font-weight: 400;
  line-height: 16px;
  color: #746b5e;
  white-space: nowrap;
}

.quality-options {
  display: flex;
  align-items: center;
  gap: 10px;
}

.quality-chip {
  display: inline-flex;
  align-items: center;
  justify-content: flex-start;
  gap: 7px;
  height: 36px;
  padding: 0 16px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--surface);
  color: var(--muted);
  font-family: inherit;
  white-space: nowrap;
  cursor: pointer;
  user-select: none;
  transition:
    background-color 0.18s ease,
    border-color 0.18s ease,
    color 0.18s ease,
    transform 0.12s ease,
    box-shadow 0.18s ease;
}

.chip-format {
  display: inline-block;
  margin-right: -0.5px; /* offset trailing letter-spacing so widths match the design */
  font-size: 13px;
  font-weight: 500;
  line-height: 16px;
  letter-spacing: 0.5px;
  color: var(--muted);
  transition: color 0.18s ease;
}

.chip-detail {
  font-size: 12px;
  font-weight: 400;
  line-height: 14px;
  color: var(--muted-2);
  transition: color 0.18s ease;
}

.quality-chip.is-selected {
  background: var(--ink);
  border-color: var(--ink);
  box-shadow: 0 2px 6px rgba(23, 19, 14, 0.12);
}

.quality-chip.is-selected .chip-format {
  color: #ffffff;
  font-weight: 600;
}

.quality-chip.is-selected .chip-detail {
  color: var(--on-dark-muted);
}

@media (hover: hover) {
  .quality-chip:not(.is-selected):hover {
    border-color: var(--line-strong);
    background: var(--surface-warm);
  }

  .quality-chip.is-selected:hover {
    background: var(--ink-soft);
    border-color: var(--ink-soft);
  }
}

.quality-chip:active {
  transform: scale(0.98);
}

.quality-chip:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}

@media (max-width: 560px) {
  .quality-row {
    flex-direction: column;
    gap: 9px;
    width: 100%;
    margin-top: 22px;
  }

  .quality-label {
    width: auto;
    font-size: 12px;
    line-height: 16px;
  }

  .quality-options {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
    width: 100%;
  }

  .quality-chip {
    flex-direction: column;
    justify-content: center;
    align-items: center;
    gap: 3px;
    width: 100%;
    height: 52px;
    padding: 0 6px;
    border-radius: 16px;
  }

  .chip-format {
    margin-right: 0;
    font-size: 13px;
    line-height: 15px;
  }

  .chip-detail {
    font-size: 11px;
    line-height: 13px;
  }
}
</style>
