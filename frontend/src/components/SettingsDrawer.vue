<script setup>
import { computed, reactive, ref, watch } from 'vue';
import AppIcon from './AppIcon.vue';
import BaseDialog from './BaseDialog.vue';
import CoverImage from './CoverImage.vue';
import QrLoginDialog from './QrLoginDialog.vue';
import { fetchHealth, fetchLoginStatus, logoutAccount } from '../lib/api';
import { formatError, formatHistoryTime } from '../lib/format';
import { useHistory } from '../composables/useHistory';
import { useToast } from '../composables/useToast';

const props = defineProps({
  open: { type: Boolean, default: false },
});

const emit = defineEmits(['close']);
const { history, clear: clearHistory } = useHistory();
const { notify } = useToast();

const qrOpen = ref(false);
const loggingOut = ref(false);

const accountState = reactive({
  status: 'idle', // 'idle' | 'loading' | 'ok' | 'error'
  data: null,
  error: '',
  checkedAt: 0,
});
let accountController = null;

async function loadAccount(force = false) {
  if (!force && accountState.status === 'ok' && Date.now() - accountState.checkedAt < 15000) return;

  accountController?.abort();
  const ctrl = new AbortController();
  accountController = ctrl;
  accountState.status = 'loading';
  accountState.error = '';

  try {
    const data = await fetchLoginStatus(ctrl.signal);
    if (accountController !== ctrl) return;
    accountState.data = data;
    accountState.status = 'ok';
    accountState.checkedAt = Date.now();
  } catch (error) {
    if (error?.name === 'AbortError' || accountController !== ctrl) return;
    accountState.error = formatError(error);
    accountState.status = 'error';
  } finally {
    if (accountController === ctrl) accountController = null;
  }
}

const health = reactive({
  status: 'idle', // 'idle' | 'loading' | 'ok' | 'error'
  data: null,
  error: '',
  checkedAt: 0,
});

let controller = null;

async function loadHealth(force = false) {
  if (!force && health.status === 'ok' && Date.now() - health.checkedAt < 20000) return;

  controller?.abort();
  const ctrl = new AbortController();
  controller = ctrl;
  health.status = 'loading';
  health.error = '';

  try {
    const data = await fetchHealth(ctrl.signal);
    if (controller !== ctrl) return;
    health.data = data;
    health.status = 'ok';
    health.checkedAt = Date.now();
  } catch (error) {
    if (error?.name === 'AbortError' || controller !== ctrl) return;
    health.error = formatError(error);
    health.status = 'error';
  } finally {
    if (controller === ctrl) controller = null;
  }
}

async function handleLoggedIn(newAccount) {
  qrOpen.value = false;
  if (newAccount) {
    accountState.data = {
      logged_in: true,
      has_cookie: true,
      status: 'logged_in',
      account: newAccount,
      message: '已登录',
    };
    accountState.status = 'ok';
    accountState.checkedAt = Date.now();
  } else {
    loadAccount(true);
  }
  loadHealth(true);
  const suffix = newAccount?.isVip ? `（${newAccount.vipLabel}）` : '';
  notify(newAccount ? `登录成功：${newAccount.nickname}${suffix}` : '登录成功', 'success');
}

async function handleLogout() {
  if (loggingOut.value) return;
  loggingOut.value = true;
  try {
    const data = await logoutAccount();
    accountState.data = data;
    accountState.status = 'ok';
    accountState.checkedAt = Date.now();
    loadHealth(true);
    notify('已退出登录', 'info');
  } catch (error) {
    notify(formatError(error), 'error');
  } finally {
    loggingOut.value = false;
  }
}

watch(
  () => props.open,
  (open) => {
    if (open) {
      loadHealth();
      loadAccount();
    } else {
      qrOpen.value = false;
      controller?.abort();
      controller = null;
      accountController?.abort();
      accountController = null;
      if (health.status === 'loading') health.status = 'idle';
      if (accountState.status === 'loading') accountState.status = 'idle';
    }
  },
  { immediate: true },
);

const cookieOk = computed(() => health.data?.cookieStatus === 'valid');

const statusClass = computed(() => {
  if (health.status === 'ok') return cookieOk.value ? 'is-ok' : 'is-warn';
  if (health.status === 'error') return 'is-error';
  return 'is-loading';
});

const statusTitle = computed(() => {
  if (health.status === 'loading' || health.status === 'idle') return '正在检查服务状态…';
  if (health.status === 'error') return '无法连接服务';
  return cookieOk.value ? '服务运行正常' : '服务运行正常 · 未配置 cookie.txt';
});

const statusDesc = computed(() => {
  if (health.status === 'loading' || health.status === 'idle') return '正在获取后端服务信息。';
  if (health.status === 'error') {
    const message = (health.error || '无法连接到后端服务').replace(/[。.!！\s]+$/, '');
    return message.includes('无法连接服务') ? message : `${message}，请确认后端服务已启动。`;
  }
  if (cookieOk.value) return '后端服务连接正常，已检测到 cookie.txt；会员权益以账号登录状态为准。';
  return '后端服务连接正常，尚未配置 cookie.txt；免费歌曲可正常打包。';
});

const versionText = computed(() => (health.data?.version ? `v${health.data.version}` : '—'));
const cookieText = computed(() => {
  if (health.status !== 'ok') return '—';
  return cookieOk.value ? '已配置' : '未配置';
});
</script>

<template>
  <BaseDialog :open="open" label="设置" variant="drawer" @close="emit('close')">
    <div class="dialog-card drawer-card">
      <div class="drawer-head">
        <div>
          <h2 class="dialog-title">设置</h2>
          <p class="drawer-lead">账号登录、服务状态与下载记录</p>
        </div>
        <button type="button" class="dialog-close drawer-close" aria-label="关闭" @click="emit('close')">
          <AppIcon name="x" :size="18" />
        </button>
      </div>

      <div class="drawer-body">
        <section class="drawer-section" aria-labelledby="settings-account-title">
          <div class="section-head">
            <h3 id="settings-account-title" class="section-title">账号登录</h3>
            <button
              v-if="accountState.status === 'ok' && accountState.data?.logged_in"
              type="button"
              class="icon-text-btn is-danger"
              :disabled="loggingOut"
              @click="handleLogout"
            >
              {{ loggingOut ? '退出中…' : '退出登录' }}
            </button>
          </div>

          <div
            v-if="accountState.status === 'idle' || accountState.status === 'loading'"
            class="account-card is-loading"
            aria-live="polite"
          >
            <span class="spinner spinner-sm" aria-hidden="true"></span>
            <p class="account-desc">正在检查登录状态…</p>
          </div>

          <div
            v-else-if="accountState.status === 'error'"
            class="account-card is-error"
            aria-live="polite"
          >
            <div class="account-guest-icon is-error" aria-hidden="true">
              <AppIcon name="alert-circle" :size="20" />
            </div>
            <div class="account-info">
              <p class="account-title">无法检查登录状态</p>
              <p class="account-desc">{{ accountState.error }}</p>
            </div>
            <button type="button" class="btn btn-ghost account-action-btn" @click="loadAccount(true)">
              重试
            </button>
          </div>

          <div v-else-if="accountState.data?.logged_in" class="account-card is-logged-in">
            <div class="account-avatar cover-box">
              <CoverImage
                :src="accountState.data.account?.avatarUrl || ''"
                alt=""
                icon="user"
                :icon-size="20"
              />
            </div>
            <div class="account-info">
              <p class="account-title">
                <span class="account-name" :title="accountState.data.account?.nickname">
                  {{ accountState.data.account?.nickname || '网易云用户' }}
                </span>
                <span class="vip-badge" :class="{ 'is-vip': accountState.data.account?.isVip }">
                  {{ accountState.data.account?.vipLabel || '普通用户' }}
                </span>
              </p>
              <p class="account-desc">已扫码登录，下载将使用当前账号权益。</p>
            </div>
          </div>

          <div v-else class="account-card is-guest">
            <div class="account-guest-icon" aria-hidden="true">
              <AppIcon name="qr-code" :size="21" />
            </div>
            <div class="account-info">
              <p class="account-title">
                {{ accountState.data?.status === 'expired' ? '登录已失效' : '扫码登录 VIP 账号' }}
              </p>
              <p class="account-desc">
                {{
                  accountState.data?.status === 'expired'
                    ? '请重新扫码登录，恢复会员音质与完整歌曲下载。'
                    : '使用网易云音乐 App 扫码，解锁无损 / 会员音质与完整歌曲下载。'
                }}
              </p>
            </div>
            <button type="button" class="btn btn-dark account-action-btn" @click="qrOpen = true">
              <AppIcon name="qr-code" :size="15" />扫码登录
            </button>
          </div>
        </section>

        <section class="drawer-section" aria-labelledby="settings-status-title">
          <div class="section-head">
            <h3 id="settings-status-title" class="section-title">服务状态</h3>
            <button
              type="button"
              class="icon-text-btn"
              :disabled="health.status === 'loading'"
              @click="loadHealth(true)"
            >
              <AppIcon name="refresh" :size="14" :class="{ 'is-spinning': health.status === 'loading' }" />
              刷新
            </button>
          </div>

          <div class="status-card" :class="statusClass" aria-live="polite">
            <div class="status-title-row">
              <span class="status-dot" aria-hidden="true"></span>
              <span class="status-title">{{ statusTitle }}</span>
            </div>
            <p class="status-desc">{{ statusDesc }}</p>
            <dl class="status-list">
              <div class="status-item">
                <dt>服务版本</dt>
                <dd>{{ versionText }}</dd>
              </div>
              <div class="status-item">
                <dt>凭据文件</dt>
                <dd>{{ cookieText }}</dd>
              </div>
            </dl>
          </div>
        </section>

        <section class="drawer-section" aria-labelledby="settings-history-title">
          <div class="section-head">
            <h3 id="settings-history-title" class="section-title">最近下载</h3>
            <button
              v-if="history.length"
              type="button"
              class="icon-text-btn is-danger"
              @click="clearHistory"
            >
              清空记录
            </button>
          </div>

          <ul v-if="history.length" class="history-list">
            <li v-for="(item, index) in history" :key="`${item.at}-${index}`" class="history-item">
              <div class="history-cover cover-box">
                <CoverImage :src="item.cover" alt="" icon="music" :icon-size="16" />
              </div>
              <div class="history-text">
                <p class="history-name" :title="item.name">{{ item.name }}</p>
                <p class="history-sub">
                  {{ item.artist || '未知歌手' }}<template v-if="item.qualityLabel"> · {{ item.qualityLabel }}</template>
                </p>
              </div>
              <span class="history-time">{{ formatHistoryTime(item.at) }}</span>
            </li>
          </ul>

          <div v-else class="history-empty">
            <div class="history-empty-icon" aria-hidden="true">
              <AppIcon name="clock" :size="20" />
            </div>
            <p>暂无下载记录<br /><span>完成下载后会显示在这里</span></p>
          </div>
        </section>
      </div>

      <p class="drawer-foot">音质选择会自动保存在当前浏览器，下载记录仅保存在本机。每次下载均为 ZIP 压缩包（音乐 + 封面 + 歌词）。</p>
    </div>
  </BaseDialog>

  <QrLoginDialog :open="qrOpen" @close="qrOpen = false" @logged-in="handleLoggedIn" />
</template>

<style scoped>
.drawer-card {
  display: flex;
  flex-direction: column;
  height: 100%;
  max-height: 100%;
  overflow: hidden;
  border-radius: 24px 0 0 24px;
  animation: drawer-in 0.26s cubic-bezier(0.22, 0.8, 0.36, 1) both;
}

.drawer-head {
  flex: none;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 26px 24px 16px;
}

.drawer-lead {
  margin: 4px 0 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--muted-2);
}

.drawer-head .drawer-close {
  position: static;
  flex: none;
  margin: -2px -2px 0 0;
}

.drawer-body {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
  min-height: 0;
  padding: 2px 24px 16px;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-width: thin;
  scrollbar-color: #d9cebc transparent;
}

.drawer-body::-webkit-scrollbar {
  width: 8px;
}

.drawer-body::-webkit-scrollbar-thumb {
  border: 2px solid var(--surface-warm);
  border-radius: 999px;
  background: #d9cebc;
}

.drawer-section {
  min-width: 0;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.section-title {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.3px;
  color: var(--ink);
}

.icon-text-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin: -4px -6px -4px 0;
  padding: 4px 6px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--muted-2);
  font-family: inherit;
  font-size: 12px;
  line-height: 1.4;
  cursor: pointer;
  transition:
    color 0.16s ease,
    background-color 0.16s ease;
}

@media (hover: hover) {
  .icon-text-btn:hover {
    background: #f5efe5;
    color: var(--ink);
  }

  .icon-text-btn.is-danger:hover {
    background: var(--danger-bg);
    color: var(--danger-soft);
  }
}

.icon-text-btn:disabled {
  opacity: 0.5;
  cursor: default;
}

.icon-text-btn:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}

.icon-text-btn .is-spinning {
  animation: spin 0.8s linear infinite;
}

/* Account / QR login */
.account-card {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 13px 14px;
  border: 1px solid #e9e1d3;
  border-radius: 16px;
  background: #fbf7f0;
}

.account-card.is-loading {
  color: var(--muted-2);
}

.account-card.is-loading .account-desc {
  margin: 0;
}

.account-card.is-error {
  flex-wrap: wrap;
  border-color: #efcfc5;
  background: #fcf2ee;
}

.account-avatar {
  flex: none;
  width: 42px;
  height: 42px;
  border-radius: 50%;
  box-shadow: 0 1px 3px rgba(23, 19, 14, 0.1);
}

.account-guest-icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 42px;
  height: 42px;
  border-radius: 14px;
  background: #efe7da;
  color: var(--muted);
}

.account-guest-icon.is-error {
  background: var(--danger-bg);
  color: var(--danger);
}

.account-info {
  flex: 1 1 auto;
  min-width: 0;
}

.account-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  line-height: 1.45;
  color: var(--ink);
}

.account-name {
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.vip-badge {
  display: inline-flex;
  align-items: center;
  height: 20px;
  padding: 0 7px;
  border: 1px solid #e4d9c6;
  border-radius: 6px;
  background: #f3ede2;
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 600;
  line-height: 1;
  letter-spacing: 0.2px;
  white-space: nowrap;
}

.vip-badge.is-vip {
  border-color: var(--ink);
  background: var(--ink);
  color: #f4e3bc;
}

.account-desc {
  margin: 3px 0 0;
  font-size: 12px;
  line-height: 1.55;
  color: var(--muted-2);
  overflow-wrap: anywhere;
}

.account-action-btn {
  flex: none;
  gap: 5px;
  height: 36px;
  padding: 0 13px;
  border-radius: 12px;
  font-size: 12.5px;
}

.status-card {
  padding: 16px;
  border: 1px solid #e9e1d3;
  border-radius: 16px;
  background: #fbf7f0;
  transition:
    background-color 0.2s ease,
    border-color 0.2s ease;
}

.status-card.is-ok {
  border-color: #dce8d8;
  background: #f4f8f2;
}

.status-card.is-warn {
  border-color: #ebddbf;
  background: #fbf6ec;
}

.status-card.is-error {
  border-color: #efcfc5;
  background: #fcf2ee;
}

.status-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-dot {
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #c9bda9;
  box-shadow: 0 0 0 3px rgba(201, 189, 169, 0.25);
}

.is-ok .status-dot {
  background: #3f8a56;
  box-shadow: 0 0 0 3px rgba(63, 138, 86, 0.16);
}

.is-warn .status-dot {
  background: #c58a2a;
  box-shadow: 0 0 0 3px rgba(197, 138, 42, 0.18);
}

.is-error .status-dot {
  background: #c0573f;
  box-shadow: 0 0 0 3px rgba(192, 87, 63, 0.16);
}

.is-loading .status-dot {
  animation: pulse 1.2s ease-in-out infinite;
}

.status-title {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.5;
  color: var(--ink);
}

.status-desc {
  margin: 6px 0 0;
  font-size: 12.5px;
  line-height: 1.65;
  color: var(--muted);
  overflow-wrap: anywhere;
}

.status-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin: 12px 0 0;
  padding: 10px 0 0;
  border-top: 1px solid rgba(23, 19, 14, 0.07);
}

.status-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 12px;
  line-height: 1.5;
}

.status-item dt {
  color: var(--muted-2);
}

.status-item dd {
  margin: 0;
  font-weight: 500;
  color: #4f473b;
  font-variant-numeric: tabular-nums;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin: 0 -6px;
  padding: 0;
  list-style: none;
}

.history-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 6px;
  border-radius: 12px;
  transition: background-color 0.16s ease;
}

@media (hover: hover) {
  .history-item:hover {
    background: #f8f3ea;
  }
}

.history-cover {
  flex: none;
  width: 40px;
  height: 40px;
  border-radius: 10px;
}

.history-text {
  flex: 1 1 auto;
  min-width: 0;
}

.history-name {
  margin: 0;
  overflow: hidden;
  font-size: 13px;
  font-weight: 500;
  line-height: 1.45;
  color: var(--ink);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-sub {
  margin: 2px 0 0;
  overflow: hidden;
  font-size: 11.5px;
  line-height: 1.45;
  color: var(--muted-2);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-time {
  flex: none;
  padding-left: 4px;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  color: var(--muted-2);
  white-space: nowrap;
}

.history-empty {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  border: 1px dashed #e2d8c7;
  border-radius: 16px;
  background: var(--bg);
}

.history-empty-icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: #f1eadf;
  color: #8a8071;
}

.history-empty p {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--muted);
}

.history-empty span {
  font-size: 11.5px;
  color: var(--muted-2);
}

.drawer-foot {
  flex: none;
  margin: 0;
  padding: 12px 24px calc(16px + env(safe-area-inset-bottom));
  border-top: 1px solid #efe8dc;
  font-size: 11.5px;
  line-height: 1.55;
  color: var(--muted-2);
}

@media (max-width: 360px) {
  .account-card.is-guest,
  .account-card.is-error {
    flex-wrap: wrap;
  }

  .account-card.is-guest .account-info,
  .account-card.is-error .account-info {
    flex-basis: calc(100% - 56px);
  }

  .account-action-btn {
    width: 100%;
  }
}

@media (max-width: 480px) {
  .drawer-card {
    border-radius: 0;
  }

  .drawer-head {
    padding: 20px 18px 12px;
  }

  .drawer-body {
    gap: 20px;
    padding: 2px 18px 14px;
  }

  .drawer-foot {
    padding: 10px 18px calc(14px + env(safe-area-inset-bottom));
  }
}
</style>
