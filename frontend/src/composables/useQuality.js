import { computed, ref, watch } from 'vue';
import { DEFAULT_QUALITY_ID, QUALITIES, findQuality } from '../lib/qualities';

const STORAGE_KEY = 'music-download:quality:v1';

function readQuality() {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    return QUALITIES.some((quality) => quality.id === saved) ? saved : DEFAULT_QUALITY_ID;
  } catch {
    return DEFAULT_QUALITY_ID;
  }
}

const qualityId = ref(readQuality());

watch(qualityId, (value) => {
  try {
    window.localStorage.setItem(STORAGE_KEY, value);
  } catch {
    /* storage can be unavailable in private mode; the choice still works for this visit */
  }
});

const quality = computed(() => findQuality(qualityId.value));

export function useQuality() {
  return { qualityId, quality };
}
