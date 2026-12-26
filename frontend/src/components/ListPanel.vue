<script setup>
import { computed } from 'vue';
import AppIcon from './AppIcon.vue';
import CoverImage from './CoverImage.vue';
import { findQuality } from '../lib/qualities';
import { useQuality } from '../composables/useQuality';

const props = defineProps({
  list: { type: Object, required: true },
});

const emit = defineEmits(['download-track', 'download-all', 'stop-batch', 'retry', 'close']);
const { quality: selectedQuality } = useQuality();

const isSearch = computed(() => props.list.type === 'search');
const isPlaylist = computed(() => props.list.type === 'playlist');
const typeLabel = computed(() => (isSearch.value ? '搜索结果' : isPlaylist.value ? '歌单' : '专辑'));
const errorTitle = computed(() =>
  isSearch.value ? '搜索失败' : `${isPlaylist.value ? '歌单' : '专辑'}解析失败`,
);
const coverIcon = computed(() =>
  isSearch.value ? 'search' : isPlaylist.value ? 'list-music' : 'disc',
);

const heading = computed(() => {
  const title = props.list.meta.title || props.list.query || '';
  return isSearch.value ? `“${title}”` : title;
});

const subtitle = computed(() => {
  if (isSearch.value) {
    return props.list.status === 'ready' ? `共找到 ${props.list.tracks.length} 首相关歌曲` : '';
  }
  return props.list.meta.subtitle || '';
});

const tasks = computed(() => props.list.tasks);
const batch = computed(() => props.list.batch);

const doneCount = computed(
  () =>
    props.list.tracks.filter((track) => tasks.value[track.key]?.status === 'done').length,
);
const pendingCount = computed(() => props.list.tracks.length - doneCount.value);
const allDone = computed(() => props.list.tracks.length > 0 && pendingCount.value === 0);
const anyDownloading = computed(() =>
  props.list.tracks.some((track) => tasks.value[track.key]?.status === 'downloading'),
);

const batchPercent = computed(() =>
  batch.value.total > 0 ? Math.min(100, Math.round((batch.value.finished / batch.value.total) * 100)) : 0,
);
const batchQuality = computed(() => findQuality(batch.value.qualityId || selectedQuality.value.id));

const emptyTitle = computed(() => (isSearch.value ? '没有找到相关歌曲' : '列表里还没有歌曲'));
const emptySub = computed(() =>
  isSearch.value ? '换个关键词试试，或直接粘贴音乐链接。' : '换一个歌单或专辑链接再试试吧。',
);

const loadingLabel = computed(() =>
  isSearch.value ? '正在搜索歌曲…' : `正在解析${typeLabel.value}…`,
);

const batchButtonLabel = computed(() => {
  if (allDone.value) return '已全部下载';
  if (doneCount.value > 0) return `下载全部 (${pendingCount.value})`;
  return '下载全部';
});
</script>

<template>
  <section class="result-card list-panel" aria-label="歌曲列表">
    <button type="button" class="panel-close" aria-label="关闭结果" title="关闭" @click="emit('close')">
      <AppIcon name="x" :size="18" />
    </button>

    <!-- Loading -->
    <template v-if="list.status === 'loading'">
      <div class="list-head" aria-hidden="true">
        <div class="list-cover skeleton-cover shimmer"></div>
        <div class="list-meta">
          <div class="skeleton-line shimmer" style="width: 68px; height: 12px"></div>
          <div class="skeleton-line shimmer" style="width: 48%; height: 20px; margin-top: 11px"></div>
          <div class="skeleton-line shimmer" style="width: 30%; height: 13px; margin-top: 10px"></div>
        </div>
      </div>
      <div class="skeleton-list" aria-hidden="true">
        <div v-for="n in 4" :key="n" class="skeleton-row">
          <div class="skeleton-cover-sm shimmer"></div>
          <div class="skeleton-row-lines">
            <div class="skeleton-line shimmer" style="width: 40%; height: 14px"></div>
            <div class="skeleton-line shimmer" style="width: 26%; height: 11px"></div>
          </div>
        </div>
      </div>
      <p class="loading-text" role="status">
        <span class="spinner spinner-sm" aria-hidden="true"></span>{{ loadingLabel }}
      </p>
    </template>

    <!-- Error -->
    <template v-else-if="list.status === 'error'">
      <div class="list-error">
        <div class="empty-icon error" aria-hidden="true">
          <AppIcon name="alert-circle" :size="24" />
        </div>
        <div class="list-error-text">
          <h2 class="panel-title">{{ errorTitle }}</h2>
          <p class="panel-desc">{{ list.error || '请检查链接是否有效，或稍后重试。' }}</p>
        </div>
      </div>
      <div class="list-error-actions">
        <button type="button" class="btn btn-ghost" @click="emit('close')">关闭</button>
        <button type="button" class="btn btn-dark" @click="emit('retry')">
          <AppIcon name="refresh" :size="15" />重试
        </button>
      </div>
    </template>

    <!-- Ready -->
    <template v-else>
      <header class="list-head">
        <div class="list-cover cover-box">
          <CoverImage :src="list.meta.cover" :alt="`${typeLabel}封面`" :icon="coverIcon" :icon-size="30" />
        </div>
        <div class="list-meta">
          <span class="list-eyebrow">
            {{ typeLabel }}<template v-if="!isSearch && list.tracks.length"> · 共 {{ list.tracks.length }} 首</template>
          </span>
          <h2 class="list-title" :title="heading">{{ heading }}</h2>
          <p v-if="subtitle" class="list-sub">{{ subtitle }}</p>
          <p v-if="list.meta.description" class="list-desc" :title="list.meta.description">
            {{ list.meta.description }}
          </p>
        </div>
      </header>

      <div class="list-toolbar">
        <div v-if="batch.active" class="toolbar-left is-batch" aria-live="polite">
          <span class="spinner spinner-xs" aria-hidden="true"></span>
          <span class="toolbar-text">正在批量下载 <strong>{{ batch.finished }}</strong> / {{ batch.total }}</span>
          <span class="toolbar-quality">{{ batchQuality.format }} · {{ batchQuality.detail }}</span>
        </div>
        <div v-else class="toolbar-left">
          <span class="toolbar-text">当前音质</span>
          <span class="toolbar-quality">{{ selectedQuality.format }} · {{ selectedQuality.detail }}</span>
        </div>

        <div class="toolbar-right">
          <button
            v-if="batch.active"
            type="button"
            class="btn btn-ghost btn-compact"
            @click="emit('stop-batch')"
          >
            <AppIcon name="stop" :size="11" />停止
          </button>
          <button
            v-else
            type="button"
            class="btn btn-dark btn-compact"
            :disabled="!list.tracks.length || allDone || anyDownloading"
            @click="emit('download-all')"
          >
            <AppIcon :name="allDone ? 'check' : 'download'" :size="15" :stroke-width="allDone ? 2.5 : 2" />
            {{ batchButtonLabel }}
          </button>
        </div>
      </div>

      <div
        v-if="batch.active"
        class="progress-track batch-progress"
        role="progressbar"
        aria-label="批量下载进度"
        aria-valuemin="0"
        :aria-valuemax="batch.total"
        :aria-valuenow="batch.finished"
      >
        <span :style="{ width: `${batchPercent}%` }"></span>
      </div>

      <div v-if="list.tracks.length" class="track-scroll">
        <ol class="track-list">
          <li
            v-for="(track, index) in list.tracks"
            :key="track.key"
            class="track-row"
            :class="`task-${tasks[track.key]?.status || 'idle'}`"
          >
            <span class="track-index" aria-hidden="true">{{ String(index + 1).padStart(2, '0') }}</span>
            <div class="track-cover cover-box">
              <CoverImage :src="track.cover" alt="" icon="music" :icon-size="16" />
            </div>
            <div class="track-text">
              <p class="track-name" :title="track.name">{{ track.name }}</p>
              <p
                class="track-sub"
                :title="`${track.artists}${track.album ? ` · ${track.album}` : ''}`"
              >
                {{ track.artists }}<template v-if="track.album"> · {{ track.album }}</template>
              </p>
              <p
                v-if="tasks[track.key]?.status === 'error' && tasks[track.key]?.error"
                class="track-error"
                :title="tasks[track.key].error"
              >
                {{ tasks[track.key].error }}
              </p>
            </div>
            <div class="track-action">
              <button
                v-if="!tasks[track.key] || tasks[track.key].status === 'idle'"
                type="button"
                class="track-btn"
                :disabled="batch.active"
                :aria-label="`下载 ${track.name}`"
                @click="emit('download-track', track.key)"
              >
                <AppIcon name="download" :size="14" /><span>下载</span>
              </button>
              <button
                v-else-if="tasks[track.key].status === 'downloading'"
                type="button"
                class="track-btn is-loading"
                disabled
                :aria-label="`${track.name} 下载中`"
              >
                <span class="spinner spinner-xs" aria-hidden="true"></span><span>下载中</span>
              </button>
              <button
                v-else-if="tasks[track.key].status === 'done'"
                type="button"
                class="track-btn is-done"
                disabled
                :aria-label="`${track.name} 已下载`"
              >
                <AppIcon name="check" :size="14" :stroke-width="2.5" /><span>已下载</span>
              </button>
              <button
                v-else
                type="button"
                class="track-btn is-error"
                :disabled="batch.active"
                :aria-label="`重试下载 ${track.name}`"
                :title="tasks[track.key].error"
                @click="emit('download-track', track.key)"
              >
                <AppIcon name="refresh" :size="14" /><span>重试</span>
              </button>
            </div>
          </li>
        </ol>
      </div>

      <div v-else class="list-empty">
        <div class="empty-icon" aria-hidden="true">
          <AppIcon :name="coverIcon" :size="24" />
        </div>
        <p class="empty-title">{{ emptyTitle }}</p>
        <p class="empty-sub">{{ emptySub }}</p>
      </div>
    </template>
  </section>
</template>

<style scoped>
.list-panel {
  padding: 24px 24px 18px;
}

.list-head {
  display: flex;
  align-items: flex-start;
  gap: 18px;
  padding-right: 32px;
}

.list-cover {
  flex: none;
  width: 88px;
  height: 88px;
  border-radius: 16px;
  box-shadow: 0 1px 2px rgba(23, 19, 14, 0.06);
}

.list-meta {
  flex: 1 1 auto;
  min-width: 0;
  padding-top: 1px;
}

.list-eyebrow {
  display: inline-block;
  font-size: 12px;
  font-weight: 500;
  line-height: 16px;
  letter-spacing: 0.4px;
  color: var(--muted-2);
}

.list-title {
  display: -webkit-box;
  margin: 3px 0 0;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.35;
  letter-spacing: 0.2px;
  color: var(--ink);
  overflow-wrap: anywhere;
}

.list-sub {
  margin: 4px 0 0;
  overflow: hidden;
  font-size: 13px;
  line-height: 1.5;
  color: var(--muted);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.list-desc {
  display: -webkit-box;
  margin: 6px 0 0;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--muted-2);
  overflow-wrap: anywhere;
}

/* Toolbar */
.list-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 40px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid #efe8dc;
}

.toolbar-left {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 8px;
  min-width: 0;
  font-size: 12.5px;
  line-height: 1.4;
  color: var(--muted-2);
}

.toolbar-text strong {
  font-weight: 600;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

.toolbar-quality {
  display: inline-flex;
  align-items: center;
  height: 22px;
  padding: 0 8px;
  border-radius: 7px;
  background: #f3ede2;
  color: #5e5547;
  font-size: 11.5px;
  font-weight: 500;
  white-space: nowrap;
}

.toolbar-right {
  flex: none;
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn-compact {
  gap: 6px;
  height: 36px;
  padding: 0 14px;
  border-radius: 12px;
  font-size: 13px;
}

.batch-progress {
  margin-top: 12px;
}

/* Track list */
.track-scroll {
  max-height: min(44vh, 420px);
  margin: 10px -8px 0;
  padding: 0 4px;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-width: thin;
  scrollbar-color: #d9cebc transparent;
}

.track-scroll::-webkit-scrollbar {
  width: 8px;
}

.track-scroll::-webkit-scrollbar-thumb {
  border: 2px solid var(--surface-warm);
  border-radius: 999px;
  background: #d9cebc;
}

.track-scroll::-webkit-scrollbar-track {
  background: transparent;
}

.track-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.track-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 9px 8px;
  border-radius: 12px;
  transition: background-color 0.16s ease;
}

@media (hover: hover) {
  .track-row:hover {
    background: #f8f3ea;
  }
}

.track-index {
  flex: 0 0 22px;
  width: 22px;
  text-align: right;
  font-size: 11.5px;
  line-height: 1.4;
  font-variant-numeric: tabular-nums;
  color: var(--muted-4);
}

.track-cover {
  flex: none;
  width: 42px;
  height: 42px;
  border-radius: 10px;
}

.track-text {
  flex: 1 1 auto;
  min-width: 0;
}

.track-name {
  margin: 0;
  overflow: hidden;
  font-size: 14px;
  font-weight: 500;
  line-height: 1.45;
  color: var(--ink);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.track-sub {
  margin: 2px 0 0;
  overflow: hidden;
  font-size: 12px;
  line-height: 1.45;
  color: var(--muted-2);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.track-error {
  margin: 3px 0 0;
  overflow: hidden;
  font-size: 11.5px;
  line-height: 1.4;
  color: var(--danger-soft);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-done .track-name {
  color: var(--muted);
}

.track-action {
  flex: none;
}

.track-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  min-width: 66px;
  height: 32px;
  padding: 0 11px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: transparent;
  color: #4f473b;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color 0.16s ease,
    border-color 0.16s ease,
    color 0.16s ease,
    transform 0.12s ease;
}

@media (hover: hover) {
  .track-btn:not(:disabled):hover {
    background: var(--ink);
    border-color: var(--ink);
    color: #fbf8f2;
  }
}

.track-btn:active:not(:disabled) {
  transform: scale(0.97);
}

.track-btn:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}

.track-btn:disabled {
  cursor: default;
}

.track-btn:disabled:not(.is-loading):not(.is-done) {
  opacity: 0.5;
}

.track-btn.is-loading {
  border-color: transparent;
  background: #f6f0e6;
  color: var(--muted);
}

.track-btn.is-done {
  border-color: transparent;
  background: var(--success-bg);
  color: var(--success-soft);
}

.track-btn.is-error {
  border-color: #e4b9ac;
  background: #fdf4f1;
  color: var(--danger-soft);
}

@media (hover: hover) {
  .track-btn.is-error:not(:disabled):hover {
    border-color: var(--danger);
    background: var(--danger);
    color: #ffffff;
  }
}

/* Empty / error states */
.panel-title {
  margin: 0;
  font-size: 19px;
  font-weight: 600;
  line-height: 1.4;
  color: var(--ink);
}

.panel-desc {
  margin: 5px 0 0;
  font-size: 13.5px;
  line-height: 1.6;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.empty-icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 52px;
  height: 52px;
  border-radius: 16px;
  background: #f3ede2;
  color: #8a8071;
}

.empty-icon.error {
  background: var(--danger-bg);
  color: var(--danger);
}

.list-error {
  display: flex;
  align-items: center;
  gap: 14px;
  padding-right: 32px;
}

.list-error-text {
  min-width: 0;
}

.list-error-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid #efe8dc;
}

.list-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 34px 16px 30px;
  text-align: center;
}

.empty-title {
  margin: 12px 0 0;
  font-size: 14.5px;
  font-weight: 600;
  color: var(--ink);
}

.empty-sub {
  margin: 4px 0 0;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--muted-2);
}

/* Loading skeleton */
.skeleton-cover {
  flex: none;
  width: 88px;
  height: 88px;
  border-radius: 16px;
  box-shadow: none;
}

.skeleton-line {
  border-radius: 7px;
}

.skeleton-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 16px;
  padding-top: 8px;
  border-top: 1px solid #efe8dc;
}

.skeleton-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
}

.skeleton-cover-sm {
  flex: none;
  width: 42px;
  height: 42px;
  border-radius: 10px;
}

.skeleton-row-lines {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.loading-text {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin: 14px 0 2px;
  font-size: 12.5px;
  color: var(--muted-2);
}

/* ---------------------------------------------------------------------------
   Responsive
   --------------------------------------------------------------------------- */
@media (max-width: 640px) {
  .list-panel {
    padding: 18px 14px 14px;
  }

  .list-head {
    gap: 13px;
    padding-right: 32px;
  }

  .list-cover,
  .skeleton-cover {
    width: 64px;
    height: 64px;
    border-radius: 14px;
  }

  .list-meta {
    padding-top: 0;
  }

  .list-title {
    font-size: 17px;
  }

  .list-sub {
    font-size: 12.5px;
  }

  .list-desc {
    font-size: 12px;
  }

  .list-toolbar {
    gap: 8px;
    margin-top: 14px;
    padding-top: 12px;
  }

  .btn-compact {
    height: 34px;
    padding: 0 12px;
    border-radius: 11px;
    font-size: 12.5px;
  }

  .toolbar-left:not(.is-batch) .toolbar-text {
    display: none;
  }

  .toolbar-left.is-batch .toolbar-quality {
    display: none;
  }

  .track-scroll {
    max-height: min(48vh, 430px);
    margin: 8px -6px 0;
    padding: 0 2px;
  }

  .track-row {
    gap: 9px;
    padding: 8px 4px;
  }

  .track-index {
    display: none;
  }

  .track-cover {
    width: 40px;
    height: 40px;
    border-radius: 9px;
  }

  .track-name {
    font-size: 13.5px;
  }

  .track-sub {
    font-size: 11.5px;
  }

  .track-btn {
    gap: 4px;
    min-width: 62px;
    height: 32px;
    padding: 0 9px;
    font-size: 12px;
  }

  .list-error {
    padding-right: 32px;
  }

  .panel-title {
    font-size: 17px;
  }
}
</style>
