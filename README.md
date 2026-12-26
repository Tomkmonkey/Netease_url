# 网易云音乐无损解析（Vue 3 响应式版）

<div align="center">

![GitHub license](https://img.shields.io/github/license/Tomkmonkey/Netease_url?style=flat-square)
![Vue](https://img.shields.io/badge/Vue-3-42b883?style=flat-square&logo=vue.js)
![Flask](https://img.shields.io/badge/Flask-3-000000?style=flat-square&logo=flask)

**功能强大的网易云音乐解析与 ZIP 打包下载工具**

支持歌曲搜索 | 单曲解析 | 歌单解析 | 专辑解析 | 音乐下载

全新 **Vue 3 + Vite** 响应式前端：粘贴链接即可自动识别歌曲 / 歌单 / 专辑，选择音质后一键下载 **ZIP 压缩包（音乐 + 封面 + 逐字歌词）**，支持桌面与移动端。音频解析接入 [网易云音乐增强 API](https://api-enhanced.867831.xyz/docs/#/)。

[使用文档](./使用文档.md) • [增强 API 文档](https://api-enhanced.867831.xyz/docs/#/) • [问题反馈](https://github.com/Tomkmonkey/Netease_url/issues)

</div>

---

## 授权说明 / License

本仓库中的源代码基于 **MIT License** 开源，任何人可按 MIT 条款使用、修改和分发本仓库代码。

⚠️ 注意：
线上体验版本（Online Demo / 官网体验页）是作者另行独立开发的闭源产品，
不属于本仓库 MIT 代码的一部分。
线上版本的权利声明以对应产品页面为准（可能标注 All rights reserved）。

简单说：
- 本仓库代码 → MIT
- 线上体验站 → 闭源，独立作品

## ✨ 功能特性

### 🎵 核心功能
- **🔍 歌曲搜索**：支持关键词搜索网易云音乐库中的歌曲
- **🎧 单曲解析**：解析单首歌曲的详细信息和下载链接
- **📋 歌单解析**：批量解析歌单中的所有歌曲信息
- **💿 专辑解析**：批量解析专辑中的所有歌曲信息
- **⬇️ 音乐下载**：每次下载生成 ZIP 压缩包，内含音乐文件、封面图与逐字歌词（`.yrc`，无逐字歌词时回退为 `.lrc`）
- **🎼 逐字歌词**：通过增强 API `/lyric/new` 获取逐字歌词（YRC），并自动处理封面与音频打包
- **🎚️ 实际音质提示**：所选音质无音源时自动返回最高可用音质，并在结果卡片与压缩包文件名中标注实际音质
- **🔗 智能识别**：自动识别歌曲、歌单、专辑链接，支持短链、分享文案、数字 ID 与关键词搜索
- **📱 响应式前端**：Vue 3 单页应用，适配桌面、平板与手机
- **📦 批量下载**：歌单 / 专辑 / 搜索结果支持逐首或按顺序批量下载，可随时停止
- **🔐 扫码登录 VIP**：在设置抽屉中使用网易云音乐 App 扫码登录黑胶会员账号，自动保存 Cookie 并识别昵称与 VIP 标识，支持随时退出登录

### 🎼 音质支持
- `standard`：标准音质 (128kbps)
- `exhigh`：极高音质 (320kbps)
- `lossless`：无损音质 (FLAC)
- `hires`：Hi-Res音质 (24bit/96kHz)
- `jyeffect`：高清环绕声
- `sky`：沉浸环绕声
- `jymaster`：超清母带
- `vivid`：臻音全景声

### 🌐 使用方式
- **Web界面**：直观友好的网页操作界面
- **RESTful API**：完整的API接口支持
- **批量处理**：支持歌单和专辑的批量解析
- **多格式支持**：支持ID和链接多种输入格式

---

## 🚀 快速开始

### 环境要求
- Python 3.10+（推荐 Python 3.12，与 Docker 镜像一致）
- Node.js 20.19+ 或 22.12+（构建 Vue 前端，Docker 构建会自动处理）
- 网易云音乐黑胶会员账号

### 安装步骤

#### 1. 克隆项目
```bash
git clone https://github.com/Tomkmonkey/Netease_url.git
cd Netease_url
```

#### 2. 安装依赖
```bash
pip install -r requirements.txt
```

#### 3. 配置Cookie
在 `cookie.txt` 文件中填入黑胶会员账号的Cookie（也可以先留空或保留旧内容，启动后在页面「设置 → 账号登录」中扫码登录自动写入）：

> 💡 **获取Cookie方法**：登录网易云音乐网页版 → F12开发者工具 → Network标签页 → 复制任意请求的Cookie值


> 杜比全景声音质需要设备支持，不同的设备可能会返回不同码率的 url cookie 需要传入os=pc保证返回正常码率的 url

#### 4. 构建前端
前端源码位于 `frontend/`，构建产物输出到 `frontend/dist/`，由 Flask 直接托管：
```bash
cd frontend
npm install
npm run build
cd ..
```

#### 5. 启动服务
```bash
python main.py
```

#### 6. 访问界面
打开浏览器访问：`http://localhost:5000`

### 🛠️ 前端开发模式
开发时可以同时启动后端与 Vite 开发服务器（Vite 会把接口请求代理到 `http://127.0.0.1:5000`）：
```bash
# 终端 1：启动后端
python main.py

# 终端 2：启动前端热更新
cd frontend
npm run dev
```
打开 `http://localhost:5173` 即可。若后端不在默认地址，可通过 `VITE_API_PROXY=http://host:port npm run dev` 指定代理目标。

### 🐳 Docker部署

Docker Compose 默认使用冷门宿主机端口 **20231**（容器内仍为 5000）：

```bash
# 使用Docker Compose（自动完成前端构建，登录凭据持久化在 ./data/cookie.txt）
docker compose up -d
# 访问 http://localhost:20231

# 或使用Docker（多阶段构建，自动构建 Vue 前端）
docker build -t netease-music-api .
docker run -d -p 20231:5000 \
  -e COOKIE_FILE=/app/data/cookie.txt \
  -v "$(pwd)/data:/app/data" \
  netease-music-api
# 访问 http://localhost:20231
```

> 从旧版本升级：旧版把 `cookie.txt` 单文件挂载到 `/app/cookie.txt`。新版改为挂载 `./data` 目录，把登录凭据放在 `./data/cookie.txt`。更新时先执行：
> ```bash
> mkdir -p data
> [ -f cookie.txt ] && cp cookie.txt data/cookie.txt || true
> docker compose up -d --build --force-recreate
> ```

### 🎧 增强音乐接口

音频 URL 解析、歌曲详情、封面与逐字歌词均通过 [api-enhanced](https://api-enhanced.867831.xyz/docs/#/) 获取，默认无需额外配置：

- 默认地址：`https://api-enhanced.867831.xyz`，可用环境变量 `ENHANCED_API_BASE` 覆盖
- 自动附带 `randomCNIP=true` 与时间戳，缓解海外服务器地区限制和接口缓存问题
- 自动读取 `cookie.txt` 并以 `cookie` 参数透传给增强 API，用于获取会员音质
- 每次下载会实时打包音频、封面（`cover.jpg/png/...`）与逐字歌词（`.yrc`，回退 `.lrc`）为 ZIP；临时压缩包在响应结束后自动清理
- 若接口仅返回 45 秒试听片段（`freeTrialInfo`），服务端会拒绝打包并提示需要有效的黑胶会员 Cookie，避免下载到不完整音频

可选环境变量：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `ENHANCED_API_BASE` | `https://api-enhanced.867831.xyz` | 增强 API 地址 |
| `ENHANCED_API_TIMEOUT` | `25` | 请求增强 API 的超时时间（秒） |
| `ENHANCED_API_CACHE_TTL` | `60` | 音频 URL 短时缓存时间（秒） |
| `MAX_PACKAGE_AUDIO_MB` | `512` | 单个压缩包允许的最大音频体积（MB） |
| `COOKIE_FILE` | `cookie.txt` | Cookie 文件路径（扫码登录写入与接口读取共用） |

### 🔐 扫码登录接口

扫码登录不经过第三方接口，直接调用网易云音乐 eapi：

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/login/status` | GET | 校验 `cookie.txt` 并获取账号昵称、头像、VIP 类型；不返回 Cookie 内容 |
| `/login/qr/create` | GET / POST | 生成登录 unikey 与 SVG 二维码（data URL），有效期约 180 秒 |
| `/login/qr/check?key=...` | GET | 轮询扫码状态：`waiting` / `scanned` / `expired` / `confirmed` / `error`；`confirmed` 时自动保存 Cookie 并清除音频缓存 |
| `/login/logout` | POST | 原地清空 `cookie.txt` 并清除音频地址缓存 |

- 登录成功时会把 `MUSIC_U`、`__csrf`、`NMTID` 等全部 Cookie 一并保存，并自动补全 `os=pc`、`appver=8.9.70`
- 已失效的旧 Cookie 在设置抽屉中会显示为「登录已失效」，可直接重新扫码
- 需要 `qrcode` Python 依赖（已在 `requirements.txt` 中），二维码以纯 SVG 输出，无需 Pillow

---

## 📖 使用指南

### Web界面使用

新版界面只有一个输入框，会自动判断你粘贴的内容：

#### ⬇️ 单曲下载（ZIP 压缩包）
1. 粘贴歌曲链接、分享文案或直接输入歌曲 ID
2. 选择音质：`MP3 320 kbps`（极高）、`FLAC 无损音质`（无损）、`M4A 128 kbps`（标准）
3. 点击**下载**，页面会显示歌曲信息与打包进度，完成后保存一个 ZIP 压缩包到浏览器下载目录
4. 压缩包解压后目录形如 `歌曲名 - 歌手/`，内含：
   - 音乐文件：`歌曲名 - 歌手.mp3`（或 `.flac` / `.m4a`，按接口实际返回）
   - 封面图：`cover.jpg`（或 `cover.png`，高清封面）
   - 逐字歌词：`歌曲名 - 歌手.yrc`（无逐字歌词时为 `.lrc`；都没有时省略并在结果中提示）
5. 若所选音质没有音源，会按实际可用音质打包（例如选 FLAC 实际得到 MP3 320 kbps），结果卡片会标注实际音质；需要会员的歌曲若无有效 Cookie，会提示仅能获取试听片段并停止打包

#### 📋 歌单 / 专辑下载
1. 粘贴歌单或专辑链接（也支持 `163cn.tv` 短链）
2. 页面展示曲目列表后，可点击单首歌曲的**下载**，或点击**下载全部**按顺序批量下载（每首歌生成一个独立 ZIP 压缩包）
3. 批量下载时可随时点击**停止**；失败的曲目会保留错误原因，可单独**重试**

#### 🔍 歌曲搜索
1. 在输入框直接输入歌名、歌手等关键词（不是链接或 ID 时自动按关键词搜索）
2. 在搜索结果中点击**下载**或**下载全部**

#### 🔐 扫码登录 VIP
1. 点击右上角的设置图标，打开「账号登录」区域
2. 点击「扫码登录」，使用网易云音乐 App 扫描二维码（二维码约 3 分钟有效，过期或已扫码后可在弹窗内刷新）
3. 在手机上确认登录后，服务端会自动将 Cookie 写入 `cookie.txt` 并清除旧的音频地址缓存；设置抽屉会显示昵称与「黑胶 VIP / 黑胶 SVIP」标识
4. 需要会员音质的歌曲（包括之前提示「仅能获取试听片段」的歌曲）可直接回到首页重新下载
5. 点击「退出登录」会清空 `cookie.txt` 并恢复为未登录状态（不会删除本机其他设置与下载记录）

> 扫码登录通过网易云音乐官方 eapi 接口完成，Cookie 仅在服务端保存与使用，不会返回给浏览器。Docker 部署时登录凭据保存在挂载目录的 `./data/cookie.txt`，重建容器后仍会保留。

#### 🧭 顶部入口
- **使用方法**：图文步骤与支持的链接格式
- **常见问题**：音质、批量下载、失败排查等说明
- **设置图标**：账号登录（扫码 / 退出）、服务状态、Cookie 文件状态与最近下载记录

> 界面采用响应式布局，手机端会自动切换为竖排音质选项与全宽结果卡片。

### 支持的链接格式

```
# 歌曲链接
https://music.163.com/song?id=1234567890
https://music.163.com/#/song?id=1234567890

# 歌单链接
https://music.163.com/playlist?id=1234567890
https://music.163.com/#/playlist?id=1234567890

# 专辑链接
https://music.163.com/album?id=1234567890
https://music.163.com/#/album?id=1234567890

# 短链接（前端会先调用 /resolve 识别类型）
https://163cn.tv/xxxxxx

# 网易云音乐 App 分享文案（整段粘贴即可，会自动提取其中的链接）
分享周杰伦的单曲《晴天》: https://y.music.163.com/m/song?id=186016&uct2=... (来自@网易云音乐)

# 直接使用ID
1234567890

# 关键词搜索（非链接、非纯数字时按关键词搜索）
晴天 周杰伦
```

## 🔌 API接口文档

### 基础信息
- **Base URL**: 直连后端为 `http://localhost:5000`；Docker Compose 部署为 `http://localhost:20231`
- **请求方式**: GET / POST
- **响应格式**: JSON

### 接口列表

#### 1. 健康检查
```http
GET /health
```
**响应示例**:
```json
{
  "status": "ok",
  "message": "Service is running"
}
```

#### 2. 歌曲搜索
```http
POST /search
Content-Type: application/json

{
  "keywords": "周杰伦 稻香",
  "limit": 10
}
```
**响应示例**:
```json
{
  "code": 200,
  "result": {
    "songs": [
      {
        "id": 185668,
        "name": "稻香",
        "artists": ["周杰伦"],
        "album": "魔杰座",
        "duration": 223000
      }
    ]
  }
}
```

#### 3. 单曲解析
```http
POST /song
Content-Type: application/json

{
  "id": "185668"
}
```

#### 4. 歌单解析
```http
POST /playlist
Content-Type: application/json

{
  "id": "123456789"
}
```

#### 5. 专辑解析
```http
POST /album
Content-Type: application/json

{
  "id": "123456789"
}
```

#### 6. 音乐下载（ZIP 压缩包）
```http
POST /download
Content-Type: application/json

{
  "id": "185668",
  "quality": "lossless"
}
```
**响应**: `application/zip` 压缩包文件流，包含音乐、封面与逐字歌词（或 LRC 回退）。响应附带以下头部：

| 响应头 | 说明 |
| --- | --- |
| `Content-Disposition` | ZIP 文件名（如 `朋友的酒 - 李晓杰、玉萨 [MP3 320K].zip`） |
| `X-Download-Filename` | URL 编码后的 ZIP 文件名 |
| `X-Download-Level` | 实际返回的音质等级（如 `exhigh`、`lossless`） |
| `X-Download-Type` | 实际音频格式（如 `mp3`、`flac`） |
| `X-Lyric-Format` | 歌词类型：`yrc`（逐字）/ `lrc`（标准）/ `none` |

失败时返回 JSON 错误，例如：
- `404 TRIAL_ONLY`：仅能获取试听片段（需要有效 Cookie）
- `404 AUDIO_UNAVAILABLE`：当前音质暂无可用音源
- `413 AUDIO_TOO_LARGE`：音频超过 `MAX_PACKAGE_AUDIO_MB` 限制

> `/song` 接口同样改为通过增强 API 解析音频地址；`type=json` 时新增 `url_available`、`unavailable_reason`、`type`、`bitrate` 字段，并返回实际音质 `level` 与格式化大小 `size`。

#### 7. 解析分享链接 / 短链
```http
GET /resolve?url=https://163cn.tv/xxxxxx
```
**响应**:
```json
{
  "status": 200,
  "success": true,
  "data": {
    "type": "song",
    "id": "186016",
    "url": "https://music.163.com/song?id=186016"
  }
}
```
`type` 可为 `song` / `playlist` / `album`。前端在识别到 `163cn.tv` 短链时会先调用此接口，再进入对应流程。

#### 8. 前端页面
```http
GET /
```
返回构建后的 Vue 单页应用（`frontend/dist/index.html`），静态资源位于 `/assets/*`。未构建前端时会返回构建提示页。

---

## 音质参数说明（仅限单曲解析）

- `standard`：标准音质
- `exhigh`：极高音质
- `lossless`：无损音质
- `hires`：Hi-Res音质
- `jyeffect`：高清环绕声
- `sky`：沉浸环绕声
- `jymaster`：超清母带
- `vivid`：臻音全景声

> 黑胶VIP音质：standard, exhigh, lossless, hires, jyeffect  
> 黑胶SVIP音质：sky, jymaster, vivid

---

## Docker 一键部署

1. **修改参数（可选）**

   - 默认已映射到冷门端口 `20231`，访问 `http://localhost:20231`。如需修改，请编辑 `docker-compose.yml` 中的 `ports` 配置，例如：

     ```yaml
     ports:
       - "20231:5000"
     ```

2. **数据目录与登录凭据（无需手动创建 cookie.txt）**

   `docker-compose.yml` 会把项目根目录下的 `./data` 挂载到容器 `/app/data`，并通过 `COOKIE_FILE=/app/data/cookie.txt` 指定登录凭据位置：
   - 首次启动可不用准备任何 Cookie，直接在页面「设置 → 账号登录」扫码，成功后自动生成 `./data/cookie.txt`
   - 想手动配置 Cookie 时，写入 `./data/cookie.txt` 即可
   - 不再使用单文件挂载 `./cookie.txt`，避免文件缺失时被 Docker 自动创建成目录导致写入失败
   - 从旧版升级时，可先执行 `mkdir -p data && [ -f cookie.txt ] && cp cookie.txt data/cookie.txt || true` 再重建容器

3. **启动服务**

   ```bash
   docker compose up -d
   ```

   镜像采用多阶段构建：第一阶段用 Node 构建 `frontend/`，第二阶段把 `frontend/dist` 复制到 Flask 镜像中，无需在宿主机安装 Node.js。

---

## 相关项目

- [Suxiaoqinx/Netease_url](https://github.com/Suxiaoqinx/Netease_url)：原版 Flask + Bootstrap 项目，本项目在其基础上重写了 Vue 3 前端与 ZIP 打包下载
- [api-enhanced](https://github.com/neteasecloudmusicapienhanced/api-enhanced)：本项目音频解析、封面与逐字歌词所依赖的增强 API

---

## 注意事项

- 免费歌曲可直接解析音频并打包；无损、Hi-Res 及部分会员歌曲需要在页面「设置 → 账号登录」中扫码登录有效的黑胶会员账号（或手动在 `cookie.txt` 配置有效 Cookie）才能获取完整音频。
- 若增强 API 返回试听片段（`freeTrialInfo`），服务端会拒绝打包并提示，不会生成只有 45 秒试听的压缩包。
- 部分歌曲没有逐字歌词时会自动改用标准 LRC 歌词；两者都没有时压缩包内不含歌词文件，结果卡片会标注「暂无歌词」。
- Cookie 格式请严格按照 `cookie.txt` 示例填写。

---

## 致谢

- [Suxiaoqinx/Netease_url](https://github.com/Suxiaoqinx/Netease_url)（原项目）
- [Ravizhan](https://github.com/ravizhan)
- [api-enhanced](https://github.com/neteasecloudmusicapienhanced/api-enhanced)

---

## 反馈与交流

- 在 GitHub [Issues](https://github.com/Tomkmonkey/Netease_url/issues) 提交反馈

---

欢迎 Star、Fork 和 PR！



