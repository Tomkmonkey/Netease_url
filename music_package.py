"""单曲压缩包打包模块

每个压缩包内包含：
- 音乐文件（按实际返回音质命名扩展名，如 .mp3 / .flac）
- 封面图片（cover.jpg / cover.png / ...；获取失败时使用生成的 SVG 占位封面）
- 逐字歌词（.yrc；歌曲没有逐字歌词时回退为标准 .lrc）

音频与封面数据来自网易云音乐增强 API（见 enhanced_api.py）。
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
import time
import zipfile
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from xml.sax.saxutils import escape as xml_escape

import requests

import enhanced_api
from enhanced_api import EnhancedAPIError

logger = logging.getLogger('music_api')

MAX_AUDIO_BYTES = int(float(os.getenv('MAX_PACKAGE_AUDIO_MB', '512')) * 1024 * 1024)
MEDIA_TIMEOUT = (10, 120)
COVER_TIMEOUT = (8, 25)
MEDIA_HEADERS = {
    'User-Agent': enhanced_api.USER_AGENT,
    'Referer': 'https://music.163.com/',
}

INVALID_FS_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')
WINDOWS_RESERVED_NAMES = {
    'CON',
    'PRN',
    'AUX',
    'NUL',
    *(f'COM{i}' for i in range(1, 10)),
    *(f'LPT{i}' for i in range(1, 10)),
}


class PackageError(Exception):
    """压缩包构建失败（携带建议返回给客户端的 HTTP 状态码与错误码）"""

    def __init__(self, message: str, status_code: int = 502, error_code: str = 'PACKAGE_FAILED'):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


def _sanitize_part(text: str, fallback: str, max_chars: int = 24) -> str:
    """清理文件名片段：去除非法字符、首尾点号与空白，并限制长度（保证 UTF-8 字节数安全）"""
    value = INVALID_FS_CHARS.sub('_', str(text or ''))
    value = re.sub(r'\s+', ' ', value).strip().strip('.')
    if len(value) > max_chars:
        value = value[:max_chars].rstrip(' .')
    if not value:
        value = fallback
    if value.upper() in WINDOWS_RESERVED_NAMES:
        value = f'_{value}'
    return value


def _zip_info(arcname: str, compress_type: int) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(arcname, date_time=time.localtime()[:6])
    info.compress_type = compress_type
    info.external_attr = 0o600 << 16
    return info


def _cover_request_url(url: str) -> str:
    """请求 1000×1000 的高清封面；已经带 param 参数时保持原样"""
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        return ''
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if 'param' not in query:
        query['param'] = '1000y1000'
    return urlunparse(parsed._replace(query=urlencode(query)))


def _detect_cover_ext(content_type: str, data: bytes) -> str:
    ctype = (content_type or '').lower()
    if data.startswith(b'\x89PNG') or 'png' in ctype:
        return '.png'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return '.webp'
    if 'webp' in ctype:
        return '.webp'
    if data[:4] == b'GIF8' or 'gif' in ctype:
        return '.gif'
    if data.startswith(b'\xff\xd8\xff') or 'jpeg' in ctype or 'jpg' in ctype:
        return '.jpg'
    return ''


def _detect_audio_ext(file_type: str, url: str, content_type: str) -> str:
    ftype = (file_type or '').lower()
    if ftype in ('mp3', 'flac', 'm4a', 'ogg', 'opus', 'wav', 'aac'):
        return f'.{ftype}'
    if ftype == 'mp4':
        return '.m4a'
    path = urlparse(url or '').path.lower()
    for ext in ('.flac', '.mp3', '.m4a', '.mp4', '.ogg', '.opus', '.wav', '.aac'):
        if path.endswith(ext):
            return '.m4a' if ext == '.mp4' else ext
    ctype = (content_type or '').lower()
    if 'flac' in ctype:
        return '.flac'
    if 'mpeg' in ctype or 'mp3' in ctype:
        return '.mp3'
    if 'mp4' in ctype or 'm4a' in ctype or 'aac' in ctype:
        return '.m4a'
    return '.mp3'


def _fallback_cover_svg(title: str, artist: str) -> str:
    safe_title = xml_escape((title or '未知歌曲')[:16])
    safe_artist = xml_escape((artist or '未知歌手')[:24])
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800">'
        '<rect width="800" height="800" fill="#FBF8F2"/>'
        '<rect x="40" y="40" width="720" height="720" rx="72" fill="#17130E"/>'
        '<circle cx="400" cy="400" r="150" fill="none" stroke="#3A3228" stroke-width="14"/>'
        '<circle cx="400" cy="400" r="38" fill="#FBF8F2"/>'
        '<text x="400" y="640" text-anchor="middle" font-family="Noto Sans SC, PingFang SC, Microsoft YaHei, sans-serif" '
        f'font-size="44" font-weight="600" fill="#FBF8F2">{safe_title}</text>'
        '<text x="400" y="700" text-anchor="middle" font-family="Noto Sans SC, PingFang SC, Microsoft YaHei, sans-serif" '
        f'font-size="26" fill="#B9B0A0">{safe_artist}</text>'
        '</svg>'
    )


def _fetch_cover(url: str) -> Tuple[bytes, str]:
    request_url = _cover_request_url(url or '')
    if not request_url:
        return b'', ''
    try:
        response = requests.get(request_url, headers=MEDIA_HEADERS, timeout=COVER_TIMEOUT)
    except requests.RequestException as exc:
        logger.warning(f'封面下载失败: {type(exc).__name__}')
        return b'', ''
    if response.status_code != 200 or not response.content:
        logger.warning(f'封面下载失败: HTTP {response.status_code}')
        return b'', ''
    ctype = (response.headers.get('Content-Type') or '').split(';')[0].strip().lower()
    ext = _detect_cover_ext(ctype, response.content)
    if not ext:
        logger.warning(f'封面内容无法识别: {ctype or "unknown"}')
        return b'', ''
    return response.content, ext


def _cleanup_file(path: str) -> None:
    try:
        os.unlink(path)
    except OSError:
        pass


def cleanup_package(path: str) -> None:
    """删除已发送完毕的临时压缩包"""
    _cleanup_file(path)


def build_song_package(music_id: str, level: str) -> Dict[str, Any]:
    """构建单曲压缩包，返回临时文件路径与元数据。

    调用方负责在响应结束后删除返回的 path。
    """
    detail = enhanced_api.get_song_detail(music_id)
    info = enhanced_api.resolve_song_url(music_id, level)

    if not info.get('url'):
        raise PackageError(enhanced_api.unavailable_reason(info), 404, 'AUDIO_UNAVAILABLE')
    if info.get('free_trial'):
        raise PackageError(enhanced_api.unavailable_reason(info), 404, 'TRIAL_ONLY')

    artists = detail.get('artists') or []
    artist_text = ' / '.join(artists) if artists else '未知歌手'
    title_part = _sanitize_part(detail.get('name'), '未知歌曲')
    artist_part = _sanitize_part('、'.join(artists) if artists else '未知歌手', '未知歌手')
    base_name = f'{title_part} - {artist_part}'
    folder = base_name

    actual_level = info.get('level') or level
    audio_type = info.get('type') or ''
    tag = enhanced_api.quality_tag(actual_level, audio_type, info.get('br') or 0)
    zip_filename = f'{base_name} [{tag}].zip'

    fd, zip_path = tempfile.mkstemp(prefix='music_package_', suffix='.zip')
    os.close(fd)

    try:
        lyrics = enhanced_api.get_lyrics(music_id)

        with zipfile.ZipFile(zip_path, 'w', allowZip64=True) as zf:
            # 1) 先获取音频（打开响应后根据 Content-Type 决定扩展名）
            audio_ext = _detect_audio_ext(audio_type, info['url'], '')

            try:
                with requests.get(info['url'], headers=MEDIA_HEADERS, stream=True, timeout=MEDIA_TIMEOUT) as response:
                    if response.status_code != 200:
                        logger.error(f'音频下载失败: HTTP {response.status_code}')
                        raise PackageError('音频文件下载失败，请稍后重试', 502, 'AUDIO_FETCH_FAILED')
                    audio_ext = _detect_audio_ext(
                        audio_type, info['url'], response.headers.get('Content-Type', '')
                    )
                    audio_arcname = f'{folder}/{base_name}{audio_ext}'
                    total = 0
                    with zf.open(_zip_info(audio_arcname, zipfile.ZIP_STORED), 'w', force_zip64=True) as dest:
                        for chunk in response.iter_content(64 * 1024):
                            if not chunk:
                                continue
                            total += len(chunk)
                            if MAX_AUDIO_BYTES and total > MAX_AUDIO_BYTES:
                                raise PackageError('音频文件过大，无法打包下载', 413, 'AUDIO_TOO_LARGE')
                            dest.write(chunk)
            except requests.RequestException as exc:
                logger.error(f'音频下载失败: {type(exc).__name__}')
                raise PackageError('音频文件下载失败，请检查网络后重试', 502, 'AUDIO_FETCH_FAILED') from None

            if total <= 0:
                raise PackageError('音频文件为空，请稍后重试', 502, 'AUDIO_EMPTY')

            # 2) 封面
            cover_bytes, cover_ext = _fetch_cover(detail.get('cover_url') or '')
            cover_included = bool(cover_bytes)
            if cover_included:
                zf.writestr(_zip_info(f'{folder}/cover{cover_ext}', zipfile.ZIP_STORED), cover_bytes)
            else:
                svg = _fallback_cover_svg(detail.get('name') or '', artist_text)
                zf.writestr(
                    _zip_info(f'{folder}/cover.svg', zipfile.ZIP_DEFLATED),
                    svg.encode('utf-8'),
                )

            # 3) 逐字歌词（或 LRC 回退）
            lyric_format = lyrics.get('format') or 'none'
            lyric_content = (lyrics.get('content') or '').strip()
            if lyric_format in ('yrc', 'lrc') and lyric_content:
                zf.writestr(
                    _zip_info(f'{folder}/{base_name}.{lyric_format}', zipfile.ZIP_DEFLATED),
                    (lyric_content + '\n').encode('utf-8'),
                )
            else:
                lyric_format = 'none'

        return {
            'path': zip_path,
            'filename': zip_filename,
            'title': detail.get('name') or '未知歌曲',
            'artist': artist_text,
            'album': detail.get('album') or '',
            'level': actual_level,
            'type': audio_type or audio_ext.lstrip('.'),
            'audio_size': info.get('size') or total,
            'lyric_format': lyric_format,
            'cover_included': cover_included,
            'quality_tag': tag,
        }
    except Exception:
        _cleanup_file(zip_path)
        raise
