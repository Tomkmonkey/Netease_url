<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import AppIcon from './AppIcon.vue';
import BaseDialog from './BaseDialog.vue';
import * as api from '../lib/api';
import { formatError } from '../lib/format';

const props = defineProps({
  open: { type: Boolean, default: false },
});

const emit = defineEmits(['close', 'logged-in']);

const status = ref('loading'); // loading | waiting | scanned | expired | error | confirmed
const qr = ref(null);
const message = ref('');
const account = ref(null);
const secondsLeft = ref(0);
const pollFailures = ref(0);

let runId = 0;
let pollTimer = null;
let tickTimer = null;
let closeTimer = null;
let activeController = null;

const countdown = computed(() => {
  const total = Math.max(0, secondsLeft.value);
  const minutes = Math.floor(total / 60);
  const seconds = String(total % 60).padStart(2, '0');
  return `${minutes}:${seconds}`;
});

const isQrVisible = computed(() => Boolean(qr.value?.image));
const canRefresh = computed(() => ['waiting', 'scanned', 'expired', 'error'].includes(status.value));
const isPrimaryRefresh = computed(() => status.value === 'expired' || status.value === 'error');

const statusText = computed(() => {
  switch (status.value) {
    case 'loading':
      return '正在生成二维码…';
    case 'waiting':
      return `等待扫码 · ${countdown.value} 后过期`;
    case 'scanned':
      return message.value || '已扫码，请在手机上确认登录';
    case 'expired':
      return message.value || '二维码已过期，请刷新后重新扫码';
    case 'error':
      return message.value || '登录失败，请稍后重试';
    case 'confirmed':
      return '登录成功，正在返回…';
    default:
      return '';
  }
});

const hintText = computed(() => {
  switch (status.value) {
    case 'loading':
      return '正在向网易云音乐申请登录二维码';
    case 'scanned':
      return '请在手机上确认登录，确认后将自动完成登录';
    case 'expired':
      return '二维码有效期约 3 分钟，请刷新后重新扫码';
    case 'error':
      return '请刷新二维码后重试';
    case 'confirmed':
      return '正在同步账号信息…';
    default:
      return '打开网易云音乐 App，使用「扫一扫」扫描二维码';
  }
});

function clearPoll() {
  clearTimeout(pollTimer);
  pollTimer = null;
  activeController?.abort();
  activeController = null;
}

function clearTick() {
  clearInterval(tickTimer);
  tickTimer = null;
}

function clearClose() {
  clearTimeout(closeTimer);
  closeTimer = null;
}

function stopAll() {
  runId += 1;
  clearPoll();
  clearTick();
  clearClose();
}

function startTicking(id) {
  clearTick();
  tickTimer = setInterval(() => {
    if (id !== runId) return;
    if (status.value !== 'waiting' && status.value !== 'scanned') return;
    secondsLeft.value = Math.max(0, secondsLeft.value - 1);
    if (secondsLeft.value <= 0) {
      status.value = 'expired';
      message.value = '二维码已过期，请刷新后重新扫码';
      clearPoll();
      clearTick();
    }
  }, 1000);
}

function schedulePoll(id, key, delay = 0) {
  clearTimeout(pollTimer);
  pollTimer = setTimeout(async () => {
    if (id !== runId) return;
    const controller = new AbortController();
    activeController = controller;
    try {
      const result = await api.checkQrLogin(key, controller.signal);
      if (id !== runId) return;
      pollFailures.value = 0;
      handlePoll(id, key, result);
    } catch (error) {
      if (error?.name === 'AbortError' || id !== runId) return;
      pollFailures.value += 1;
      if (pollFailures.value >= 3) {
        status.value = 'error';
        message.value = formatError(error);
        clearTick();
      } else if (status.value === 'waiting' || status.value === 'scanned') {
        schedulePoll(id, key, 2500);
      }
    } finally {
      if (activeController === controller) activeController = null;
    }
  }, delay);
}

function handlePoll(id, key, result) {
  const next = result?.status;

  if (next === 'waiting') {
    if (status.value !== 'scanned') status.value = 'waiting';
    schedulePoll(id, key, 2000);
    return;
  }

  if (next === 'scanned') {
    status.value = 'scanned';
    message.value = result.message || '已扫码，请在手机上确认登录';
    schedulePoll(id, key, 2000);
    return;
  }

  if (next === 'expired') {
    status.value = 'expired';
    message.value = result.message || '二维码已过期，请刷新后重新扫码';
    clearTick();
    return;
  }

  if (next === 'confirmed') {
    status.value = 'confirmed';
    account.value = result.account || null;
    clearPoll();
    clearTick();
    closeTimer = setTimeout(() => {
      if (id !== runId) return;
      emit('logged-in', account.value);
      emit('close');
    }, 1100);
    return;
  }

  status.value = 'error';
  message.value = result?.message || '登录失败，请刷新二维码重试';
  clearTick();
}

async function startNewQr() {
  stopAll();
  const id = runId;
  status.value = 'loading';
  message.value = '';
  qr.value = null;
  account.value = null;
  secondsLeft.value = 0;
  pollFailures.value = 0;

  const controller = new AbortController();
  activeController = controller;
  try {
    const data = await api.createQrLogin(controller.signal);
    if (id !== runId) return;
    if (!data?.key || !data?.image) {
      throw new Error('登录二维码数据不完整，请重试');
    }
    qr.value = { key: data.key, image: data.image };
    secondsLeft.value = Number(data.expires_in) || 180;
    status.value = 'waiting';
    startTicking(id);
    schedulePoll(id, data.key, 0);
  } catch (error) {
    if (error?.name === 'AbortError' || id !== runId) return;
    status.value = 'error';
    message.value = formatError(error);
  } finally {
    if (activeController === controller) activeController = null;
  }
}

watch(
  () => props.open,
  (open) => {
    if (open) startNewQr();
    else stopAll();
  },
  { immediate: true },
);

onBeforeUnmount(stopAll);
</script>

<template>
  <BaseDialog :open="open" label="扫码登录" compact @close="emit('close')">
    <div class="dialog-card qr-dialog">
      <button type="button" class="dialog-close" aria-label="关闭" @click="emit('close')">
        <AppIcon name="x" :size="18" />
      </button>

      <div class="dialog-head">
        <h2 class="dialog-title">扫码登录</h2>
        <p class="dialog-lead">使用网易云音乐 App 扫码，解锁 VIP 音质与完整歌曲下载。</p>
      </div>

      <div class="dialog-body qr-body">
        <div
          class="qr-frame"
          :class="{
            'is-scanned': status === 'scanned',
            'is-inactive': status === 'expired' || status === 'error',
          }"
        >
          <img v-if="isQrVisible" :src="qr.image" alt="网易云音乐登录二维码" draggable="false" />
          <div v-else class="qr-placeholder" aria-hidden="true">
            <span class="spinner"></span>
          </div>

          <div v-if="status === 'scanned'" class="qr-overlay">
            <span class="qr-overlay-icon" aria-hidden="true">
              <AppIcon name="check" :size="26" :stroke-width="2.5" />
            </span>
            <span>已扫码</span>
          </div>

          <div v-else-if="status === 'expired' || status === 'error'" class="qr-overlay is-solid">
            <span class="qr-overlay-icon is-muted" aria-hidden="true">
              <AppIcon :name="status === 'expired' ? 'refresh' : 'alert-circle'" :size="23" />
            </span>
            <span>{{ status === 'expired' ? '二维码已过期' : '二维码不可用' }}</span>
          </div>

          <div v-else-if="status === 'confirmed'" class="qr-overlay is-solid">
            <span class="qr-overlay-icon" aria-hidden="true">
              <AppIcon name="check" :size="28" :stroke-width="2.5" />
            </span>
            <span>登录成功</span>
          </div>
        </div>

        <div class="qr-status" :class="`is-${status}`" role="status" aria-live="polite">
          <span v-if="status === 'loading'" class="spinner spinner-sm" aria-hidden="true"></span>
          <AppIcon v-else-if="status === 'confirmed'" name="check-circle" :size="17" />
          <AppIcon v-else-if="status === 'expired' || status === 'error'" name="alert-circle" :size="17" />
          <span v-else-if="status === 'scanned'" class="qr-status-dot" aria-hidden="true"></span>
          <AppIcon v-else name="qr-code" :size="16" />
          <span>{{ statusText }}</span>
        </div>

        <p class="qr-hint">{{ hintText }}</p>

        <button
          v-if="canRefresh"
          type="button"
          class="btn qr-refresh"
          :class="isPrimaryRefresh ? 'btn-dark' : 'btn-ghost'"
          @click="startNewQr"
        >
          <AppIcon name="refresh" :size="15" />刷新二维码
        </button>
      </div>

      <p class="qr-foot">登录凭据仅保存在服务端 cookie.txt，用于音乐解析与下载。</p>
    </div>
  </BaseDialog>
</template>

<style scoped>
.qr-dialog {
  display: flex;
  flex-direction: column;
}

.qr-body {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 16px;
  padding-bottom: 20px;
}

.qr-frame {
  position: relative;
  display: grid;
  place-items: center;
  width: 208px;
  height: 208px;
  padding: 12px;
  overflow: hidden;
  background: #ffffff;
  border: 1px solid var(--line);
  border-radius: 22px;
  box-shadow: 0 8px 24px rgba(23, 19, 14, 0.06);
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}

.qr-frame img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  transition:
    filter 0.2s ease,
    opacity 0.2s ease;
}

.qr-frame.is-scanned img {
  filter: blur(2px);
  opacity: 0.35;
}

.qr-frame.is-inactive img {
  filter: blur(5px);
  opacity: 0.22;
}

.qr-placeholder {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  border-radius: 12px;
  background: var(--bg);
}

.qr-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink);
}

.qr-overlay.is-solid {
  background: rgba(255, 253, 249, 0.86);
  -webkit-backdrop-filter: blur(2px);
  backdrop-filter: blur(2px);
}

.qr-overlay-icon {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  background: var(--success);
  color: #ffffff;
  box-shadow: 0 6px 16px rgba(63, 122, 82, 0.25);
}

.qr-overlay-icon.is-muted {
  background: #f1eadf;
  color: #8a8071;
  box-shadow: none;
}

.qr-status {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  min-height: 24px;
  margin-top: 16px;
  font-size: 13.5px;
  line-height: 1.5;
  color: var(--muted);
  text-align: center;
}

.qr-status :deep(.app-icon) {
  flex: none;
}

.qr-status.is-scanned {
  font-weight: 500;
  color: var(--success-soft);
}

.qr-status.is-confirmed {
  font-weight: 600;
  color: var(--success-soft);
}

.qr-status.is-expired,
.qr-status.is-error {
  color: var(--danger-soft);
  overflow-wrap: anywhere;
}

.qr-status-dot {
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--success);
  box-shadow: 0 0 0 3px rgba(63, 122, 82, 0.16);
}

.qr-hint {
  margin: 12px 0 0;
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--muted-2);
  text-align: center;
}

.qr-refresh {
  height: 38px;
  margin-top: 14px;
  padding: 0 16px;
  border-radius: 12px;
  font-size: 13.5px;
}

.qr-foot {
  margin: 0;
  padding: 13px 24px calc(16px + env(safe-area-inset-bottom));
  border-top: 1px solid #efe8dc;
  font-size: 11.5px;
  line-height: 1.6;
  color: var(--muted-2);
  text-align: center;
}

@media (max-width: 640px) {
  .qr-frame {
    width: 188px;
    height: 188px;
    padding: 10px;
    border-radius: 20px;
  }

  .qr-foot {
    padding: 12px 20px calc(14px + env(safe-area-inset-bottom));
  }
}
</style>
