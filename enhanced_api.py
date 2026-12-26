"""网易云音乐增强 API 客户端

文档: https://api-enhanced.867831.xyz/docs/#/
提供音频 URL 解析（/song/url/v1）、歌曲详情（/song/detail）与逐字歌词（/lyric/new）。

约定:
- 通过环境变量 ENHANCED_API_BASE 覆盖服务地址（默认 https://api-enhanced.867831.xyz）
- 自动携带 randomCNIP=true，缓解海外服务器获取音频链接时的地区限制
- 若 cookie.txt 可用，则以 cookie 参数透传给增强 API（支持会员音质）
"""

from __future__ import annotations

import logging
import os
import threading
import time
from typing import Any, Dict, Optional

import requests

from music_api import load_cookies

logger = logging.getLogger('music_api')

DEFAULT_BASE_URL = 'https://api-enhanced.867831.xyz'
DEFAULT_TIMEOUT = float(os.getenv('ENHANCED_API_TIMEOUT', '25'))
CACHE_TTL = float(os.getenv('ENHANCED_API_CACHE_TTL', '60'))
USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
)

LEVEL_DISPLAY_NAMES = {
    'standard': '标准音质',
    'higher': '较高音质',
    'exhigh': '极高音质',
    'lossless': '无损音质',
    'hires': 'Hi-Res音质',
    'jyeffect': '高清环绕声',
    'sky': '沉浸环绕声',
    'jymaster': '超清母带',
    'vivid': '臻音全景声',
    'dolby': '杜比全景声',
}

LEVEL_SHORT_TAGS = {
    'standard': 'MP3 128K',
    'higher': 'MP3 192K',
    'exhigh': 'MP3 320K',
    'lossless': 'FLAC',
    'hires': 'Hi-Res',
    'jyeffect': '高清臻音',
    'sky': '沉浸环绕声',
    'jymaster': '超清母带',
    'vivid': '臻音全景声',
    'dolby': '杜比全景声',
}

TRIAL_REASON = '该歌曲仅能获取试听片段，需要有效的黑胶会员 Cookie 才能下载完整歌曲'
UNAVAILABLE_REASON = '当前音质暂不可用，可能是版权限制或音质不支持，请切换其他音质后重试'


class EnhancedAPIError(Exception):
    """增强 API 请求或解析失败"""


_url_cache: Dict[tuple, tuple] = {}
_cache_lock = threading.Lock()


def clear_cache() -> None:
    """清除音频 URL 缓存（扫码登录 / 退出登录后调用，避免沿用旧账号权益）"""
    with _cache_lock:
        _url_cache.clear()


def get_base_url() -> str:
    return (os.getenv('ENHANCED_API_BASE') or DEFAULT_BASE_URL).rstrip('/')


def describe_level(level: str) -> str:
    return LEVEL_DISPLAY_NAMES.get((level or '').lower(), f'未知音质({level})' if level else '未知音质')


def quality_tag(level: str, file_type: str = '', bitrate: int = 0) -> str:
    """生成用于压缩包文件名的简短音质标识"""
    lvl = (level or '').lower()
    ftype = (file_type or '').lower()
    if lvl == 'standard' and ftype in ('m4a', 'mp4', 'aac'):
        return 'M4A 128K'
    if lvl in LEVEL_SHORT_TAGS:
        return LEVEL_SHORT_TAGS[lvl]
    if ftype:
        br = f' {round(bitrate / 1000)}K' if bitrate else ''
        return f'{ftype.upper()}{br}'
    return 'AUDIO'


def unavailable_reason(info: Optional[Dict[str, Any]]) -> str:
    if info and info.get('free_trial'):
        return TRIAL_REASON
    return UNAVAILABLE_REASON


def _cookie_header() -> str:
    try:
        cookies = load_cookies()
    except Exception:
        cookies = {}
    parts = []
    has_os = False
    for key, value in (cookies or {}).items():
        if not key or value is None:
            continue
        if str(key).lower() == 'os':
            has_os = True
        parts.append(f'{key}={value}')
    if not has_os:
        parts.append('os=pc')
    return '; '.join(parts)


def _get(
    path: str,
    params: Optional[Dict[str, Any]] = None,
    *,
    with_cookie: bool = False,
    timeout: Optional[float] = None,
    use_random_ip: bool = True,
) -> Dict[str, Any]:
    query: Dict[str, Any] = {
        k: v for k, v in (params or {}).items() if v is not None and v != ''
    }
    if use_random_ip:
        query['randomCNIP'] = 'true'
    # 附加时间戳绕过增强 API 的 2 分钟 URL 缓存，确保每次都拿到最新的音频链接
    query['timestamp'] = str(int(time.time() * 1000))
    if with_cookie:
        cookie = _cookie_header()
        if cookie:
            query['cookie'] = cookie

    url = f'{get_base_url()}{path}'
    try:
        response = requests.get(
            url,
            params=query,
            timeout=timeout or DEFAULT_TIMEOUT,
            headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'},
        )
    except requests.RequestException as exc:
        # 不要记录原始异常文本：其中可能包含带 cookie 参数的完整 URL
        logger.error(f'增强 API 请求失败: {path} ({type(exc).__name__})')
        raise EnhancedAPIError('音乐接口请求失败，请检查网络后重试') from None

    if response.status_code != 200:
        logger.error(f'增强 API 返回异常状态: {path} HTTP {response.status_code}')
        raise EnhancedAPIError(f'音乐接口返回异常（HTTP {response.status_code}）')

    try:
        data = response.json()
    except ValueError:
        logger.error(f'增强 API 返回非 JSON 数据: {path}')
        raise EnhancedAPIError('音乐接口返回了无法解析的数据') from None

    if not isinstance(data, dict):
        raise EnhancedAPIError('音乐接口返回了无法识别的数据')

    upstream_code = data.get('code')
    if upstream_code not in (None, 200, '200'):
        message = data.get('msg') or data.get('message') or f'错误码 {upstream_code}'
        logger.error(f'增强 API 上游错误: {path} -> {upstream_code}')
        raise EnhancedAPIError(f'音乐接口返回错误：{message}')

    return data


def resolve_song_url(music_id: str, level: str) -> Dict[str, Any]:
    """解析歌曲在指定音质下的真实音频信息（短时缓存，供元数据与下载共用）"""
    key = (str(music_id), str(level))
    now = time.time()
    with _cache_lock:
        cached = _url_cache.get(key)
        if cached and now - cached[0] < CACHE_TTL:
            return dict(cached[1])

    data = _get('/song/url/v1', {'id': str(music_id), 'level': str(level)}, with_cookie=True)
    items = data.get('data')
    if not isinstance(items, list) or not items:
        raise EnhancedAPIError('音乐接口未返回音频信息')

    item = items[0] if isinstance(items[0], dict) else {}
    trial = item.get('freeTrialInfo')
    url = item.get('url') if isinstance(item.get('url'), str) else ''
    result = {
        'id': str(item.get('id') or music_id),
        'url': url,
        'level': str(item.get('level') or '').lower(),
        'type': str(item.get('type') or '').lower(),
        'br': int(item.get('br') or 0),
        'size': int(item.get('size') or 0),
        'code': item.get('code'),
        'free_trial': bool(trial),
        'trial_end': trial.get('end') if isinstance(trial, dict) else None,
    }

    with _cache_lock:
        _url_cache[key] = (now, result)
        if len(_url_cache) > 256:
            expired = [k for k, v in _url_cache.items() if now - v[0] >= CACHE_TTL]
            for k in expired:
                _url_cache.pop(k, None)

    return dict(result)


def get_song_detail(music_id: str) -> Dict[str, Any]:
    """获取歌曲基础信息（标题、歌手、专辑、封面、时长）"""
    data = _get('/song/detail', {'ids': str(music_id)})
    songs = data.get('songs')
    if not isinstance(songs, list) or not songs:
        raise EnhancedAPIError('未找到歌曲信息')
    song = songs[0] or {}
    album = song.get('al') or {}
    artists = [str(a.get('name')) for a in (song.get('ar') or []) if a.get('name')]
    return {
        'id': str(song.get('id') or music_id),
        'name': str(song.get('name') or '未知歌曲'),
        'artists': artists,
        'album': str(album.get('name') or ''),
        'cover_url': str(album.get('picUrl') or ''),
        'duration': int(song.get('dt') or 0),
        'fee': song.get('fee'),
    }


def get_lyrics(music_id: str) -> Dict[str, str]:
    """获取逐字歌词（yrc），没有时回退到标准 LRC 歌词"""
    try:
        data = _get('/lyric/new', {'id': str(music_id)})
    except EnhancedAPIError as exc:
        logger.warning(f'获取歌词失败，压缩包将不包含歌词: {exc}')
        return {'format': 'none', 'content': '', 'translation': ''}

    yrc = str(((data.get('yrc') or {}).get('lyric')) or '').strip()
    lrc = str(((data.get('lrc') or {}).get('lyric')) or '').strip()
    tlyric = str(((data.get('tlyric') or {}).get('lyric')) or '').strip()

    if yrc:
        return {'format': 'yrc', 'content': yrc + '\n', 'translation': tlyric}
    if lrc:
        return {'format': 'lrc', 'content': lrc + '\n', 'translation': tlyric}
    return {'format': 'none', 'content': '', 'translation': ''}
