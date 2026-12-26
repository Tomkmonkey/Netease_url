import { ref } from 'vue';

const STORAGE_KEY = 'music-download:history:v1';
const MAX_ITEMS = 12;

function readHistory() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((item) => item && typeof item === 'object' && item.name).slice(0, MAX_ITEMS);
  } catch {
    return [];
  }
}

const history = ref(readHistory());

function persist() {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(history.value));
  } catch {
    /* ignore quota / privacy-mode failures */
  }
}

export function useHistory() {
  function add(entry) {
    const item = {
      name: entry.name || '未知歌曲',
      artist: entry.artist || '',
      album: entry.album || '',
      cover: entry.cover || '',
      qualityId: entry.qualityId || '',
      qualityLabel: entry.qualityLabel || '',
      filename: entry.filename || '',
      at: entry.at || Date.now(),
    };
    history.value = [item, ...history.value].slice(0, MAX_ITEMS);
    persist();
  }

  function clear() {
    history.value = [];
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      /* ignore */
    }
  }

  return { history, add, clear };
}
