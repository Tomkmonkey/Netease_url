"""网易云音乐API服务主程序

提供网易云音乐相关API服务，包括：
- 歌曲信息获取
- 音乐搜索
- 歌单和专辑详情
- 音乐下载
- 健康检查
"""

import logging
import re
import sys
import time
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from urllib.parse import parse_qs, quote, urljoin, urlparse

import requests
from flask import Flask, abort, after_this_request, request, send_file, send_from_directory, Response

try:
    from music_api import (
        NeteaseAPI, APIException, QualityLevel,
        url_v1, name_v1, lyric_v1, search_music,
        playlist_detail, album_detail,
        load_cookies,
    )
    from music_downloader import MusicDownloader, DownloadException, AudioFormat
    import enhanced_api
    import music_package
    import qr_auth
except ImportError as e:
    print(f"导入模块失败: {e}")
    print("请确保所有依赖模块存在且可用")
    sys.exit(1)


@dataclass
class APIConfig:
    """API配置类"""
    host: str = '0.0.0.0'
    port: int = 5000
    debug: bool = False
    downloads_dir: str = 'downloads'
    max_file_size: int = 500 * 1024 * 1024  # 500MB
    request_timeout: int = 30
    log_level: str = 'INFO'
    cors_origins: str = '*'


class APIResponse:
    """API响应工具类"""
    
    @staticmethod
    def success(data: Any = None, message: str = 'success', status_code: int = 200) -> Tuple[Dict[str, Any], int]:
        """成功响应"""
        response = {
            'status': status_code,
            'success': True,
            'message': message
        }
        if data is not None:
            response['data'] = data
        return response, status_code
    
    @staticmethod
    def error(message: str, status_code: int = 400, error_code: str = None) -> Tuple[Dict[str, Any], int]:
        """错误响应"""
        response = {
            'status': status_code,
            'success': False,
            'message': message
        }
        if error_code:
            response['error_code'] = error_code
        return response, status_code


class MusicAPIService:
    """音乐API服务类"""
    
    def __init__(self, config: APIConfig):
        self.config = config
        self.logger = self._setup_logger()
        self.netease_api = NeteaseAPI()
        self.downloader = MusicDownloader()

        # 创建下载目录
        self.downloads_path = Path(config.downloads_dir)
        self.downloads_path.mkdir(exist_ok=True)

        self.logger.info(f"音乐API服务初始化完成，下载目录: {self.downloads_path.absolute()}")
    
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger('music_api')
        logger.setLevel(getattr(logging, self.config.log_level.upper()))
        
        if not logger.handlers:
            # 控制台处理器
            console_handler = logging.StreamHandler()
            console_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            console_handler.setFormatter(console_formatter)
            logger.addHandler(console_handler)
            
            # 文件处理器
            try:
                file_handler = logging.FileHandler('music_api.log', encoding='utf-8')
                file_formatter = logging.Formatter(
                    '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
                )
                file_handler.setFormatter(file_formatter)
                logger.addHandler(file_handler)
            except Exception as e:
                logger.warning(f"无法创建日志文件: {e}")
        
        return logger
    
    def _get_cookies(self) -> Dict[str, str]:
        """直接从 cookie.txt 读取并解析为 dict"""
        try:
            cookies = load_cookies()
            if not cookies:
                self.logger.warning("cookie.txt 为空或不存在，部分接口（VIP 音质）将不可用")
            return cookies
        except Exception as e:
            self.logger.error(f"读取 cookie.txt 异常: {e}")
            return {}
    
    def _extract_music_id(self, id_or_url: str) -> str:
        """提取音乐ID"""
        try:
            # 处理短链接
            if '163cn.tv' in id_or_url:
                import requests
                response = requests.get(id_or_url, allow_redirects=False, timeout=10)
                id_or_url = response.headers.get('Location', id_or_url)
            
            # 处理网易云链接
            if 'music.163.com' in id_or_url:
                index = id_or_url.find('id=') + 3
                if index > 2:
                    return id_or_url[index:].split('&')[0]
            
            # 直接返回ID
            return str(id_or_url).strip()
            
        except Exception as e:
            self.logger.error(f"提取音乐ID失败: {e}")
            return str(id_or_url).strip()
    
    def _format_file_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes == 0:
            return "0B"
        
        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(size_bytes)
        unit_index = 0
        
        while size >= 1024.0 and unit_index < len(units) - 1:
            size /= 1024.0
            unit_index += 1
        
        return f"{size:.2f}{units[unit_index]}"
    
    def _get_quality_display_name(self, quality: str) -> str:
        """获取音质显示名称"""
        quality_names = {
            'standard': "标准音质",
            'higher': "较高音质",
            'exhigh': "极高音质",
            'lossless': "无损音质",
            'hires': "Hi-Res音质",
            'sky': "沉浸环绕声",
            'jyeffect': "高清环绕声",
            'jymaster': "超清母带",
            'vivid': "臻音全景声",
            'dolby': "杜比全景声"
        }
        return quality_names.get(quality, f"未知音质({quality})")
    
    def _validate_request_params(self, required_params: Dict[str, Any]) -> Optional[Tuple[Dict[str, Any], int]]:
        """验证请求参数"""
        for param_name, param_value in required_params.items():
            if not param_value:
                return APIResponse.error(f"参数 '{param_name}' 不能为空", 400)
        return None
    
    def _safe_get_request_data(self) -> Dict[str, Any]:
        """安全获取请求数据"""
        try:
            if request.method == 'GET':
                return dict(request.args)
            else:
                # 优先使用JSON数据，然后是表单数据
                json_data = request.get_json(silent=True) or {}
                form_data = dict(request.form)
                # 合并数据，JSON优先
                return {**form_data, **json_data}
        except Exception as e:
            self.logger.error(f"获取请求数据失败: {e}")
            return {}


# 前端构建产物目录（frontend/dist，由 Vite 生成）
BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIST = BASE_DIR / 'frontend' / 'dist'
FRONTEND_INDEX = FRONTEND_DIST / 'index.html'
SHORT_LINK_HOSTS = {'163cn.tv', 'www.163cn.tv'}
LINK_RESOLVE_USER_AGENT = (
    'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'
)
FRONTEND_MISSING_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>音乐下载</title>
<style>
  body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #fbf8f2; color: #17130e;
         font-family: "Noto Sans SC", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif; }
  main { max-width: 520px; padding: 32px; text-align: center; }
  h1 { margin: 0 0 12px; font-size: 22px; }
  p { margin: 8px 0; color: #6f6759; line-height: 1.7; }
  code { padding: 2px 6px; border-radius: 6px; background: #f1eadf; color: #4f473b; }
</style>
</head>
<body>
<main>
  <h1>前端尚未构建</h1>
  <p>请在 <code>frontend</code> 目录执行 <code>npm install &amp;&amp; npm run build</code>，然后刷新页面。</p>
  <p>也可以直接使用 Docker 构建，镜像会自动完成前端构建。</p>
</main>
</body>
</html>
"""


def _is_netease_host(host: str) -> bool:
    return host == 'music.163.com' or host.endswith('.music.163.com')


def _resolve_music_link(url: str) -> Dict[str, str]:
    """解析网易云音乐分享链接（包括 163cn.tv 短链），返回类型与 ID"""
    current = (url or '').strip()
    if not current:
        raise ValueError('缺少链接参数')

    parsed = urlparse(current)
    host = (parsed.hostname or '').lower()

    if host in SHORT_LINK_HOSTS:
        for _ in range(5):
            response = requests.get(
                current,
                headers={'User-Agent': LINK_RESOLVE_USER_AGENT},
                allow_redirects=False,
                timeout=10,
            )
            location = response.headers.get('Location')
            if response.status_code not in (301, 302, 303, 307, 308) or not location:
                break
            current = urljoin(current, location)
            parsed = urlparse(current)
            host = (parsed.hostname or '').lower()
            if host not in SHORT_LINK_HOSTS:
                break

    parsed = urlparse(current)
    host = (parsed.hostname or '').lower()
    if not _is_netease_host(host):
        raise ValueError('仅支持网易云音乐链接（music.163.com / 163cn.tv）')

    route = f"{parsed.path}/{parsed.fragment.split('?', 1)[0]}".lower()
    query_params = parse_qs(parsed.query)
    fragment_query = parsed.fragment.split('?', 1)[1] if '?' in parsed.fragment else ''
    fragment_params = parse_qs(fragment_query)

    candidates = query_params.get('id', []) + fragment_params.get('id', [])
    music_id = next((value for value in candidates if value.isdigit()), '')
    if not music_id:
        match = re.search(r'/(?:song|playlist|album)/(\d+)', route)
        if match:
            music_id = match.group(1)

    if re.search(r'/album(?:/|$)', route):
        content_type = 'album'
    elif re.search(r'/playlist(?:/|$)', route) or 'discover/toplist' in route:
        content_type = 'playlist'
    elif re.search(r'/song(?:/|$)', route):
        content_type = 'song'
    else:
        raise ValueError('无法识别链接类型，请粘贴歌曲、歌单或专辑链接')

    if not music_id:
        raise ValueError('无法从链接中识别内容 ID，请复制完整链接重试')

    return {'type': content_type, 'id': music_id, 'url': current}


def _send_frontend_file(filename: str) -> Response:
    response = send_from_directory(FRONTEND_DIST, filename)
    if filename.startswith('assets/'):
        response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
    else:
        response.headers['Cache-Control'] = 'no-cache'
    return response


# 创建Flask应用和服务实例
config = APIConfig()
app = Flask(__name__, static_folder=None)
api_service = MusicAPIService(config)


@app.before_request
def before_request():
    """请求前处理"""
    # 记录请求信息
    api_service.logger.info(
        f"{request.method} {request.path} - IP: {request.remote_addr} - "
        f"User-Agent: {request.headers.get('User-Agent', 'Unknown')}"
    )


@app.after_request
def after_request(response: Response) -> Response:
    """请求后处理 - 设置CORS头"""
    response.headers.add('Access-Control-Allow-Origin', config.cors_origins)
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,POST,OPTIONS')
    response.headers.add('Access-Control-Max-Age', '3600')
    response.headers.add(
        'Access-Control-Expose-Headers',
        'Content-Disposition,X-Download-Filename,X-Download-Message,'
        'X-Download-Level,X-Download-Type,X-Lyric-Format',
    )
    
    # 记录响应信息
    api_service.logger.info(f"响应状态: {response.status_code}")
    return response


@app.errorhandler(400)
def handle_bad_request(e):
    """处理400错误"""
    return APIResponse.error("请求参数错误", 400)


@app.errorhandler(404)
def handle_not_found(e):
    """处理404错误"""
    return APIResponse.error("请求的资源不存在", 404)


@app.errorhandler(500)
def handle_internal_error(e):
    """处理500错误"""
    api_service.logger.error(f"服务器内部错误: {e}")
    return APIResponse.error("服务器内部错误", 500)


@app.route('/')
def index() -> Response:
    """首页路由 - 返回 Vue 前端构建产物"""
    if FRONTEND_INDEX.is_file():
        return _send_frontend_file('index.html')
    return Response(FRONTEND_MISSING_HTML, status=503, mimetype='text/html')


@app.route('/resolve', methods=['GET'])
def resolve_music_link():
    """解析分享链接 / 短链，返回内容类型与 ID"""
    url = (request.args.get('url') or '').strip()
    if not url:
        return APIResponse.error("参数 'url' 不能为空", 400)
    try:
        return APIResponse.success(_resolve_music_link(url), "链接解析成功")
    except ValueError as e:
        return APIResponse.error(str(e), 422)
    except requests.RequestException as e:
        api_service.logger.error(f"解析短链接失败: {e}")
        return APIResponse.error(f"解析短链接失败: {str(e)}", 502)
    except Exception as e:
        api_service.logger.error(f"解析链接异常: {e}")
        return APIResponse.error(f"解析链接失败: {str(e)}", 500)


@app.route('/<path:filename>', methods=['GET'])
def frontend_static(filename: str):
    """Vue 前端静态资源 + SPA 回退"""
    if filename.startswith('api/'):
        abort(404)

    dist_root = FRONTEND_DIST.resolve()
    target = (FRONTEND_DIST / filename).resolve()
    try:
        target.relative_to(dist_root)
    except ValueError:
        abort(404)

    if target.is_file():
        return _send_frontend_file(filename)

    # 非资源路径（不带扩展名）交给 SPA；找不到的资源返回 404
    if FRONTEND_INDEX.is_file() and '.' not in Path(filename).name:
        return _send_frontend_file('index.html')
    abort(404)


@app.route('/login/status', methods=['GET'])
def login_status():
    """获取当前账号登录状态（不返回 Cookie 内容）"""
    try:
        return APIResponse.success(qr_auth.get_login_status(), "获取登录状态成功")
    except qr_auth.AuthError as e:
        api_service.logger.error(f"获取登录状态失败: {e}")
        return APIResponse.error(str(e), 502)
    except Exception as e:
        api_service.logger.error(f"获取登录状态异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"获取登录状态异常: {str(e)}", 500)


@app.route('/login/qr/create', methods=['GET', 'POST'])
def login_qr_create():
    """生成网易云音乐扫码登录二维码"""
    try:
        return APIResponse.success(qr_auth.create_qr_login(), "二维码生成成功")
    except qr_auth.AuthError as e:
        api_service.logger.error(f"生成登录二维码失败: {e}")
        return APIResponse.error(str(e), 502)
    except Exception as e:
        api_service.logger.error(f"生成登录二维码异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"生成登录二维码异常: {str(e)}", 500)


@app.route('/login/qr/check', methods=['GET'])
def login_qr_check():
    """轮询扫码状态；登录成功后自动保存 Cookie 到 cookie.txt"""
    key = (request.args.get('key') or '').strip()
    if not key:
        return APIResponse.error("参数 'key' 不能为空", 400)
    try:
        return APIResponse.success(qr_auth.check_qr_login(key), "查询扫码状态成功")
    except qr_auth.AuthError as e:
        api_service.logger.error(f"查询扫码状态失败: {e}")
        return APIResponse.error(str(e), 502)
    except Exception as e:
        api_service.logger.error(f"查询扫码状态异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"查询扫码状态异常: {str(e)}", 500)


@app.route('/login/logout', methods=['POST'])
def login_logout():
    """退出登录：清空 cookie.txt 并清除音频地址缓存"""
    try:
        return APIResponse.success(qr_auth.logout(), "已退出登录")
    except qr_auth.AuthError as e:
        api_service.logger.error(f"退出登录失败: {e}")
        return APIResponse.error(str(e), 500)
    except Exception as e:
        api_service.logger.error(f"退出登录异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"退出登录异常: {str(e)}", 500)


@app.route('/health', methods=['GET'])
def health_check():
    """健康检查API"""
    try:
        # 检查 Cookie 状态：直接读 cookie.txt
        cookies = load_cookies()
        cookie_status = 'valid' if cookies else 'invalid'

        health_info = {
            'service': 'running',
            'timestamp': int(time.time()) if 'time' in sys.modules else None,
            'cookie_status': cookie_status,
            'cookie_count': len(cookies),
            'downloads_dir': str(api_service.downloads_path.absolute()),
            'version': '2.2.0',
            'enhanced_api': enhanced_api.get_base_url()
        }

        return APIResponse.success(health_info, "API服务运行正常")
        
    except Exception as e:
        api_service.logger.error(f"健康检查失败: {e}")
        return APIResponse.error(f"健康检查失败: {str(e)}", 500)


@app.route('/song', methods=['GET', 'POST'])
@app.route('/Song_V1', methods=['GET', 'POST'])  # 向后兼容
def get_song_info():
    """获取歌曲信息API"""
    try:
        # 获取请求参数
        data = api_service._safe_get_request_data()
        song_ids = data.get('ids') or data.get('id')
        url = data.get('url')
        level = data.get('level', 'lossless')
        info_type = data.get('type', 'url')
        
        # 参数验证
        if not song_ids and not url:
            return APIResponse.error("必须提供 'ids'、'id' 或 'url' 参数")
        
        # 提取音乐ID
        music_id = api_service._extract_music_id(song_ids or url)
        
        # 验证音质参数
        valid_levels = ['standard', 'exhigh', 'lossless', 'hires', 'sky', 'jyeffect', 'jymaster', 'vivid', 'dolby']
        if level not in valid_levels:
            return APIResponse.error(f"无效的音质参数，支持: {', '.join(valid_levels)}")
        
        # 验证类型参数
        valid_types = ['url', 'name', 'lyric', 'json']
        if info_type not in valid_types:
            return APIResponse.error(f"无效的类型参数，支持: {', '.join(valid_types)}")
        
        cookies = api_service._get_cookies()
        
        # 根据类型获取不同信息
        if info_type == 'url':
            # 使用网易云音乐增强 API 解析实际音频链接（支持 randomCNIP 与 cookie 透传）
            url_info = enhanced_api.resolve_song_url(music_id, level)
            if not url_info.get('url') or url_info.get('free_trial'):
                return APIResponse.error(enhanced_api.unavailable_reason(url_info), 404)
            size_bytes = url_info.get('size') or 0
            actual_level = url_info.get('level') or level
            response_data = {
                'id': url_info.get('id') or music_id,
                'url': url_info.get('url'),
                'level': actual_level,
                'quality_name': api_service._get_quality_display_name(actual_level),
                'size': size_bytes,
                'size_formatted': api_service._format_file_size(size_bytes),
                'type': url_info.get('type'),
                'bitrate': url_info.get('br')
            }
            return APIResponse.success(response_data, "获取歌曲URL成功")

        elif info_type == 'name':
            result = name_v1(music_id)
            return APIResponse.success(result, "获取歌曲信息成功")

        elif info_type == 'lyric':
            result = lyric_v1(music_id, cookies)
            return APIResponse.success(result, "获取歌词成功")

        elif info_type == 'json':
            # 获取完整的歌曲信息（用于前端解析）
            song_info = name_v1(music_id)
            lyric_info = lyric_v1(music_id, cookies)

            if not song_info or 'songs' not in song_info or not song_info['songs']:
                return APIResponse.error("未找到歌曲信息", 404)

            song_data = song_info['songs'][0]

            # 构建前端期望的响应格式
            response_data = {
                'id': music_id,
                'name': song_data.get('name', ''),
                'ar_name': ', '.join(artist['name'] for artist in song_data.get('ar', [])),
                'al_name': song_data.get('al', {}).get('name', ''),
                'pic': song_data.get('al', {}).get('picUrl', ''),
                'level': level,
                'lyric': lyric_info.get('lrc', {}).get('lyric', '') if lyric_info else '',
                'tlyric': lyric_info.get('tlyric', {}).get('lyric', '') if lyric_info else '',
                'url': '',
                'size': '获取失败',
                'type': '',
                'bitrate': 0,
                'url_available': False,
                'unavailable_reason': '',
            }

            # 通过增强 API 解析实际可下载的音频信息
            try:
                url_info = enhanced_api.resolve_song_url(music_id, level)
                if url_info.get('url') and not url_info.get('free_trial'):
                    size_bytes = url_info.get('size') or 0
                    response_data.update({
                        'url': url_info.get('url', ''),
                        'size': api_service._format_file_size(size_bytes) if size_bytes else '获取失败',
                        'level': url_info.get('level') or level,
                        'type': url_info.get('type') or '',
                        'bitrate': url_info.get('br') or 0,
                        'url_available': True,
                    })
                else:
                    response_data['unavailable_reason'] = enhanced_api.unavailable_reason(url_info)
            except enhanced_api.EnhancedAPIError as e:
                response_data['unavailable_reason'] = str(e)

            return APIResponse.success(response_data, "获取歌曲信息成功")

    except APIException as e:
        api_service.logger.error(f"API调用失败: {e}")
        return APIResponse.error(f"API调用失败: {str(e)}", 500)
    except enhanced_api.EnhancedAPIError as e:
        api_service.logger.error(f"增强 API 调用失败: {e}")
        return APIResponse.error(str(e), 502)
    except Exception as e:
        api_service.logger.error(f"获取歌曲信息异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"服务器错误: {str(e)}", 500)


@app.route('/search', methods=['GET', 'POST'])
@app.route('/Search', methods=['GET', 'POST'])  # 向后兼容
def search_music_api():
    """搜索音乐API"""
    try:
        # 获取请求参数
        data = api_service._safe_get_request_data()
        keyword = data.get('keyword') or data.get('keywords') or data.get('q')
        limit = int(data.get('limit', 30))
        offset = int(data.get('offset', 0))
        search_type = data.get('type', '1')  # 1-歌曲, 10-专辑, 100-歌手, 1000-歌单
        
        # 参数验证
        validation_error = api_service._validate_request_params({'keyword': keyword})
        if validation_error:
            return validation_error
        
        # 限制搜索数量
        if limit > 100:
            limit = 100
        
        cookies = api_service._get_cookies()
        result = search_music(keyword, cookies, limit)
        
        # search_music返回的是歌曲列表，需要包装成前端期望的格式
        if result:
            for song in result:
                # 添加艺术家字符串（如果需要）
                if 'artists' in song:
                    song['artist_string'] = song['artists']
        
        return APIResponse.success(result, "搜索完成")
        
    except ValueError as e:
        return APIResponse.error(f"参数格式错误: {str(e)}")
    except Exception as e:
        api_service.logger.error(f"搜索音乐异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"搜索失败: {str(e)}", 500)


@app.route('/playlist', methods=['GET', 'POST'])
@app.route('/Playlist', methods=['GET', 'POST'])  # 向后兼容
def get_playlist():
    """获取歌单详情API"""
    try:
        # 获取请求参数
        data = api_service._safe_get_request_data()
        playlist_id = data.get('id')
        
        # 参数验证
        validation_error = api_service._validate_request_params({'playlist_id': playlist_id})
        if validation_error:
            return validation_error
        
        cookies = api_service._get_cookies()
        result = playlist_detail(playlist_id, cookies)
        
        # 适配前端期望的响应格式
        response_data = {
            'status': 'success',
            'playlist': result
        }
        
        return APIResponse.success(response_data, "获取歌单详情成功")
        
    except Exception as e:
        api_service.logger.error(f"获取歌单异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"获取歌单失败: {str(e)}", 500)


@app.route('/album', methods=['GET', 'POST'])
@app.route('/Album', methods=['GET', 'POST'])  # 向后兼容
def get_album():
    """获取专辑详情API"""
    try:
        # 获取请求参数
        data = api_service._safe_get_request_data()
        album_id = data.get('id')
        
        # 参数验证
        validation_error = api_service._validate_request_params({'album_id': album_id})
        if validation_error:
            return validation_error
        
        cookies = api_service._get_cookies()
        result = album_detail(album_id, cookies)
        
        # 适配前端期望的响应格式
        response_data = {
            'status': 200,
            'album': result
        }
        
        return APIResponse.success(response_data, "获取专辑详情成功")
        
    except Exception as e:
        api_service.logger.error(f"获取专辑异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"获取专辑失败: {str(e)}", 500)


@app.route('/download', methods=['GET', 'POST'])
@app.route('/Download', methods=['GET', 'POST'])  # 向后兼容
def download_music_api():
    """下载音乐压缩包API（音乐 + 封面 + 逐字歌词）"""
    zip_path = None
    try:
        data = api_service._safe_get_request_data()
        music_id = data.get('id')
        quality = data.get('quality', 'lossless')

        validation_error = api_service._validate_request_params({'music_id': music_id})
        if validation_error:
            return validation_error

        valid_qualities = ['standard', 'exhigh', 'lossless', 'hires', 'sky', 'jyeffect', 'jymaster', 'vivid', 'dolby']
        if quality not in valid_qualities:
            return APIResponse.error(f"无效的音质参数，支持: {', '.join(valid_qualities)}")

        music_id = api_service._extract_music_id(music_id)
        package = music_package.build_song_package(music_id, quality)
        zip_path = package['path']

        response = send_file(
            zip_path,
            as_attachment=True,
            download_name=package['filename'],
            mimetype='application/zip',
        )
        # Content-Disposition 同时提供 ASCII 回退名与 UTF-8 文件名
        ascii_tag = re.sub(r'[^A-Za-z0-9._ -]+', '', package.get('quality_tag') or 'audio').strip() or 'audio'
        ascii_name = f'music [{ascii_tag}].zip'
        response.headers['Content-Disposition'] = (
            f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(package['filename'], safe='')}"
        )
        response.headers['X-Download-Message'] = 'Package completed successfully'
        response.headers['X-Download-Filename'] = quote(package['filename'], safe='')
        response.headers['X-Download-Level'] = package.get('level') or quality
        response.headers['X-Download-Type'] = package.get('type') or ''
        response.headers['X-Lyric-Format'] = package.get('lyric_format') or 'none'
        response.headers['Cache-Control'] = 'no-store'

        # 文件句柄已在 send_file 内打开；请求处理结束后即可安全删除临时文件
        package_path = zip_path

        @after_this_request
        def _cleanup_package(resp, path=package_path):
            music_package.cleanup_package(path)
            return resp

        zip_path = None
        return response

    except music_package.PackageError as e:
        api_service.logger.error(f"打包下载失败: {e.error_code} - {e.message}")
        return APIResponse.error(e.message, e.status_code, e.error_code)
    except enhanced_api.EnhancedAPIError as e:
        api_service.logger.error(f"增强 API 调用失败: {e}")
        return APIResponse.error(str(e), 502)
    except Exception as e:
        api_service.logger.error(f"下载音乐异常: {e}\n{traceback.format_exc()}")
        return APIResponse.error(f"下载异常: {str(e)}", 500)
    finally:
        if zip_path:
            music_package.cleanup_package(zip_path)


@app.route('/api/info', methods=['GET'])
def api_info():
    """API信息接口"""
    try:
        info = {
            'name': '网易云音乐API服务',
            'version': '2.2.0',
            'description': '提供网易云音乐相关API服务',
            'endpoints': {
                '/health': 'GET - 健康检查',
                '/song': 'GET/POST - 获取歌曲信息',
                '/search': 'GET/POST - 搜索音乐',
                '/playlist': 'GET/POST - 获取歌单详情',
                '/album': 'GET/POST - 获取专辑详情',
                '/download': 'GET/POST - 下载音乐压缩包（音乐+封面+逐字歌词）',
                '/resolve': 'GET - 解析分享链接/短链',
                '/login/status': 'GET - 获取账号登录状态',
                '/login/qr/create': 'GET/POST - 生成扫码登录二维码',
                '/login/qr/check': 'GET - 轮询扫码登录状态',
                '/login/logout': 'POST - 退出登录',
                '/api/info': 'GET - API信息'
            },
            'supported_qualities': [
                'standard', 'exhigh', 'lossless', 
                'hires', 'sky', 'jyeffect', 'jymaster', 'vivid', 'dolby'
            ],
            'config': {
                'downloads_dir': str(api_service.downloads_path.absolute()),
                'max_file_size': f"{config.max_file_size // (1024*1024)}MB",
                'request_timeout': f"{config.request_timeout}s"
            }
        }
        
        return APIResponse.success(info, "API信息获取成功")
        
    except Exception as e:
        api_service.logger.error(f"获取API信息异常: {e}")
        return APIResponse.error(f"获取API信息失败: {str(e)}", 500)


def start_api_server():
    """启动API服务器"""
    try:
        print("\n" + "="*60)
        print("🚀 网易云音乐API服务启动中...")
        print("="*60)
        print(f"📡 服务地址: http://{config.host}:{config.port}")
        print(f"📁 下载目录: {api_service.downloads_path.absolute()}")
        print(f"📋 日志级别: {config.log_level}")
        print("\n📚 API端点:")
        print(f"  ├─ GET  /health        - 健康检查")
        print(f"  ├─ POST /song          - 获取歌曲信息")
        print(f"  ├─ POST /search        - 搜索音乐")
        print(f"  ├─ POST /playlist      - 获取歌单详情")
        print(f"  ├─ POST /album         - 获取专辑详情")
        print(f"  ├─ POST /download      - 下载音乐压缩包（音乐+封面+逐字歌词）")
        print(f"  ├─ GET  /resolve       - 解析分享链接/短链")
        print(f"  ├─ GET  /login/status  - 获取账号登录状态")
        print(f"  ├─ GET  /login/qr/create - 生成扫码登录二维码")
        print(f"  ├─ GET  /login/qr/check  - 轮询扫码登录状态")
        print(f"  ├─ POST /login/logout  - 退出登录")
        print(f"  └─ GET  /api/info      - API信息")
        print("\n🎵 支持的音质:")
        print(f"  standard, higher, exhigh, lossless, hires, sky, jyeffect, jymaster, vivid, dolby")
        print(f"🎧 增强 API: {enhanced_api.get_base_url()}")
        print("="*60)
        print(f"⏰ 启动时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("🌟 服务已就绪，等待请求...\n")
        
        # 启动Flask应用
        app.run(
            host=config.host,
            port=config.port,
            debug=config.debug,
            threaded=True
        )
        
    except KeyboardInterrupt:
        print("\n\n👋 服务已停止")
    except Exception as e:
        api_service.logger.error(f"启动服务失败: {e}")
        print(f"❌ 启动失败: {e}")
        sys.exit(1)


if __name__ == '__main__':
    start_api_server()

