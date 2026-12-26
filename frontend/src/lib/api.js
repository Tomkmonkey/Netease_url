import { isValidSizeLabel, normalizeImageUrl } from './format';

export class ApiError extends Error {
  constructor(message, { status = 0, code = '', cause } = {}) {
    super(message || '请求失败，请稍后重试');
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    if (cause !== undefined) this.cause = cause;
  }
}

const API_BASE = String(import.meta.env.VITE_API_BASE || '').replace(/\/+$/, '');

function apiUrl(path) {
  return `${API_BASE}${path}`;
}

async function readJson(response) {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

function buildQuery(query) {
  if (!query) return '';
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null && value !== '') {
      params.set(key, String(value));
    }
  }
  const serialized = params.toString();
  return serialized ? `?${serialized}` : '';
}

async function request(path, { method = 'GET', query, body, signal } = {}) {
  const url = `${apiUrl(path)}${buildQuery(query)}`;
  const headers = { Accept: 'application/json' };
  let payloadBody;
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
    payloadBody = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(url, { method, headers, body: payloadBody, signal });
  } catch (error) {
    if (error?.name === 'AbortError') throw error;
    throw new ApiError('无法连接服务，请确认后端服务已启动后重试', { cause: error });
  }

  const payload = await readJson(response);

  if (!response.ok) {
    throw new ApiError(payload?.message || `请求失败（${response.status}）`, {
      status: response.status,
      code: payload?.error_code || '',
    });
  }
  if (!payload || typeof payload !== 'object') {
    throw new ApiError('服务返回了无法识别的响应，请稍后重试', { status: response.status });
  }
  if (payload.success === false || (typeof payload.status === 'number' && payload.status >= 400)) {
    throw new ApiError(payload.message || '请求失败，请稍后重试', {
      status: payload.status || response.status,
      code: payload.error_code || '',
    });
  }
  return payload.data;
}

function normalizeTrack(raw) {
  return {
    id: raw?.id !== undefined && raw?.id !== null ? String(raw.id) : '',
    name: raw?.name || '未知歌曲',
    artists: raw?.artists || raw?.artist_string || '未知歌手',
    album: raw?.album || '',
    cover: normalizeImageUrl(raw?.picUrl || '', 120),
  };
}

export async function fetchSong({ token, level, signal }) {
  const data = await request('/song', {
    method: 'POST',
    body: { url: token, level, type: 'json' },
    signal,
  });
  if (!data) throw new ApiError('未找到歌曲信息');

  const url = typeof data.url === 'string' ? data.url.trim() : '';
  const urlAvailable =
    typeof data.url_available === 'boolean'
      ? data.url_available
      : /^https?:\/\//i.test(url);
  return {
    id: data.id !== undefined && data.id !== null ? String(data.id) : '',
    name: data.name || '未知歌曲',
    artist: data.ar_name || '未知歌手',
    album: data.al_name || '',
    cover: normalizeImageUrl(data.pic || '', 300),
    size: isValidSizeLabel(data.size) ? data.size.trim() : '',
    level: data.level || level,
    type: data.type || '',
    bitrate: data.bitrate || 0,
    urlAvailable,
    unavailableReason:
      typeof data.unavailable_reason === 'string' ? data.unavailable_reason.trim() : '',
  };
}

export async function fetchPlaylist(id, signal) {
  const data = await request('/playlist', { query: { id }, signal });
  const playlist = data?.playlist;
  if (!playlist) throw new ApiError('歌单数据为空，请稍后重试');
  const tracks = Array.isArray(playlist.tracks) ? playlist.tracks.map(normalizeTrack) : [];
  return {
    title: playlist.name || '未命名歌单',
    cover: normalizeImageUrl(playlist.coverImgUrl || '', 300),
    creator: playlist.creator || '',
    description: String(playlist.description || '').trim(),
    tracks,
  };
}

export async function fetchAlbum(id, signal) {
  const data = await request('/album', { query: { id }, signal });
  const album = data?.album;
  if (!album) throw new ApiError('专辑数据为空，请稍后重试');
  const tracks = Array.isArray(album.songs) ? album.songs.map(normalizeTrack) : [];
  return {
    title: album.name || '未命名专辑',
    cover: normalizeImageUrl(album.coverImgUrl || '', 300),
    creator: album.artist || '',
    description: String(album.description || '').trim(),
    tracks,
  };
}

export async function searchSongs(keyword, { limit = 30, signal } = {}) {
  const data = await request('/search', { query: { keyword, limit }, signal });
  const list = Array.isArray(data) ? data : [];
  return list.map(normalizeTrack);
}

export async function resolveShortLink(url, signal) {
  const data = await request('/resolve', { query: { url }, signal });
  const type = String(data?.type || '');
  const id = data?.id !== undefined && data?.id !== null ? String(data.id) : '';
  if (!['song', 'playlist', 'album'].includes(type) || !id) {
    throw new ApiError('未能识别短链接指向的内容');
  }
  return { kind: type, id, url: data.url || url };
}

export async function fetchLoginStatus(signal) {
  return request('/login/status', { signal });
}

export async function createQrLogin(signal) {
  return request('/login/qr/create', { method: 'POST', signal });
}

export async function checkQrLogin(key, signal) {
  return request('/login/qr/check', { query: { key }, signal });
}

export async function logoutAccount(signal) {
  return request('/login/logout', { method: 'POST', signal });
}

export async function fetchHealth(signal) {
  const data = await request('/health', { signal });
  return {
    cookieStatus: data?.cookie_status || 'unknown',
    cookieCount: Number(data?.cookie_count || 0),
    version: data?.version || '',
    timestamp: data?.timestamp || 0,
  };
}

function filenameFromDisposition(value) {
  if (!value) return '';
  const utf8Match = /filename\*=UTF-8''([^;]+)/i.exec(value);
  if (utf8Match) {
    try {
      return decodeURIComponent(utf8Match[1].trim().replace(/^"|"$/g, ''));
    } catch {
      /* fall through to the ASCII variant */
    }
  }
  const plainMatch = /filename="?([^";]+)"?/i.exec(value);
  return plainMatch ? plainMatch[1].trim() : '';
}

export async function downloadSong({ id, quality, signal }) {
  let response;
  try {
    response = await fetch(apiUrl('/download'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'audio/*, application/json' },
      body: JSON.stringify({ id, quality }),
      signal,
    });
  } catch (error) {
    if (error?.name === 'AbortError') throw error;
    throw new ApiError('无法连接服务，请确认后端服务已启动后重试', { cause: error });
  }

  const contentType = (response.headers.get('Content-Type') || '').toLowerCase();

  if (!response.ok) {
    const payload = await readJson(response);
    throw new ApiError(payload?.message || `下载失败（${response.status}）`, {
      status: response.status,
      code: payload?.error_code || '',
    });
  }

  if (contentType.includes('application/json') || contentType.includes('text/html')) {
    const payload = contentType.includes('application/json') ? await readJson(response) : null;
    throw new ApiError(
      payload?.message && payload.success === false ? payload.message : '下载失败：服务返回了异常内容，请稍后重试',
      { status: response.status, code: payload?.error_code || '' },
    );
  }

  let blob;
  try {
    blob = await response.blob();
  } catch (error) {
    if (error?.name === 'AbortError') throw error;
    throw new ApiError('下载中断，请检查网络后重试', { cause: error });
  }
  if (!blob || blob.size === 0) {
    throw new ApiError('下载失败：服务返回了空文件，请重试');
  }

  const headerName = response.headers.get('X-Download-Filename');
  let filename = '';
  if (headerName) {
    try {
      filename = decodeURIComponent(headerName);
    } catch {
      filename = headerName;
    }
  }
  if (!filename) filename = filenameFromDisposition(response.headers.get('Content-Disposition'));

  const meta = {
    level: (response.headers.get('X-Download-Level') || '').trim().toLowerCase(),
    type: (response.headers.get('X-Download-Type') || '').trim().toLowerCase(),
    lyric: (response.headers.get('X-Lyric-Format') || '').trim().toLowerCase(),
  };

  return {
    blob,
    filename: filename || 'music-download.zip',
    contentType,
    meta,
  };
}
