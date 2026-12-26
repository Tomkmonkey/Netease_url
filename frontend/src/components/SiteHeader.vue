<script setup>
import settingsIcon from '../assets/settings-icon.png';

const emit = defineEmits(['home', 'open-info', 'open-settings']);
</script>

<template>
  <header class="site-header">
    <a class="brand" href="/" aria-label="音乐下载 · 返回首页" @click.prevent="emit('home')">
      <span class="brand-logo" aria-hidden="true">
        <svg
          width="18"
          height="18"
          viewBox="0 0 24 24"
          fill="none"
          stroke="#FBF8F2"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          focusable="false"
        >
          <path d="M9 18V5l12-2v13" />
          <circle cx="6" cy="18" r="3" />
          <circle cx="18" cy="16" r="3" />
        </svg>
      </span>
      <span class="brand-name">音乐下载</span>
    </a>

    <nav class="site-nav" aria-label="主导航">
      <button type="button" class="nav-link" @click="emit('open-info', 'usage')">使用方法</button>
      <button type="button" class="nav-link" @click="emit('open-info', 'faq')">常见问题</button>
      <button type="button" class="settings-btn" aria-label="设置" title="设置" @click="emit('open-settings')">
        <img :src="settingsIcon" alt="" width="32" height="32" draggable="false" />
      </button>
    </nav>
  </header>
</template>

<style scoped>
.site-header {
  position: relative;
  z-index: 5;
  flex: none;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  height: var(--header-h);
  padding: 0 64px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 11px;
  height: 32px;
  color: var(--ink);
  text-decoration: none;
  border-radius: 10px;
}

.brand:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 4px;
}

.brand-logo {
  display: grid;
  place-items: center;
  flex: none;
  width: 32px;
  height: 32px;
  border-radius: 10px;
  background: var(--ink);
}

.brand-logo svg {
  display: block;
}

.brand-name {
  font-size: 19px;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: 1.5px;
  color: var(--ink);
  white-space: nowrap;
}

/* The 297px rail reproduces the 1440px design exactly (items start at x=1079). */
.site-nav {
  display: flex;
  align-items: center;
  gap: 34px;
  width: 297px;
  height: 32px;
}

.nav-link {
  position: relative;
  display: inline-flex;
  align-items: center;
  height: 32px;
  padding: 0;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--muted);
  font-family: inherit;
  font-size: 14px;
  font-weight: 400;
  line-height: 1.2;
  white-space: nowrap;
  cursor: pointer;
  transition: color 0.18s ease;
}

.nav-link::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: 4px;
  left: 0;
  height: 1.5px;
  border-radius: 2px;
  background: currentColor;
  transform: scaleX(0);
  transform-origin: left center;
  transition: transform 0.22s cubic-bezier(0.22, 0.8, 0.36, 1);
}

@media (hover: hover) {
  .nav-link:hover {
    color: var(--ink);
  }

  .nav-link:hover::after {
    transform: scaleX(1);
  }
}

.nav-link:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 3px;
}

.settings-btn {
  display: grid;
  place-items: center;
  flex: none;
  width: 32px;
  height: 32px;
  padding: 0;
  border: 0;
  border-radius: 10px;
  background: transparent;
  opacity: 0.78;
  cursor: pointer;
  transition:
    opacity 0.18s ease,
    background-color 0.18s ease,
    transform 0.14s ease;
}

.settings-btn img {
  width: 32px;
  height: 32px;
  pointer-events: none;
  user-select: none;
}

@media (hover: hover) {
  .settings-btn:hover {
    opacity: 1;
    background: rgba(23, 19, 14, 0.055);
  }
}

.settings-btn:active {
  transform: scale(0.95);
}

.settings-btn:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
  opacity: 1;
}

@media (max-width: 1199px) {
  .site-header {
    padding: 0 32px;
  }

  .site-nav {
    gap: 28px;
    width: auto;
  }
}

@media (max-width: 640px) {
  .site-header {
    align-items: center;
    padding: 0 20px;
  }

  .brand {
    gap: 10px;
  }

  .brand-name {
    font-size: 18px;
    letter-spacing: 1px;
  }

  .site-nav {
    gap: 14px;
  }

  .nav-link {
    font-size: 13px;
  }
}

@media (max-width: 360px) {
  .site-header {
    padding: 0 16px;
  }

  .site-nav {
    gap: 12px;
  }

  .brand-name {
    letter-spacing: 0.6px;
  }
}
</style>
