import { computed, reactive } from 'vue';
import * as api from '../lib/api';
import { formatError, saveBlob } from '../lib/format';
import { parseInput } from '../lib/parseInput';
import { resolveActualQuality } from '../lib/qualities';
import { useHistory } from './useHistory';
import { useQuality } from './useQuality';
import { useToast } from './useToast';

function createMeta() {
  return { title: '', subtitle: '', description: '', cover: '', count: 0 };
}

function createBatch() {
  return {
    active: false,
    stopRequested: false,
    total: 0,
    finished: 0,
    failed: 0,
    currentKey: null,
    qualityId: '',
  };
}

/**
 * Orchestrates parsing, resolving, downloading and batch downloads.
 * Every async run carries a sequence number so stale responses can never
 * overwrite the result of a newer request.
 */
export function useDownloadFlow() {
  const { quality } = useQuality();
  const { notify } = useToast();
  const { add: addHistory } = useHistory();

  const state = reactive({
    view: 'idle', // 'idle' | 'song' | 'list'
    formError: '',
    single: {
      status: 'idle', // 'idle' | 'resolving' | 'downloading' | 'done' | 'error'
      token: '',
      rawInput: '',
      qualityId: '',
      qualityLabel: '',
      qualityNote: '',
      lyricFormat: '',
      song: null,
      error: '',
    },
    list: {
      status: 'idle', // 'idle' | 'loading' | 'ready' | 'error'
      type: '', // 'playlist' | 'album' | 'search'
      query: '',
      meta: createMeta(),
      tracks: [],
      tasks: {},
      error: '',
      batch: createBatch(),
    },
  });

  let singleController = null;
  let listController = null;
  let batchController = null;
  const taskControllers = new Map();
  let requestSeq = 0;

  function abortAll() {
    singleController?.abort();
    singleController = null;
    listController?.abort();
    listController = null;
    batchController?.abort();
    batchController = null;
    for (const controller of taskControllers.values()) controller.abort();
    taskControllers.clear();
  }

  function resetSingle() {
    Object.assign(state.single, {
      status: 'idle',
      token: '',
      rawInput: '',
      qualityId: '',
      qualityLabel: '',
      qualityNote: '',
      lyricFormat: '',
      song: null,
      error: '',
    });
  }

  function resetList() {
    state.list.status = 'idle';
    state.list.type = '';
    state.list.query = '';
    state.list.meta = createMeta();
    state.list.tracks = [];
    state.list.tasks = {};
    state.list.error = '';
    state.list.batch = createBatch();
  }

  const isSingleBusy = computed(
    () =>
      state.view === 'song' &&
      (state.single.status === 'resolving' || state.single.status === 'downloading'),
  );
  const isListLoading = computed(
    () => state.view === 'list' && state.list.status === 'loading',
  );
  const isSubmitting = computed(() => isSingleBusy.value || isListLoading.value);
  const busyLabel = computed(() => {
    if (!isListLoading.value) return '下载中';
    return state.list.type === 'search' ? '搜索中' : '解析中';
  });
  const hasPanel = computed(() => state.view !== 'idle');

  function clearFormError() {
    if (state.formError) state.formError = '';
  }

  async function submit(rawInput) {
    if (isSubmitting.value) return { ok: false, busy: true };

    const raw = String(rawInput ?? '');
    const parsed = parseInput(raw);

    if (parsed.kind === 'empty') {
      state.formError = '请先粘贴音乐链接、歌曲 ID，或输入歌名搜索';
      return { ok: false, focus: true };
    }
    if (parsed.kind === 'unsupported') {
      state.formError = parsed.reason || '暂不支持该输入，请检查后重试';
      return { ok: false, focus: true };
    }

    state.formError = '';

    if (parsed.kind === 'song') return startSingle({ ...parsed, raw });
    if (parsed.kind === 'playlist' || parsed.kind === 'album') {
      return startCollection({ ...parsed, raw });
    }
    if (parsed.kind === 'keyword') return startSearch({ ...parsed, raw });
    if (parsed.kind === 'short') return startShortLink(parsed.url, raw);
    return { ok: false };
  }

  async function startShortLink(url, raw) {
    abortAll();
    const seq = ++requestSeq;
    resetList();

    const q = quality.value;
    Object.assign(state.single, {
      status: 'resolving',
      token: '',
      rawInput: raw,
      qualityId: q.id,
      qualityLabel: q.label,
      qualityNote: '',
      lyricFormat: '',
      song: null,
      error: '',
    });
    state.view = 'song';

    const controller = new AbortController();
    singleController = controller;

    let resolved = null;
    try {
      resolved = await api.resolveShortLink(url, controller.signal);
    } catch (error) {
      if (error?.name === 'AbortError' || seq !== requestSeq) return { ok: false, aborted: true };
      // Older backends may not expose /resolve; fall back to the song flow,
      // which lets the server resolve song short links on its own.
    }
    if (seq !== requestSeq) return { ok: false, aborted: true };
    if (singleController === controller) singleController = null;

    if (resolved?.kind === 'song') {
      return startSingle({
        kind: 'song',
        id: resolved.id,
        token: resolved.id || resolved.url,
        raw,
      });
    }
    if (resolved?.kind === 'playlist' || resolved?.kind === 'album') {
      return startCollection({ kind: resolved.kind, id: resolved.id, token: resolved.id, raw });
    }
    return startSingle({ kind: 'song', id: '', token: url, raw });
  }

  async function startSingle(parsed) {
    abortAll();
    const seq = ++requestSeq;
    resetList();

    const q = quality.value;
    const token = parsed.token || parsed.id || '';
    Object.assign(state.single, {
      status: 'resolving',
      token,
      rawInput: parsed.raw || token,
      qualityId: q.id,
      qualityLabel: q.label,
      qualityNote: '',
      lyricFormat: '',
      song: null,
      error: '',
    });
    state.view = 'song';

    const controller = new AbortController();
    singleController = controller;

    let song;
    try {
      song = await api.fetchSong({ token, level: q.apiLevel, signal: controller.signal });
    } catch (error) {
      if (error?.name === 'AbortError' || seq !== requestSeq) return { ok: false, aborted: true };
      if (singleController === controller) singleController = null;
      state.single.status = 'error';
      state.single.error = formatError(error);
      return { ok: false };
    }
    if (seq !== requestSeq) return { ok: false, aborted: true };

    state.single.song = song;
    if (!song.urlAvailable) {
      if (singleController === controller) singleController = null;
      state.single.status = 'error';
      state.single.error =
        song.unavailableReason ||
        '当前音质暂不可用，可能是版权限制或该音质不支持，请切换其他音质后重试。';
      return { ok: false };
    }

    return runSingleDownload(seq, controller, q);
  }

  async function runSingleDownload(seq, controller, qualityOption) {
    state.single.status = 'downloading';
    state.single.error = '';

    try {
      const { blob, filename, meta } = await api.downloadSong({
        id: state.single.token,
        quality: qualityOption.apiLevel,
        signal: controller.signal,
      });
      if (seq !== requestSeq) return { ok: false, aborted: true };

      saveBlob(blob, filename);

      // 服务端可能返回实际可用音质（如选 FLAC 但最高只有 MP3 320K）
      const actual = resolveActualQuality(qualityOption, meta);
      state.single.qualityLabel = actual.label;
      state.single.qualityNote = actual.note;
      state.single.lyricFormat = meta?.lyric || '';
      state.single.status = 'done';

      const song = state.single.song;
      addHistory({
        name: song?.name || filename,
        artist: song?.artist || '',
        album: song?.album || '',
        cover: song?.cover || '',
        qualityId: qualityOption.id,
        qualityLabel: actual.label,
        filename,
        at: Date.now(),
      });
      notify(`《${song?.name || '歌曲'}》压缩包下载完成`, 'success');
      return { ok: true };
    } catch (error) {
      if (error?.name === 'AbortError' || seq !== requestSeq) return { ok: false, aborted: true };
      state.single.status = 'error';
      state.single.error = formatError(error);
      return { ok: false };
    } finally {
      if (singleController === controller) singleController = null;
    }
  }

  function retrySingle() {
    if (isSingleBusy.value || state.view !== 'song') return;
    const { token, rawInput } = state.single;
    if (!token) return;
    startSingle({ kind: 'song', token, raw: rawInput });
  }

  function cancelSingle() {
    if (state.view !== 'song') return;
    const wasBusy = isSingleBusy.value;
    requestSeq += 1;
    abortAll();
    resetSingle();
    state.view = 'idle';
    if (wasBusy) notify('已取消下载', 'info');
  }

  async function startCollection(parsed) {
    abortAll();
    const seq = ++requestSeq;
    resetSingle();
    resetList();
    state.view = 'list';
    state.list.status = 'loading';
    state.list.type = parsed.kind;
    state.list.query = parsed.id || parsed.token || '';

    const controller = new AbortController();
    listController = controller;

    try {
      const data =
        parsed.kind === 'playlist'
          ? await api.fetchPlaylist(parsed.id, controller.signal)
          : await api.fetchAlbum(parsed.id, controller.signal);
      if (seq !== requestSeq) return { ok: false, aborted: true };
      if (listController === controller) listController = null;

      const tracks = data.tracks.map((track, index) => ({ ...track, key: `${index}-${track.id}` }));
      const tasks = {};
      for (const track of tracks) tasks[track.key] = { status: 'idle', error: '' };

      state.list.tracks = tracks;
      state.list.tasks = tasks;
      state.list.meta = {
        title: data.title,
        subtitle:
          parsed.kind === 'playlist' ? (data.creator ? `by ${data.creator}` : '') : data.creator || '',
        description: data.description || '',
        cover: data.cover || '',
        count: tracks.length,
      };
      state.list.status = 'ready';
      return { ok: true };
    } catch (error) {
      if (error?.name === 'AbortError' || seq !== requestSeq) return { ok: false, aborted: true };
      if (listController === controller) listController = null;
      state.list.status = 'error';
      state.list.error = formatError(error);
      return { ok: false };
    }
  }

  async function startSearch(parsed) {
    abortAll();
    const seq = ++requestSeq;
    resetSingle();
    resetList();
    state.view = 'list';
    state.list.status = 'loading';
    state.list.type = 'search';
    state.list.query = parsed.keyword;

    const controller = new AbortController();
    listController = controller;

    try {
      const items = await api.searchSongs(parsed.keyword, {
        limit: 30,
        signal: controller.signal,
      });
      if (seq !== requestSeq) return { ok: false, aborted: true };
      if (listController === controller) listController = null;

      const tracks = items.map((track, index) => ({ ...track, key: `${index}-${track.id}` }));
      const tasks = {};
      for (const track of tracks) tasks[track.key] = { status: 'idle', error: '' };

      state.list.tracks = tracks;
      state.list.tasks = tasks;
      state.list.meta = {
        title: parsed.keyword,
        subtitle: '',
        description: '',
        cover: '',
        count: tracks.length,
      };
      state.list.status = 'ready';
      return { ok: true };
    } catch (error) {
      if (error?.name === 'AbortError' || seq !== requestSeq) return { ok: false, aborted: true };
      if (listController === controller) listController = null;
      state.list.status = 'error';
      state.list.error = formatError(error);
      return { ok: false };
    }
  }

  function retryPanel() {
    if (state.view !== 'list' || state.list.status === 'loading') return;
    const { type, query } = state.list;
    if (type === 'playlist' || type === 'album') {
      startCollection({ kind: type, id: query, token: query });
    } else if (type === 'search') {
      startSearch({ keyword: query });
    }
  }

  async function downloadTrackByKey(key, { qualityOption, signal, silent = false } = {}) {
    const list = state.list;
    const track = list.tracks.find((item) => item.key === key);
    const task = list.tasks[key];
    if (!track || !task) return { ok: false };
    if (task.status === 'downloading' || task.status === 'done') {
      return { ok: task.status === 'done' };
    }
    if (signal?.aborted) return { ok: false, aborted: true };

    const q = qualityOption || quality.value;
    task.status = 'downloading';
    task.error = '';

    const controller = new AbortController();
    const forwardAbort = () => controller.abort();
    if (signal) signal.addEventListener('abort', forwardAbort, { once: true });
    taskControllers.set(key, controller);

    try {
      const { blob, filename, meta } = await api.downloadSong({
        id: track.id,
        quality: q.apiLevel,
        signal: controller.signal,
      });
      if (controller.signal.aborted) {
        task.status = 'idle';
        return { ok: false, aborted: true };
      }

      saveBlob(blob, filename);
      task.status = 'done';
      const actual = resolveActualQuality(q, meta);
      addHistory({
        name: track.name,
        artist: track.artists,
        album: track.album,
        cover: track.cover,
        qualityId: q.id,
        qualityLabel: actual.label,
        filename,
        at: Date.now(),
      });
      if (!silent) notify(`《${track.name}》压缩包下载完成`, 'success');
      return { ok: true };
    } catch (error) {
      if (controller.signal.aborted || error?.name === 'AbortError') {
        task.status = 'idle';
        task.error = '';
        return { ok: false, aborted: true };
      }
      task.status = 'error';
      task.error = formatError(error);
      if (!silent) notify(`《${track.name}》下载失败：${task.error}`, 'error');
      return { ok: false, error: task.error };
    } finally {
      if (signal) signal.removeEventListener('abort', forwardAbort);
      if (taskControllers.get(key) === controller) taskControllers.delete(key);
    }
  }

  function downloadTrack(key) {
    if (state.view !== 'list' || state.list.status !== 'ready' || state.list.batch.active) return;
    const task = state.list.tasks[key];
    if (!task || task.status === 'downloading' || task.status === 'done') return;
    downloadTrackByKey(key, { qualityOption: quality.value, silent: false });
  }

  async function downloadAll() {
    if (state.view !== 'list' || state.list.status !== 'ready' || state.list.batch.active) return;

    const seq = requestSeq;
    const list = state.list;
    const batch = list.batch;
    if (list.tracks.some((track) => list.tasks[track.key]?.status === 'downloading')) return;
    const pending = list.tracks.filter((track) => list.tasks[track.key]?.status !== 'done');
    if (!pending.length) {
      notify(list.tracks.length ? '列表中的歌曲已全部下载' : '列表中没有可下载的歌曲', 'info');
      return;
    }

    const q = quality.value;
    Object.assign(batch, {
      active: true,
      stopRequested: false,
      total: pending.length,
      finished: 0,
      failed: 0,
      currentKey: null,
      qualityId: q.id,
    });

    const controller = new AbortController();
    batchController = controller;

    let finished = 0;
    let failed = 0;
    let stopped = false;

    for (const track of pending) {
      if (batch.stopRequested || controller.signal.aborted) {
        stopped = true;
        break;
      }
      if (seq !== requestSeq || state.view !== 'list' || state.list.batch !== batch) return;

      batch.currentKey = track.key;
      const result = await downloadTrackByKey(track.key, {
        qualityOption: q,
        signal: controller.signal,
        silent: true,
      });

      if (seq !== requestSeq || state.view !== 'list' || state.list.batch !== batch) return;
      if (result.aborted) {
        stopped = true;
        break;
      }
      finished += 1;
      if (!result.ok) failed += 1;
      batch.finished = finished;
      batch.failed = failed;
    }

    if (seq !== requestSeq || state.view !== 'list' || state.list.batch !== batch) return;

    batch.active = false;
    batch.currentKey = null;
    batch.stopRequested = false;
    if (batchController === controller) batchController = null;

    if (stopped) notify(`已停止批量下载，本次完成 ${finished - failed} 首`, 'info');
    else if (failed === 0) notify(`全部下载完成，共 ${finished} 首`, 'success');
    else if (finished === failed) notify(`批量下载未完成：${failed} 首下载失败，可在列表中重试`, 'error');
    else notify(`批量下载完成：成功 ${finished - failed} 首，失败 ${failed} 首`, 'info');
  }

  function stopBatch() {
    const batch = state.list.batch;
    if (!batch.active) return;
    batch.stopRequested = true;
    batchController?.abort();
  }

  function closePanel() {
    if (state.view === 'idle') return;
    const wasBusy = isSubmitting.value || state.list.batch.active;
    requestSeq += 1;
    abortAll();
    resetSingle();
    resetList();
    state.view = 'idle';
    if (wasBusy) notify('已取消当前任务', 'info');
  }

  function resetAll() {
    closePanel();
    state.formError = '';
  }

  return {
    state,
    isSingleBusy,
    isListLoading,
    isSubmitting,
    busyLabel,
    hasPanel,
    submit,
    retrySingle,
    cancelSingle,
    retryPanel,
    downloadTrack,
    downloadAll,
    stopBatch,
    closePanel,
    resetAll,
    clearFormError,
  };
}
