<script setup>
import { ref } from 'vue';
import AppIcon from './AppIcon.vue';

const props = defineProps({
  modelValue: { type: String, default: '' },
  busy: { type: Boolean, default: false },
  busyLabel: { type: String, default: '下载中' },
  placeholder: { type: String, default: '粘贴音乐链接，例如 music.163.com/song?id=…' },
  hasError: { type: Boolean, default: false },
});

const emit = defineEmits(['update:modelValue', 'clear']);
const inputRef = ref(null);

function onInput(event) {
  emit('update:modelValue', event.target.value);
}

function clear() {
  emit('clear');
}

function onKeydown(event) {
  if (event.key === 'Escape' && props.modelValue && !props.busy) {
    event.preventDefault();
    clear();
  }
}

defineExpose({
  focus: () => inputRef.value?.focus(),
  blur: () => inputRef.value?.blur(),
});
</script>

<template>
  <div
    class="search-bar"
    :class="{ 'has-error': hasError, 'is-busy': busy }"
  >
    <span class="search-icon" aria-hidden="true">
      <AppIcon name="link" :size="21" />
    </span>

    <input
      ref="inputRef"
      class="search-input"
      type="text"
      name="music-input"
      :value="modelValue"
      :placeholder="placeholder"
      :aria-invalid="hasError ? 'true' : undefined"
      :aria-describedby="hasError ? 'download-form-error' : undefined"
      aria-label="音乐链接、歌曲 ID 或搜索关键词"
      autocomplete="off"
      autocapitalize="off"
      autocorrect="off"
      spellcheck="false"
      enterkeyhint="go"
      :readonly="busy"
      @input="onInput"
      @keydown="onKeydown"
    />

    <button
      v-if="modelValue && !busy"
      type="button"
      class="clear-btn"
      aria-label="清空输入"
      title="清空"
      @click="clear"
    >
      <AppIcon name="x" :size="14" :stroke-width="2.25" />
    </button>

    <button
      type="submit"
      class="download-btn"
      :class="{ 'is-busy': busy }"
      :disabled="busy"
      :aria-busy="busy ? 'true' : 'false'"
    >
      <span v-if="busy" class="spinner spinner-light" aria-hidden="true"></span>
      <span class="download-btn-label">{{ busy ? busyLabel : '下载' }}</span>
      <AppIcon v-if="!busy" name="arrow-down" :size="18" class="download-btn-icon" />
    </button>
  </div>
</template>

<style scoped>
.search-bar {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  height: 76px;
  /* 1px border + padding puts the icon at x=26 and the button at x=598 (720px bar). */
  padding: 9px 9px 9px 25px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 24px;
  box-shadow: var(--shadow-bar);
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}

/* Soft warm ellipse under the bar, matching the design's blurred shadow layer. */
.search-bar::before {
  content: '';
  position: absolute;
  top: 67px;
  left: 109px;
  z-index: 0;
  width: 500px;
  height: 22px;
  border-radius: 50%;
  background: #3b2a18;
  opacity: 0.16;
  filter: blur(26px);
  pointer-events: none;
}

.search-bar:focus-within {
  border-color: #cbbda7;
  box-shadow:
    0 2px 4px rgba(23, 19, 14, 0.04),
    0 18px 40px rgba(23, 19, 14, 0.07),
    0 0 0 4px rgba(23, 19, 14, 0.045);
}

.search-bar.has-error {
  border-color: #d9a797;
}

.search-icon,
.search-input,
.clear-btn,
.download-btn {
  position: relative;
  z-index: 1;
}

.search-icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 21px;
  height: 21px;
  color: var(--muted-3);
}

.search-input {
  flex: 1 1 auto;
  min-width: 0;
  height: 56px;
  margin: 0;
  padding: 0;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--ink);
  font-family: inherit;
  font-size: 16px;
  font-weight: 400;
  line-height: 1.2;
  text-overflow: ellipsis;
  caret-color: var(--ink);
}

.search-input::placeholder {
  color: var(--muted-2);
  opacity: 1;
}

.search-input:read-only {
  cursor: default;
}

.clear-btn {
  display: grid;
  place-items: center;
  flex: none;
  width: 26px;
  height: 26px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: #f3ede2;
  color: var(--muted-2);
  cursor: pointer;
  transition:
    background-color 0.16s ease,
    color 0.16s ease;
}

@media (hover: hover) {
  .clear-btn:hover {
    background: #e9e0d1;
    color: var(--ink);
  }
}

.clear-btn:active {
  background: #e1d6c4;
}

.clear-btn:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}

.download-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  flex: 0 0 112px;
  width: 112px;
  height: 56px;
  padding: 0 0 0 26px;
  border: 0;
  border-radius: 17px;
  background: var(--ink);
  color: #ffffff;
  font-family: inherit;
  font-size: 16px;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: 1px;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color 0.18s ease,
    transform 0.12s ease,
    box-shadow 0.18s ease;
}

.download-btn-label {
  display: inline-block;
}

.download-btn-icon {
  transition: transform 0.18s ease;
}

@media (hover: hover) {
  .download-btn:not(:disabled):hover {
    background: var(--ink-soft);
    box-shadow: 0 6px 16px rgba(23, 19, 14, 0.16);
  }

  .download-btn:not(:disabled):hover .download-btn-icon {
    transform: translateY(1px);
  }
}

.download-btn:not(:disabled):active {
  background: var(--ink-active);
  transform: scale(0.985);
}

.download-btn:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 3px;
}

.download-btn.is-busy {
  justify-content: center;
  gap: 7px;
  padding: 0;
  letter-spacing: 0.5px;
  cursor: progress;
}

/* ---------------------------------------------------------------------------
   Responsive
   --------------------------------------------------------------------------- */
@media (max-width: 640px) {
  .search-bar {
    height: 64px;
    gap: 10px;
    padding: 6px 6px 6px 15px;
    border-radius: 22px;
    box-shadow:
      0 2px 4px rgba(23, 19, 14, 0.03),
      0 10px 26px rgba(23, 19, 14, 0.06);
  }

  .search-bar::before {
    top: 56px;
    left: 15%;
    width: 70%;
    height: 18px;
    filter: blur(20px);
  }

  .search-icon {
    width: 20px;
    height: 20px;
  }

  .search-icon :deep(svg) {
    width: 20px;
    height: 20px;
  }

  .search-input {
    height: 50px;
    font-size: 16px;
  }

  .clear-btn {
    width: 24px;
    height: 24px;
  }

  .download-btn {
    flex: 0 0 auto;
    width: auto;
    min-width: 88px;
    height: 50px;
    gap: 7px;
    padding: 0 16px;
    border-radius: 15px;
    font-size: 15px;
    letter-spacing: 0.5px;
  }

  .download-btn.is-busy {
    min-width: 96px;
    padding: 0 14px;
  }

  .download-btn-icon {
    width: 16px;
    height: 16px;
  }
}
</style>
