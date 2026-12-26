import { onBeforeUnmount, onMounted, ref } from 'vue';

export function useMediaQuery(query) {
  const matches = ref(false);
  let mediaQuery = null;

  const update = (event) => {
    matches.value = event.matches;
  };

  onMounted(() => {
    if (typeof window === 'undefined' || !window.matchMedia) return;
    mediaQuery = window.matchMedia(query);
    matches.value = mediaQuery.matches;
    mediaQuery.addEventListener('change', update);
  });

  onBeforeUnmount(() => {
    mediaQuery?.removeEventListener('change', update);
  });

  return matches;
}
