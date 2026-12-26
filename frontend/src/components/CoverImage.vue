<script setup>
import { ref, watch } from 'vue';
import AppIcon from './AppIcon.vue';

const props = defineProps({
  src: { type: String, default: '' },
  alt: { type: String, default: '' },
  icon: { type: String, default: 'music' },
  iconSize: { type: [Number, String], default: 20 },
});

const failed = ref(false);
const loaded = ref(false);

watch(
  () => props.src,
  () => {
    failed.value = false;
    loaded.value = false;
  },
);
</script>

<template>
  <AppIcon :name="icon" :size="iconSize" class="cover-fallback" />
  <img
    v-if="src && !failed"
    :class="{ 'is-loaded': loaded }"
    :src="src"
    :alt="alt"
    loading="lazy"
    decoding="async"
    referrerpolicy="no-referrer"
    draggable="false"
    @load="loaded = true"
    @error="failed = true"
  />
</template>
