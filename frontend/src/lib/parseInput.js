const ZERO_WIDTH_RE = /[​-‍﻿]/g;
const URL_RE = /https?:\/\/[^\s<>"'，。；、！？）】》]+/i;
const TRAILING_PUNCTUATION_RE = /[),.;!?，。；、！？）】》]+$/u;

export function extractUrl(text) {
  const match = String(text).match(URL_RE);
  if (!match) return '';
  return match[0].replace(TRAILING_PUNCTUATION_RE, '');
}

function isNeteaseHost(host) {
  return host === 'music.163.com' || host.endsWith('.music.163.com');
}

function isShortHost(host) {
  return host === '163cn.tv' || host === 'www.163cn.tv';
}

function safeUrl(value) {
  try {
    return new URL(value);
  } catch {
    return null;
  }
}

/**
 * Classifies a music.163.com URL as a song, playlist or album link.
 * Handles both regular query links and hash-routed links such as /#/song?id=123.
 */
export function classifyNeteaseUrl(url, raw = '') {
  const route = `${url.pathname}${url.hash}`.toLowerCase();
  const pathRoute = `${url.pathname}/${(url.hash.split('?')[0] || '').toLowerCase()}`;

  const searchParams = url.searchParams;
  const hashQuery = url.hash.includes('?') ? url.hash.slice(url.hash.indexOf('?') + 1) : '';
  const hashParams = new URLSearchParams(hashQuery);
  const pathIdMatch = route.match(/\/(?:song|playlist|album)\/(\d+)/);

  const candidateId = searchParams.get('id') || hashParams.get('id') || pathIdMatch?.[1] || '';
  const id = /^\d+$/.test(candidateId) ? candidateId : '';

  let kind = '';
  if (/\/album(?:\/|$)/.test(pathRoute)) kind = 'album';
  else if (/\/playlist(?:\/|$)/.test(pathRoute) || /discover\/toplist/.test(pathRoute)) kind = 'playlist';
  else if (/\/song(?:\/|$)/.test(pathRoute)) kind = 'song';

  if (!kind) {
    return { kind: 'unsupported', reason: '暂不支持该类型的网易云链接，请粘贴歌曲、歌单或专辑链接' };
  }
  if (!id) {
    return { kind: 'unsupported', reason: '无法从链接中识别内容 ID，请复制完整链接后重试' };
  }
  return { kind, id, token: id, url: url.href, raw };
}

/**
 * Turns raw user input into one of:
 *  - { kind: 'empty' }
 *  - { kind: 'song', id, token }
 *  - { kind: 'playlist' | 'album', id, token }
 *  - { kind: 'short', url }
 *  - { kind: 'keyword', keyword }
 *  - { kind: 'unsupported', reason }
 */
export function parseInput(rawValue) {
  const raw = String(rawValue ?? '').replace(ZERO_WIDTH_RE, '').trim();
  if (!raw) return { kind: 'empty' };

  const extracted = extractUrl(raw);
  if (extracted) {
    const url = safeUrl(extracted);
    if (!url) return { kind: 'unsupported', reason: '链接格式不正确，请检查后重试' };

    const host = url.hostname.toLowerCase();
    if (isShortHost(host)) return { kind: 'short', url: url.href, raw };
    if (isNeteaseHost(host)) return classifyNeteaseUrl(url, raw);

    return {
      kind: 'unsupported',
      reason: '仅支持网易云音乐链接（music.163.com 或 163cn.tv）',
    };
  }

  if (/^(?:https?:\/\/|www\.)/i.test(raw)) {
    return { kind: 'unsupported', reason: '链接格式不正确，请检查后重试' };
  }

  if (/^\d{3,}$/.test(raw)) {
    return { kind: 'song', id: raw, token: raw, raw };
  }

  return { kind: 'keyword', keyword: raw, raw };
}
