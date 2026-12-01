# 满满去水印 (Manman Downloader)

抖音 / 小红书 去水印下载器 —— Windows 桌面小工具，粘贴分享链接即可保存无水印原片与原图。

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

## 功能

- **抖音**：单作品、作者主页批量，输出无水印 mp4 + 封面 + 原声 + 文案
- **小红书**：图文笔记保存原始分辨率原图（非 1080 压缩版），视频笔记保存原始码流
- 两个平台链接可混粘，一行一条，按域名自动分流
- 图集作品逐张保存，封面与首图重复时自动去重
- 进度条 + 实时日志 + 可取消

## 截图

```
┌─ 满满去水印  v1.1 ─────────────────────────────┐
│ 粘贴抖音 / 小红书分享文本或链接（一行一个）      │
│ ┌───────────────────────────────────────────┐ │
│ │ https://v.douyin.com/xxxxx/               │ │
│ │ https://www.xiaohongshu.com/explore/...   │ │
│ └───────────────────────────────────────────┘ │
│ ☑ 保存封面  ☐ 保存原声  ☑ 保存文案  ☑ 浏览器兜底 │
│ 保存到：[C:\Users\xxx\Downloads\满满去水印] [浏览] │
│ [▶ 开始下载] [■ 取消] [清空日志]                  │
└───────────────────────────────────────────────┘
```

## 快速开始

### 方式一：安装包

下载 Release 里的 `满满去水印_x.x_安装包.exe`，双击安装即可，无需 Python 环境。

### 方式二：绿色版

下载 `满满去水印_x.x_绿色版.zip`，解压后双击 `满满去水印.exe`。

### 方式三：源码运行

```bash
git clone <this-repo>
cd manman-downloader

python -m venv .venv
.venv\Scripts\activate

pip install httpx playwright

python app.py
```

或直接双击 `install.bat` 自动建环境装依赖，再双击 `启动满满去水印.vbs`。

## 原理

全部本地运行，不经过任何第三方服务器。

### 抖音

| 通道 | 做法 |
|---|---|
| 快通道 | 请求 `iesdouyin.com` 分享页，从 `_ROUTER_DATA` 取 `play_addr`，把带水印的 `/playwm/` 改成 `/play/` 拿无水印源 |
| 慢通道 | 无头 Chrome 打开 `douyin.com/video/<id>`，拦截官方 `aweme/detail` 接口，一次拿到 60+ 条备用直链，下载失败自动换线 |

抖音网页端接口有 `a_bogus` 签名和 `Uifid` 风控，直接调 API 会返回 403，所以这里走分享页 + 浏览器拦截两条路绕开签名。

### 小红书

网页端未登录会被跳转到 `/login`，`/api/sns/web/v1/feed` 返回 406。可用做法是用移动端 UA 打开：

```
https://www.xiaohongshu.com/explore/<note_id>?xsec_token=<token>
```

服务端会把整条笔记渲染进 `window.__INITIAL_STATE__`，**无需登录、无需签名算法**：

- 图文 → `imageList[].fileId` → `https://ci.xiaohongshu.com/<fileId>` 拿原图
- 视频 → `video.consumer.originVideoKey` → `https://sns-video-bd.xhscdn.com/<key>` 拿原始码流

注意小红书链接**必须带 `xsec_token`**（App 里「分享 → 复制链接」得到的都带），手抄 note id 打不开。

## 文件结构

```
manman-downloader/
├── app.py                 图形界面（Tkinter）
├── core.py                抖音引擎 + 下载器 + 通用媒体模型
├── xhs.py                 小红书引擎
├── app.ico                图标
├── build.spec             PyInstaller 打包配置
├── setup.iss              Inno Setup 安装包脚本
├── install.bat            一键建环境
├── 启动满满去水印.vbs       无控制台窗口启动
└── 使用说明.txt
```

## 打包

```bash
pip install pyinstaller
python -m PyInstaller --noconfirm --clean build.spec
```

再装 [Inno Setup](https://jrsoftware.org/isdl.php)，用 `ISCC.exe setup.iss` 编译安装包。

## 配置

配置存在 `%APPDATA%\ManmanDownloader\config.json`，删掉即恢复默认。

默认保存目录：`C:\Users\<用户名>\Downloads\满满去水印`，可在界面随时改。

## 依赖要求

- Windows 10 / 11 64 位
- Python 3.9+（源码运行）
- 抖音「浏览器兜底」通道需要本机装有 Chrome 或 Edge（绝大多数电脑都有）

## 常见问题

| 现象 | 原因 / 处理 |
|---|---|
| 小红书提示「链接缺少 xsec_token」 | 重新在 App 里「分享 → 复制链接」，不要手抄 note id |
| 提示「笔记不存在/已删除」 | 内容确实不可见（作者删除或仅自己可见） |
| 抖音解析失败 | 勾上「解析失败时用浏览器兜底」；仍不行说明本机访问 douyin.com 受阻 |
| 下载速度慢 | 抖音 CDN 波动大，点取消后重新开始会自动换备用线路 |
| 杀毒软件拦截 | PyInstaller 打包的 exe 常被误报，加白名单即可 |

## 免责声明

本工具仅供个人学习研究与备份自己有权访问的内容使用。请遵守各平台服务条款与相关法律法规，不要用于商业分发或侵犯他人权益。下载内容的版权归原作者所有。

## License

[MIT](LICENSE)
