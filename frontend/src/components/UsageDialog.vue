<script setup>
import AppIcon from './AppIcon.vue';
import BaseDialog from './BaseDialog.vue';

defineProps({
  open: { type: Boolean, default: false },
});

const emit = defineEmits(['close']);

const steps = [
  {
    title: '复制链接',
    text: '在网易云音乐 App 或网页版复制歌曲、歌单、专辑的分享链接；也可以直接输入数字 ID，或输入歌名进行搜索。',
  },
  {
    title: '选择音质',
    text: 'MP3 320 kbps 兼顾体积与听感；FLAC 无损音质适合收藏，需要黑胶会员；M4A 128 kbps 更省流量。点击右上角设置图标 → 账号登录 → 扫码登录，即可使用会员权益；部分歌曲没有更高音质时，会按实际可用音质打包并在结果中提示。',
  },
  {
    title: '点击下载压缩包',
    text: '每次下载都会生成 ZIP 压缩包，内含音乐文件、封面图和逐字歌词（.yrc）；没有逐字歌词时自动附上标准 LRC 歌词。歌单或专辑可以单首下载，也可以一键下载全部。',
  },
];

const linkExamples = [
  { label: '单曲', value: 'music.163.com/song?id=186016' },
  { label: '歌单', value: 'music.163.com/playlist?id=3778678' },
  { label: '专辑', value: 'music.163.com/album?id=18880' },
  { label: '短链 / 直接 ID', value: '163cn.tv/…   ·   186016' },
];
</script>

<template>
  <BaseDialog :open="open" label="使用方法" @close="emit('close')">
    <div class="dialog-card usage-dialog">
      <button type="button" class="dialog-close" aria-label="关闭" @click="emit('close')">
        <AppIcon name="x" :size="18" />
      </button>

      <div class="dialog-head">
        <h2 class="dialog-title">使用方法</h2>
        <p class="dialog-lead">三步完成下载，无需安装任何插件。</p>
      </div>

      <div class="dialog-body">
        <ol class="usage-steps">
          <li v-for="(step, index) in steps" :key="step.title" class="usage-step">
            <span class="step-num" aria-hidden="true">{{ index + 1 }}</span>
            <div class="step-text">
              <h3 class="step-title">{{ step.title }}</h3>
              <p class="step-desc">{{ step.text }}</p>
            </div>
          </li>
        </ol>

        <section class="usage-links" aria-labelledby="usage-links-title">
          <h3 id="usage-links-title" class="section-label">支持的链接格式</h3>
          <ul class="link-examples">
            <li v-for="item in linkExamples" :key="item.label" class="link-example">
              <span class="link-label">{{ item.label }}</span>
              <code class="link-code">{{ item.value }}</code>
            </li>
          </ul>
        </section>

        <div class="usage-tip">
          <AppIcon name="info" :size="16" />
          <p>贴入包含链接的整段分享文案也能自动识别。压缩包内文件按「歌曲名 - 歌手」命名，仅供个人学习与交流，请支持正版音乐。</p>
        </div>
      </div>
    </div>
  </BaseDialog>
</template>

<style scoped>
.usage-dialog {
  display: flex;
  flex-direction: column;
}

.usage-dialog .dialog-body {
  flex: 1 1 auto;
  min-height: 0;
}

.usage-steps {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.usage-step {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

.step-num {
  display: grid;
  place-items: center;
  flex: none;
  width: 30px;
  height: 30px;
  margin-top: 1px;
  border-radius: 10px;
  background: var(--ink);
  color: #fbf8f2;
  font-size: 13px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.step-text {
  min-width: 0;
}

.step-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.5;
  color: var(--ink);
}

.step-desc {
  margin: 4px 0 0;
  font-size: 13.5px;
  line-height: 1.75;
  color: var(--muted);
}

.usage-links {
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid #efe8dc;
}

.section-label {
  margin: 0 0 12px;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.3px;
  color: var(--ink);
}

.link-examples {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.link-example {
  display: flex;
  align-items: center;
  gap: 12px;
}

.link-label {
  flex: 0 0 104px;
  font-size: 12.5px;
  line-height: 1.5;
  color: var(--muted-2);
}

.link-code {
  display: block;
  flex: 1 1 auto;
  min-width: 0;
  padding: 8px 11px;
  overflow-x: auto;
  border: 1px solid #eee6d9;
  border-radius: 10px;
  background: #f5efe5;
  color: #4f473b;
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.5;
  white-space: nowrap;
  scrollbar-width: none;
}

.link-code::-webkit-scrollbar {
  display: none;
}

.usage-tip {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin-top: 20px;
  padding: 12px 14px;
  border-radius: 14px;
  background: #f7f1e7;
  color: #6a6153;
}

.usage-tip :deep(.app-icon) {
  margin-top: 2px;
  color: #8a8071;
}

.usage-tip p {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.7;
}

@media (max-width: 560px) {
  .usage-step {
    gap: 12px;
  }

  .step-desc {
    font-size: 13px;
  }

  .link-example {
    flex-direction: column;
    align-items: stretch;
    gap: 4px;
  }

  .link-label {
    flex: none;
  }
}
</style>
