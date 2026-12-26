import { ref } from 'vue';

const toasts = ref([]);
const timers = new Map();
let seq = 0;

function dismiss(id) {
  const timer = timers.get(id);
  if (timer) {
    clearTimeout(timer);
    timers.delete(id);
  }
  toasts.value = toasts.value.filter((toast) => toast.id !== id);
}

function notify(message, type = 'info', duration) {
  const text = String(message || '').trim();
  if (!text) return;
  if (toasts.value.some((toast) => toast.message === text && toast.type === type)) return;

  const id = ++seq;
  toasts.value.push({ id, message: text, type });
  while (toasts.value.length > 2) {
    const oldest = toasts.value.shift();
    const timer = timers.get(oldest.id);
    if (timer) clearTimeout(timer);
    timers.delete(oldest.id);
  }

  const ttl = duration ?? (type === 'error' ? 5200 : 3600);
  timers.set(
    id,
    setTimeout(() => dismiss(id), ttl),
  );
}

export function useToast() {
  return { toasts, notify, dismiss };
}
