"""扫码登录服务

- create_qr_login(): 调用网易云音乐 eapi 生成二维码 unikey，并输出 SVG 二维码
- check_qr_login(key): 轮询扫码状态；803 成功时将 Cookie 写入 cookie.txt
- get_login_status(): 读取 cookie.txt 并通过网易云账号接口校验登录状态、获取昵称与 VIP 信息
- logout(): 清空 cookie.txt（原地清空，兼容 Docker 单文件挂载）

Cookie 凭据只保存在服务端 cookie.txt，不会返回给浏览器。
"""

from __future__ import annotations

import base64
import io
import json
import logging
import os
from pathlib import Path
from random import randrange
from typing import Any, Dict, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import qrcode
import qrcode.image.svg

import enhanced_api
from music_api import (
    APIConstants,
    APIException,
    CryptoUtils,
    HTTPClient,
    QRLoginManager,
    load_cookies,
)

logger = logging.getLogger('music_api')

QR_LOGIN_URL = 'https://music.163.com/login?codekey={key}'
ACCOUNT_API = 'https://music.163.com/eapi/w/nuser/account/get'
QR_EXPIRES_IN = 180


class AuthError(Exception):
    """扫码登录 / 账号信息相关错误"""


def cookie_file_path() -> Path:
    return Path(os.getenv('COOKIE_FILE') or 'cookie.txt')


def _normalize_avatar(url: Optional[str]) -> str:
    if not url or not isinstance(url, str):
        return ''
    value = url.strip()
    if not value:
        return ''
    if value.startswith('//'):
        value = f'https:{value}'
    elif value.startswith('http://'):
        value = 'https://' + value[len('http://'):]
    try:
        parsed = urlparse(value)
        query = dict(parse_qsl(parsed.query, keep_blank_values=True))
        if 'param' not in query:
            query['param'] = '160y160'
        return urlunparse(parsed._replace(query=urlencode(query)))
    except ValueError:
        return value


def vip_label(vip_type: int) -> str:
    if vip_type <= 0:
        return '普通用户'
    if vip_type == 11:
        return '黑胶 VIP'
    if vip_type == 12:
        return '黑胶 SVIP'
    return 'VIP 会员'


def _ordered_cookie_items(cookies: Dict[str, str]) -> list:
    priority = ['MUSIC_U', '__csrf', 'NMTID', 'MUSIC_A', 'os', 'appver']
    ordered = []
    seen = set()
    for key in priority:
        value = cookies.get(key)
        if value:
            ordered.append((key, value))
            seen.add(key)
    for key, value in cookies.items():
        if key and value is not None and key not in seen:
            ordered.append((key, value))
            seen.add(key)
    if 'os' not in seen:
        ordered.append(('os', 'pc'))
    if 'appver' not in seen:
        ordered.append(('appver', '8.9.70'))
    return ordered


def build_cookie_string(cookies: Dict[str, str]) -> str:
    return '; '.join(f'{key}={value}' for key, value in _ordered_cookie_items(cookies)) + ';'


def save_login_cookies(cookies: Dict[str, str]) -> None:
    """把登录返回的 Cookie 原地写入 cookie.txt（不替换文件，兼容 Docker 挂载）"""
    if not cookies or not cookies.get('MUSIC_U'):
        raise AuthError('登录成功但未获取到登录凭据，请重试')

    path = cookie_file_path()
    if path.exists() and path.is_dir():
        logger.error('保存登录 Cookie 失败: Cookie 路径是一个目录')
        raise AuthError('Cookie 路径异常（被创建成了目录），请检查 cookie.txt 挂载方式')
    content = build_cookie_string(cookies) + '\n'
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(content)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    except OSError as exc:
        logger.error(f'保存登录 Cookie 失败: {type(exc).__name__}')
        raise AuthError('保存登录凭据失败，请检查 cookie.txt 写入权限') from None
    logger.info('扫码登录成功，登录凭据已写入 cookie.txt')


def clear_login_cookies() -> None:
    """清空 cookie.txt（原地截断，兼容只读/单文件挂载场景下的注销）"""
    path = cookie_file_path()
    if path.exists() and path.is_dir():
        logger.error('清除登录 Cookie 失败: Cookie 路径是一个目录')
        raise AuthError('Cookie 路径异常（被创建成了目录），请检查 cookie.txt 挂载方式')
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('')
    except OSError as exc:
        logger.error(f'清除登录 Cookie 失败: {type(exc).__name__}')
        raise AuthError('退出登录失败，请检查 cookie.txt 写入权限') from None


def fetch_account(cookies: Dict[str, str]) -> Optional[Dict[str, Any]]:
    """通过网易云账号接口校验 Cookie 并返回账号信息；未登录/已失效返回 None"""
    if not cookies or not cookies.get('MUSIC_U'):
        return None

    config = APIConstants.DEFAULT_CONFIG.copy()
    config['requestId'] = str(randrange(20000000, 30000000))
    payload = {'header': json.dumps(config)}

    try:
        params = CryptoUtils.encrypt_params(ACCOUNT_API, payload)
        response_text = HTTPClient.post_request(ACCOUNT_API, params, cookies)
        data = json.loads(response_text)
    except APIException as exc:
        logger.error(f'获取账号信息请求失败: {type(exc).__name__}')
        raise AuthError('账号服务暂时不可用，请稍后重试') from None
    except (ValueError, KeyError, TypeError):
        logger.error('解析账号信息响应失败')
        raise AuthError('账号服务返回了无法解析的数据') from None

    if not isinstance(data, dict):
        raise AuthError('账号服务返回了无法识别的数据')
    if data.get('code') != 200:
        raise AuthError(str(data.get('message') or '获取账号信息失败'))

    account = data.get('account') or {}
    profile = data.get('profile') or {}
    if not profile or account.get('anonymousUser'):
        return None

    vip_type = 0
    for raw in (profile.get('vipType'), account.get('vipType')):
        try:
            vip_type = max(vip_type, int(raw or 0))
        except (TypeError, ValueError):
            continue

    vip_rights = profile.get('vipRights') or {}
    red_vip_level = 0
    if isinstance(vip_rights, dict):
        try:
            red_vip_level = int(vip_rights.get('redVipLevel') or 0)
        except (TypeError, ValueError):
            red_vip_level = 0

    label = vip_label(vip_type)
    if vip_type > 0 and red_vip_level >= 10 and vip_type not in (11, 12):
        label = '黑胶 VIP'

    return {
        'userId': str(profile.get('userId') or account.get('id') or ''),
        'nickname': str(profile.get('nickname') or account.get('userName') or '网易云用户'),
        'avatarUrl': _normalize_avatar(profile.get('avatarUrl')),
        'vipType': vip_type,
        'vipLabel': label,
        'isVip': vip_type > 0,
    }


def get_login_status() -> Dict[str, Any]:
    """返回当前登录状态（不会返回 Cookie 内容）"""
    path = cookie_file_path()
    cookies = load_cookies(str(path))

    if not cookies:
        return {
            'logged_in': False,
            'has_cookie': False,
            'status': 'none',
            'account': None,
            'message': '尚未登录',
        }
    if not cookies.get('MUSIC_U'):
        return {
            'logged_in': False,
            'has_cookie': True,
            'status': 'expired',
            'account': None,
            'message': '登录凭据不完整，请重新扫码登录',
        }

    account = fetch_account(cookies)
    if not account:
        return {
            'logged_in': False,
            'has_cookie': True,
            'status': 'expired',
            'account': None,
            'message': '登录已失效，请重新扫码登录',
        }

    return {
        'logged_in': True,
        'has_cookie': True,
        'status': 'logged_in',
        'account': account,
        'message': '已登录',
    }


def _make_qr_svg(content: str) -> str:
    qr = qrcode.make(
        content,
        image_factory=qrcode.image.svg.SvgPathImage,
        box_size=10,
        border=2,
    )
    buffer = io.BytesIO()
    qr.save(buffer)
    return buffer.getvalue().decode('utf-8')


def create_qr_login() -> Dict[str, Any]:
    """生成扫码登录二维码"""
    manager = QRLoginManager()
    try:
        key = manager.generate_qr_key()
    except APIException as exc:
        logger.error(f'生成二维码 key 失败: {type(exc).__name__}')
        raise AuthError('生成登录二维码失败，请稍后重试') from None
    except Exception as exc:
        logger.error(f'生成二维码 key 异常: {type(exc).__name__}')
        raise AuthError('生成登录二维码失败，请稍后重试') from None

    if not key:
        raise AuthError('生成登录二维码失败，请稍后重试')

    login_url = QR_LOGIN_URL.format(key=key)
    try:
        svg = _make_qr_svg(login_url)
    except Exception as exc:
        logger.error(f'生成二维码图片失败: {type(exc).__name__}')
        raise AuthError('生成二维码图片失败，请稍后重试') from None

    image = 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode('utf-8')).decode('ascii')
    return {
        'key': key,
        'qr_url': login_url,
        'image': image,
        'expires_in': QR_EXPIRES_IN,
    }


def check_qr_login(key: str) -> Dict[str, Any]:
    """轮询二维码扫码状态；登录成功后写入 cookie.txt"""
    key = (key or '').strip()
    if not key or len(key) > 128:
        raise AuthError('二维码参数无效，请刷新二维码')

    manager = QRLoginManager()
    try:
        code, cookies = manager.check_qr_login(key)
    except APIException as exc:
        logger.error(f'查询扫码状态失败: {type(exc).__name__}')
        raise AuthError('查询扫码状态失败，请稍后重试') from None
    except Exception as exc:
        logger.error(f'查询扫码状态异常: {type(exc).__name__}')
        raise AuthError('查询扫码状态失败，请稍后重试') from None

    if code == 801:
        return {'status': 'waiting', 'code': code, 'message': '等待扫码'}
    if code == 802:
        return {'status': 'scanned', 'code': code, 'message': '已扫码，请在手机上确认登录'}
    if code == 800:
        return {'status': 'expired', 'code': code, 'message': '二维码已过期，请刷新后重新扫码'}

    if code == 803:
        try:
            save_login_cookies(cookies)
        except AuthError as exc:
            return {'status': 'error', 'code': code, 'message': str(exc)}

        enhanced_api.clear_cache()
        account = None
        account_error = ''
        try:
            account = fetch_account(load_cookies(str(cookie_file_path())))
        except AuthError as exc:
            account_error = str(exc)
        return {
            'status': 'confirmed',
            'code': code,
            'message': '登录成功',
            'account': account,
            'account_error': account_error,
        }

    return {'status': 'error', 'code': code, 'message': f'登录失败（状态码 {code}）'}


def logout() -> Dict[str, Any]:
    """退出登录：清空本地 Cookie 并刷新音频地址缓存"""
    clear_login_cookies()
    enhanced_api.clear_cache()
    logger.info('已退出登录，cookie.txt 已清空')
    return get_login_status()
