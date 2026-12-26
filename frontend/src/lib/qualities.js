export const QUALITIES = Object.freeze([
  Object.freeze({
    id: 'mp3',
    apiLevel: 'exhigh',
    format: 'MP3',
    detail: '320 kbps',
    label: 'MP3 320 kbps',
  }),
  Object.freeze({
    id: 'flac',
    apiLevel: 'lossless',
    format: 'FLAC',
    detail: '无损音质',
    label: 'FLAC 无损音质',
  }),
  Object.freeze({
    id: 'm4a',
    apiLevel: 'standard',
    format: 'M4A',
    detail: '128 kbps',
    label: 'M4A 128 kbps',
  }),
]);

export const DEFAULT_QUALITY_ID = 'mp3';

export const LEVEL_LABELS = Object.freeze({
  standard: 'MP3 128 kbps',
  higher: 'MP3 192 kbps',
  exhigh: 'MP3 320 kbps',
  lossless: 'FLAC 无损音质',
  hires: 'Hi-Res 无损',
  jyeffect: '高清臻音',
  sky: '沉浸环绕声',
  jymaster: '超清母带',
  vivid: '臻音全景声',
  dolby: '杜比全景声',
});

export function findQuality(id) {
  return QUALITIES.find((quality) => quality.id === id) || QUALITIES[0];
}

/** 把服务端实际返回的音质等级转换为界面显示名称 */
export function levelLabel(level, type = '') {
  const lvl = String(level || '').toLowerCase();
  const kind = String(type || '').toLowerCase();
  if (!lvl) return '';
  if (lvl === 'standard' && ['m4a', 'mp4', 'aac'].includes(kind)) return 'M4A 128 kbps';
  if (lvl === 'lossless' && kind && kind !== 'flac') return `${kind.toUpperCase()} 无损音质`;
  return LEVEL_LABELS[lvl] || '';
}

/**
 * 服务端在所选音质没有音源时会自动返回最高可用音质。
 * 返回实际显示名称，以及需要告知用户的音质变化说明。
 */
export function resolveActualQuality(requestedQuality, meta = {}) {
  const actualLevel = String(meta.level || '').toLowerCase();
  const actualLabel = levelLabel(actualLevel, meta.type);
  if (actualLevel && actualLabel && actualLevel !== requestedQuality.apiLevel) {
    return {
      label: actualLabel,
      downgraded: true,
      note: `该歌曲没有「${requestedQuality.label}」音源，已按实际可用音质（${actualLabel}）打包。`,
    };
  }
  return { label: requestedQuality.label, downgraded: false, note: '' };
}
