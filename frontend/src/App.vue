<script setup>
import { computed, ref, watch } from 'vue';
import SiteHeader from './components/SiteHeader.vue';
import DownloadBar from './components/DownloadBar.vue';
import QualityPicker from './components/QualityPicker.vue';
import SongCard from './components/SongCard.vue';
import ListPanel from './components/ListPanel.vue';
import UsageDialog from './components/UsageDialog.vue';
import FaqDialog from './components/FaqDialog.vue';
import SettingsDrawer from './components/SettingsDrawer.vue';
import ToastStack from './components/ToastStack.vue';
import AppIcon from './components/AppIcon.vue';
import { useDownloadFlow } from './composables/useDownloadFlow';
import { useQuality } from './composables/useQuality';
import { useMediaQuery } from './composables/useMediaQuery';
import { parseInput } from './lib/parseInput';

const {
  state: flowState,
  isSubmitting,
  busyLabel,
  hasPanel,
  submit,
  retrySingle,
  cancelSingle,
  retryPanel,
  downloadTrack,
  downloadAll,
  stopBatch,
  closePanel,
  resetAll,
  clearFormError,
} = useDownloadFlow();
const { qualityId } = useQuality();

const input = ref('');
const barRef = ref(null);
const isCompact = useMediaQuery('(max-width: 560px)');
const placeholder = computed(() =>
  isCompact.value ? '粘贴音乐链接或 ID' : '粘贴音乐链接，例如 music.163.com/song?id=…',
);

const activeDialog = ref(''); // '' | 'usage' | 'faq' | 'settings'

watch(input, () => {
  clearFormError();
});

watch(hasPanel, (open) => {
  if (open && typeof window !== 'undefined' && window.matchMedia('(max-width: 640px)').matches) {
    window.scrollTo({ top: 0, behavior: 'auto' });
  }
});

function openDialog(name) {
  activeDialog.value = name;
}

function closeDialog() {
  activeDialog.value = '';
}

async function handleSubmit() {
  if (isSubmitting.value) return;

  const value = input.value;
  const parsed = parseInput(value);
  if (isCompact.value && parsed.kind !== 'empty' && parsed.kind !== 'unsupported') {
    barRef.value?.blur();
  }

  const result = await submit(value);
  if (result?.focus) barRef.value?.focus();
}

function handleClear() {
  input.value = '';
  barRef.value?.focus();
}

function handleHome() {
  input.value = '';
  resetAll();
  barRef.value?.blur();
  if (typeof window !== 'undefined') {
    const reduceMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
  }
}
</script>

<template>
  <div class="app-shell">
    <SiteHeader
      @home="handleHome"
      @open-info="openDialog"
      @open-settings="openDialog('settings')"
    />

    <main class="hero" :class="{ 'has-panel': hasPanel }">
      <div class="hero-inner">
        <form class="composer" novalidate @submit.prevent="handleSubmit">
          <DownloadBar
            ref="barRef"
            v-model="input"
            :busy="isSubmitting"
            :busy-label="busyLabel"
            :placeholder="placeholder"
            :has-error="Boolean(flowState.formError)"
            @clear="handleClear"
          />

          <QualityPicker v-model="qualityId" />

          <Transition name="hint">
            <p
              v-if="flowState.formError"
              id="download-form-error"
              class="form-error"
              role="alert"
            >
              <AppIcon name="alert-circle" :size="15" />
              <span>{{ flowState.formError }}</span>
            </p>
          </Transition>
        </form>

        <Transition name="panel" mode="out-in">
          <SongCard
            v-if="flowState.view === 'song'"
            key="song"
            :single="flowState.single"
            @retry="retrySingle"
            @cancel="cancelSingle"
            @close="closePanel"
          />
          <ListPanel
            v-else-if="flowState.view === 'list'"
            key="list"
            :list="flowState.list"
            @download-track="downloadTrack"
            @download-all="downloadAll"
            @stop-batch="stopBatch"
            @retry="retryPanel"
            @close="closePanel"
          />
        </Transition>
      </div>
    </main>

    <UsageDialog :open="activeDialog === 'usage'" @close="closeDialog" />
    <FaqDialog :open="activeDialog === 'faq'" @close="closeDialog" />
    <SettingsDrawer :open="activeDialog === 'settings'" @close="closeDialog" />
    <ToastStack />
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  min-height: 100dvh;
}

.hero {
  flex: 1 0 auto;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: calc(100vh - var(--header-h));
  min-height: calc(100dvh - var(--header-h));
  padding: 0 24px;
}

.hero-inner {
  width: 100%;
  max-width: 720px;
  transform: translateY(-6px);
}

.hero.has-panel {
  align-items: flex-start;
  padding-top: clamp(40px, 7.6vh, 72px);
  padding-bottom: 72px;
}

.hero.has-panel .hero-inner {
  transform: none;
}

.composer {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin: 0;
}

.form-error {
  display: flex;
  align-items: flex-start;
  justify-content: center;
  gap: 6px;
  max-width: 560px;
  margin: 14px 0 0;
  color: var(--danger-soft);
  font-size: 13px;
  line-height: 1.55;
  text-align: center;
}

.form-error :deep(.app-icon) {
  flex: none;
  margin-top: 2px;
}

@media (max-width: 640px) {
  .hero {
    padding: 0 16px;
  }

  .hero-inner {
    transform: translateY(-4px);
  }

  .hero.has-panel {
    padding-top: 18px;
    padding-bottom: 44px;
  }

  .form-error {
    margin-top: 12px;
    font-size: 12.5px;
    text-align: left;
  }
}
</style>
