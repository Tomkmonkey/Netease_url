const FALLBACK_ERROR = '操作失败，请稍后重试';

export function formatError(error) {
  if (!error) return FALLBACK_ERROR;
  if (error.name === 'AbortError') return '已取消';
  const message = typeof error === 'string' ? error : error.message;
  return message ? String(message) : FALLBACK_ERROR;
}

/**
 * NetEase image URLs can come back as http:// or protocol-relative.
 * Force https and request a square thumbnail of the given size.
 */
export function normalizeImageUrl(url, size) {
  if (!url || typeof url !== 'string') return '';
  let out = url.trim();
  if (!out) return '';
  if (out.startsWith('//')) out = `https:${out}`;
  else if (/^http:\/\//i.test(out)) out = out.replace(/^http:\/\//i, 'https://');
  if (size && /^https:\/\//i.test(out) && !/[?&]param=/i.test(out)) {
    out += `${out.includes('?') ? '&' : '?'}param=${size}y${size}`;
  }
  return out;
}

export function isValidSizeLabel(value) {
  if (!value || typeof value !== 'string') return false;
  const trimmed = value.trim();
  if (!/^\d+(?:\.\d+)?\s*(?:B|KB|MB|GB)$/i.test(trimmed)) return false;
  return !/^0(?:\.0+)?\s*B$/i.test(trimmed);
}

export function saveBlob(blob, filename) {
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = objectUrl;
  link.download = filename || 'music-download';
  link.rel = 'noopener';
  link.style.display = 'none';
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(objectUrl), 60000);
}

export function formatHistoryTime(timestamp) {
  const date = new Date(timestamp);
  if (Number.isNaN(date.getTime())) return '';
  const now = new Date();
  const pad = (value) => String(value).padStart(2, '0');
  const hm = `${pad(date.getHours())}:${pad(date.getMinutes())}`;
  const sameDay =
    date.getFullYear() === now.getFullYear() &&
    date.getMonth() === now.getMonth() &&
    date.getDate() === now.getDate();
  if (sameDay) return `今天 ${hm}`;
  if (date.getFullYear() === now.getFullYear()) {
    return `${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${hm}`;
  }
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}
