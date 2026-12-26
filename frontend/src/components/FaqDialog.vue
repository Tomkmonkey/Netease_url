<script setup>
import AppIcon from './AppIcon.vue';
import BaseDialog from './BaseDialog.vue';

defineProps({
  open: { type: Boolean, default: false },
});

const emit = defineEmits(['close']);

const faqs = [
  {
    q: '支持哪些链接和输入？',
    a: '支持网易云音乐的歌曲、歌单、专辑分享链接，163cn.tv 短链，以及直接输入数字 ID；也可以直接输入歌名搜索歌曲。粘贴包含链接的整段分享文案也能自动识别。',
  },
  {
    q: '下载的压缩包里有什么？',
    a: '每次下载都会生成一个 ZIP 压缩包：包含音乐文件、封面图，以及逐字歌词（.yrc）。如果歌曲没有逐字歌词，会自动改用标准 LRC 歌词（.lrc）；两者都没有时会省略歌词文件并在结果中标注。',
  },
  {
    q: '为什么选择的音质和实际下载的不一样？',
    a: '每首歌可用的最高音质不同。若所选音质没有音源，服务端会自动返回该歌曲可用的最高音质（例如选择 FLAC 实际得到 MP3 320 kbps），压缩包文件名和结果卡片都会显示实际音质。',
  },
  {
    q: '为什么提示只能获取试听片段？',
    a: '部分歌曲需要有效的黑胶会员账号才能获取完整音频，否则只能得到约 45 秒的试听片段，系统会停止打包并给出提示。请点击右上角设置图标 → 账号登录 → 扫码登录，使用网易云音乐 App 扫码登录黑胶会员账号后重试。',
  },
  {
    q: '歌单或专辑可以全部下载吗？',
    a: '可以。解析歌单或专辑后点击「下载全部」，会按顺序逐首打包下载，每首歌一个 ZIP 压缩包，并显示进度；下载过程中可以随时点击「停止」。如果浏览器询问是否允许下载多个文件，请选择允许。',
  },
  {
    q: '下载失败怎么办？',
    a: '先确认链接是否有效、网络是否正常，再尝试切换其他音质。如果仍然失败，可能是歌曲存在版权限制、音频地址失效或音乐接口暂时不可用；可以点击右上角的设置图标查看服务状态。',
  },
  {
    q: '如何登录 / 退出黑胶会员账号？',
    a: '点击右上角设置图标，在「账号登录」中点击「扫码登录」，使用网易云音乐 App 扫描二维码并在手机上确认即可。登录凭据仅保存在服务端 cookie.txt，不会返回给浏览器；登录后可随时在同一位置退出登录。免费歌曲无需登录即可解析和打包。',
  },
];
</script>

<template>
  <BaseDialog :open="open" label="常见问题" @close="emit('close')">
    <div class="dialog-card faq-dialog">
      <button type="button" class="dialog-close" aria-label="关闭" @click="emit('close')">
        <AppIcon name="x" :size="18" />
      </button>

      <div class="dialog-head">
        <h2 class="dialog-title">常见问题</h2>
        <p class="dialog-lead">关于音质、链接识别和批量下载的常见疑问。</p>
      </div>

      <div class="dialog-body">
        <div class="faq-list">
          <details v-for="(item, index) in faqs" :key="item.q" class="faq-item" :open="index === 0">
            <summary class="faq-question">
              <span>{{ item.q }}</span>
              <AppIcon name="chevron-down" :size="16" class="faq-chevron" />
            </summary>
            <p class="faq-answer">{{ item.a }}</p>
          </details>
        </div>
      </div>
    </div>
  </BaseDialog>
</template>

<style scoped>
.faq-dialog {
  display: flex;
  flex-direction: column;
}

.faq-dialog .dialog-body {
  flex: 1 1 auto;
  min-height: 0;
}

.faq-list {
  display: flex;
  flex-direction: column;
}

.faq-item {
  border-bottom: 1px solid #efe8dc;
}

.faq-item:last-child {
  border-bottom: none;
}

.faq-question {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 15px 2px;
  border-radius: 6px;
  font-size: 14.5px;
  font-weight: 500;
  line-height: 1.55;
  color: var(--ink);
  list-style: none;
  cursor: pointer;
  user-select: none;
}

.faq-question::-webkit-details-marker {
  display: none;
}

.faq-question:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}

.faq-chevron {
  flex: none;
  color: #8a8071;
  transition: transform 0.2s ease;
}

.faq-item[open] .faq-chevron {
  transform: rotate(180deg);
}

.faq-answer {
  margin: -2px 0 0;
  padding: 0 26px 16px 2px;
  font-size: 13.5px;
  line-height: 1.8;
  color: var(--muted);
}

@media (max-width: 560px) {
  .faq-question {
    padding: 13px 2px;
    font-size: 14px;
  }

  .faq-answer {
    padding-bottom: 14px;
    font-size: 13px;
    line-height: 1.75;
  }
}
</style>
