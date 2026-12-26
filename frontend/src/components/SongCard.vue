<script setup>
import { computed } from 'vue';
import AppIcon from './AppIcon.vue';
import CoverImage from './CoverImage.vue';
import { useQuality } from '../composables/useQuality';

const props = defineProps({
  single: { type: Object, required: true },
});

const emit = defineEmits(['retry', 'cancel', 'close']);
const { quality: selectedQuality } = useQuality();

const song = computed(() => props.single.song);
const status = computed(() => props.single.status);
const isResolving = computed(() => status.value === 'resolving');
const isDownloading = computed(() => status.value === 'downloading');
const isBusy = computed(() => isResolving.value || isDownloading.value);
const qualityChanged = computed(
  () =>
    (status.value === 'error' || status.value === 'done') &&
    selectedQuality.value.id !== props.single.qualityId,
);
const qualityNote = computed(() => props.single.qualityNote || '');
const retryActionLabel = computed(() => (status.value === 'error' ? '重试下载' : '再次下载'));

const loginHint = computed(() => {
  if (status.value !== 'error') return '';
  const error = props.single.error || '';
  if (/Cookie|试听/.test(error)) {
    return '可在右上角「设置 → 账号登录」中扫码登录黑胶会员账号后重试。';
  }
  if (/版权限制|暂不可用/.test(error)) {
    return '也可在右上角「设置 → 账号登录」中扫码登录会员账号后再试。';
  }
  return '';
});

const doneText = computed(() => {
  switch (props.single.lyricFormat) {
    case 'yrc':
      return '压缩包下载完成，已保存（音乐 · 封面 · 逐字歌词）';
    case 'lrc':
      return '压缩包下载完成，已保存（音乐 · 封面 · LRC 歌词）';
    case 'none':
      return '压缩包下载完成，已保存（音乐 · 封面，暂无歌词）';
    default:
      return '压缩包下载完成，已保存到浏览器下载目录';
  }
});

const statusText = computed(() => {
  switch (status.value) {
    case 'resolving':
      return '正在解析歌曲信息…';
    case 'downloading':
      return '正在下载音乐、封面与逐字歌词并打包为 ZIP，请稍候…';
    case 'done':
      return doneText.value;
    case 'error':
      return props.single.error || '操作失败，请稍后重试';
    default:
      return '';
  }
});
</script>

<template>
  <section class="result-card song-card" aria-label="歌曲下载结果">
    <button type="button" class="panel-close" aria-label="关闭结果" title="关闭" @click="emit('close')">
      <AppIcon name="x" :size="18" />
    </button>

    <!-- Resolved song -->
    <div v-if="song" class="song-head">
      <div class="song-cover cover-box">
        <CoverImage :src="song.cover" :alt="`${song.name} 封面`" icon="music" :icon-size="30" />
      </div>
      <div class="song-info">
        <h2 class="song-name" :title="song.name">{{ song.name }}</h2>
        <p class="song-meta">
          <span class="song-artist">{{ song.artist }}</span>
          <template v-if="song.album">
            <span class="meta-dot" aria-hidden="true">·</span>
            <span class="song-album">{{ song.album }}</span>
          </template>
        </p>
        <div class="song-tags">
          <span class="tag tag-quality">{{ single.qualityLabel }}</span>
          <span v-if="song.size" class="tag">{{ song.size }}</span>
          <span v-if="status === 'done'" class="tag tag-success">
            <AppIcon name="check" :size="12" :stroke-width="2.5" />ZIP 已保存
          </span>
        </div>
      </div>
    </div>

    <!-- Loading skeleton while resolving -->
    <div v-else-if="isResolving" class="song-head song-skeleton" aria-hidden="true">
      <div class="song-cover skeleton-cover shimmer"></div>
      <div class="skeleton-lines">
        <div class="skeleton-line shimmer" style="width: 48%"></div>
        <div class="skeleton-line shimmer" style="width: 30%"></div>
        <div class="skeleton-line skeleton-line-sm shimmer" style="width: 24%"></div>
      </div>
    </div>

    <!-- Failed before any metadata was returned -->
    <div v-else class="song-head song-empty">
      <div class="empty-icon" aria-hidden="true">
        <AppIcon name="alert-circle" :size="24" />
      </div>
      <div class="song-empty-text">
        <h2 class="song-name">无法解析这首歌</h2>
        <p class="song-empty-sub">请检查链接是否有效，或稍后重试。</p>
      </div>
    </div>

    <div class="song-status-row" :class="`is-${status}`">
      <div class="song-status-main" role="status" aria-live="polite">
        <span v-if="isBusy" class="spinner" aria-hidden="true"></span>
        <AppIcon
          v-else-if="status === 'done'"
          name="check-circle"
          :size="18"
          class="status-icon"
        />
        <AppIcon
          v-else-if="status === 'error'"
          name="alert-circle"
          :size="18"
          class="status-icon"
        />
        <div class="song-status-text">
          <p class="status-text">{{ statusText }}</p>
          <p v-if="qualityNote" class="status-sub">{{ qualityNote }}</p>
          <p v-if="loginHint" class="status-sub">{{ loginHint }}</p>
          <p v-if="qualityChanged" class="status-sub">
            已选择「{{ selectedQuality.label }}」，点击「{{ retryActionLabel }}」即可切换音质。
          </p>
        </div>
      </div>

      <div class="song-actions">
        <button v-if="isBusy" type="button" class="btn btn-ghost" @click="emit('cancel')">取消</button>
        <button
          v-else-if="status === 'error' || status === 'done'"
          type="button"
          class="btn btn-dark"
          @click="emit('retry')"
        >
          <AppIcon :name="status === 'error' ? 'refresh' : 'download'" :size="15" />
          {{ status === 'error' ? '重试下载' : '再次下载' }}
        </button>
      </div>
    </div>

    <div
      v-if="isBusy"
      class="progress-indeterminate"
      role="progressbar"
      aria-label="下载进行中"
      aria-valuetext="处理中"
    >
      <span></span>
    </div>
  </section>
</template>

<style scoped>
.song-card {
  padding: 24px 24px 22px;
}

.song-head {
  display: flex;
  align-items: center;
  gap: 18px;
  padding-right: 30px;
}

.song-cover {
  flex: none;
  width: 92px;
  height: 92px;
  border-radius: 16px;
  box-shadow: 0 1px 2px rgba(23, 19, 14, 0.06);
}

.song-info {
  flex: 1 1 auto;
  min-width: 0;
}

.song-name {
  display: -webkit-box;
  margin: 0;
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

.song-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  margin: 6px 0 0;
  font-size: 13.5px;
  line-height: 1.5;
  color: var(--muted);
}

.song-artist {
  flex: 0 1 auto;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meta-dot {
  flex: none;
  color: #b5a996;
}

.song-album {
  flex: 1 1 auto;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--muted-2);
}

.song-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

/* Skeleton */
.skeleton-cover {
  border-radius: 16px;
  box-shadow: none;
}

.skeleton-lines {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: 11px;
  min-width: 0;
}

.skeleton-line {
  height: 18px;
  border-radius: 8px;
}

.skeleton-line-sm {
  height: 13px;
}

/* Failed-before-metadata header */
.song-empty {
  align-items: center;
}

.empty-icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 52px;
  height: 52px;
  border-radius: 16px;
  background: var(--danger-bg);
  color: var(--danger);
}

.song-empty-text {
  min-width: 0;
}

.song-empty-sub {
  margin: 4px 0 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--muted-2);
}

/* Status line + actions */
.song-status-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-top: 18px;
}

.song-status-main {
  display: flex;
  align-items: flex-start;
  flex: 1 1 auto;
  gap: 9px;
  min-width: 0;
}

.song-status-main > .spinner {
  margin-top: 2px;
}

.status-icon {
  flex: none;
  margin-top: 1px;
}

.is-done .status-icon {
  color: var(--success);
}

.is-error .status-icon {
  color: var(--danger);
}

.song-status-text {
  min-width: 0;
}

.status-text {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.is-error .status-text {
  color: var(--danger-soft);
}

.is-done .status-text {
  color: var(--success-soft);
}

.status-sub {
  margin: 4px 0 0;
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--muted-2);
}

.song-actions {
  flex: none;
  display: flex;
  align-items: center;
  gap: 8px;
}

.song-actions .btn {
  height: 38px;
  padding: 0 15px;
  border-radius: 12px;
  font-size: 13.5px;
}

.song-card .progress-indeterminate {
  margin-top: 16px;
}

/* ---------------------------------------------------------------------------
   Responsive
   --------------------------------------------------------------------------- */
@media (max-width: 640px) {
  .song-card {
    padding: 18px 16px 16px;
  }

  .song-head {
    align-items: flex-start;
    gap: 13px;
    padding-right: 32px;
  }

  .song-cover {
    width: 72px;
    height: 72px;
    border-radius: 14px;
  }

  .skeleton-cover {
    border-radius: 14px;
  }

  .song-name {
    font-size: 17px;
  }

  .song-meta {
    margin-top: 4px;
    font-size: 12.5px;
  }

  .song-tags {
    margin-top: 8px;
  }

  .song-empty {
    align-items: center;
  }

  .empty-icon {
    width: 48px;
    height: 48px;
    border-radius: 14px;
  }

  .song-status-row {
    flex-direction: column;
    align-items: stretch;
    gap: 12px;
    margin-top: 15px;
  }

  .song-actions {
    justify-content: flex-end;
  }
}

@media (max-width: 360px) {
  .song-head {
    gap: 11px;
    padding-right: 28px;
  }

  .song-cover,
  .skeleton-cover {
    width: 64px;
    height: 64px;
  }

  .song-tags {
    gap: 5px;
  }

  .song-tags :deep(.tag) {
    height: 22px;
    padding: 0 7px;
    font-size: 11px;
  }
}
</style>
