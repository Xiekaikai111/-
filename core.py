# -*- coding: utf-8 -*-
"""
抖音去水印下载核心引擎 (Douyin watermark-free download engine)

链路:
  1) 分享文本/链接 -> 解析 aweme_id (短链 v.douyin.com 自动跟随跳转)
  2) 快通道: iesdouyin 分享页 _ROUTER_DATA (带 ttwid), 秒级拿到无水印直链
  3) 慢通道: 无头 Chrome (Playwright) 打开 douyin.com 详情页, 拦截 aweme/detail 接口
  4) 主页批量: Playwright 打开用户主页, 滚动加载, 拦截 aweme/post 列表
  5) playwm -> play 转无水印; 图文作品抓 images; 附带封面/原声
"""
import json
import os
import re
import shutil
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

import httpx

UA_DESKTOP = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
UA_MOBILE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)

def _app_dir() -> str:
    """程序所在目录(源码运行时是脚本目录, 打包后是 exe 目录)"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _user_data_dir() -> str:
    """配置等可写目录: %APPDATA%\ManmanDownloader"""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "ManmanDownloader")
    try:
        os.makedirs(d, exist_ok=True)
        return d
    except Exception:
        return _app_dir()


APP_NAME = "满满去水印"


def _default_save_dir() -> str:
    """默认保存目录: 优先用户「下载」文件夹"""
    home = os.path.expanduser("~")
    for name in ("Downloads", "下载"):
        p = os.path.join(home, name)
        if os.path.isdir(p):
            return os.path.join(p, APP_NAME)
    return os.path.join(home, APP_NAME)


BASE_DIR = _app_dir()
DATA_DIR = _user_data_dir()
CONF_PATH = os.path.join(DATA_DIR, "config.json")

DEFAULT_CONF = {
    "save_dir": _default_save_dir(),
    "save_cover": True,
    "save_music": False,
    "save_desc": True,
    "naming": "{date}_{desc}",
    "use_browser_fallback": True,
    "max_homepage": 20,
}


def load_conf() -> dict:
    conf = dict(DEFAULT_CONF)
    # 兼容: 老版本把 config.json 放在程序目录
    for p in (CONF_PATH, os.path.join(BASE_DIR, "config.json")):
        try:
            with open(p, "r", encoding="utf-8") as f:
                conf.update(json.load(f) or {})
            break
        except Exception:
            continue
    try:
        os.makedirs(conf["save_dir"], exist_ok=True)
    except Exception:
        conf["save_dir"] = _default_save_dir()
        os.makedirs(conf["save_dir"], exist_ok=True)
    return conf


def save_conf(conf: dict) -> None:
    try:
        with open(CONF_PATH, "w", encoding="utf-8") as f:
            json.dump(conf, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------- URL 解析
_URL_RE = re.compile(r"https?://[^\s\u4e00-\u9fff\"'<>，。！？、）】]+")


def extract_url(text: str) -> Optional[str]:
    """从分享文本里抠出第一条链接"""
    if not text:
        return None
    text = text.strip()
    m = _URL_RE.search(text)
    if m:
        return m.group(0)
    # 纯域名兜底
    m = re.search(r"(?:v\.douyin\.com|www\.douyin\.com|www\.iesdouyin\.com)/\S+", text)
    if m:
        return "https://" + m.group(0).lstrip("/")
    return None


def aweme_id_from_url(url: str) -> Optional[str]:
    m = re.search(r"/(?:video|note|slides|share/video|share/note|share/slides)/(\d{15,})", url)
    if m:
        return m.group(1)
    m = re.search(r"[?&](?:modal_id|aweme_id|item_ids)=(\d{15,})", url)
    return m.group(1) if m else None


def sec_uid_from_url(url: str) -> Optional[str]:
    m = re.search(r"/user/([A-Za-z0-9_\-]+)", url)
    return m.group(1) if m else None


def new_client(timeout: float = 30.0) -> httpx.Client:
    # trust_env=False: 忽略系统代理 (抖音域名通常直连, 走代理反而更慢/被拦)
    return httpx.Client(timeout=timeout, trust_env=False, follow_redirects=True,
                        headers={"User-Agent": UA_MOBILE, "Accept-Language": "zh-CN,zh;q=0.9"})


def follow_short_link(c: httpx.Client, url: str, log=None) -> str:
    """短链 -> 最终地址"""
    if "v.douyin.com" not in url and "/t/" not in url:
        return url
    try:
        r = c.get(url, headers={"User-Agent": UA_MOBILE})
        final = str(r.url)
        if log:
            log("短链解析: %s" % final[:110])
        return final
    except Exception as e:
        if log:
            log("短链解析失败: %s" % e)
        return url


def get_ttwid(c: httpx.Client) -> str:
    try:
        c.post(
            "https://ttwid.bytedance.com/ttwid/union/register/",
            headers={"Content-Type": "application/json", "User-Agent": UA_DESKTOP},
            content=json.dumps({
                "region": "cn", "aid": 1768, "needFid": False,
                "service": "www.ixigua.com",
                "migrate_info": {"ticket": "", "source": "node"},
                "cbUrlProtocol": "https", "union": True,
            }),
        )
        return c.cookies.get("ttwid") or ""
    except Exception:
        return ""


# ---------------------------------------------------------------- 数据模型
@dataclass
class Media:
    aweme_id: str
    desc: str = ""
    author: str = ""
    create_time: int = 0
    video_urls: List[str] = field(default_factory=list)   # 无水印直链候选
    image_urls: List[str] = field(default_factory=list)   # 图集
    cover_urls: List[str] = field(default_factory=list)
    music_urls: List[str] = field(default_factory=list)
    image_groups: List[List[str]] = field(default_factory=list)  # 每张图的候选直链(按优先级)
    referer: str = "https://www.douyin.com/"
    source: str = "douyin"
    raw: dict = field(default_factory=dict)

    @property
    def is_image(self) -> bool:
        return bool(self.image_urls) and not self.video_urls


def _dedup(urls: List[str]) -> List[str]:
    out, seen = [], set()
    for u in urls:
        if not u or not isinstance(u, str):
            continue
        if u in seen:
            continue
        seen.add(u)
        out.append(u)
    return out


def _nowm(url: str) -> str:
    """playwm(带水印) -> play(无水印)"""
    return url.replace("/playwm/", "/play/").replace("playwm", "play")


def media_from_share_item(it: dict) -> Media:
    v = it.get("video") or {}
    play = ((v.get("play_addr") or {}).get("url_list") or [])
    play_h264 = ((v.get("play_addr_h264") or {}).get("url_list") or [])
    bitrate = []
    for br in (v.get("bit_rate") or []):
        bitrate += ((br.get("play_addr") or {}).get("url_list") or [])
    imgs = []
    for im in (it.get("images") or []):
        imgs += (im.get("url_list") or [])
    cover = ((v.get("cover") or {}).get("url_list") or []) + \
            ((v.get("origin_cover") or {}).get("url_list") or []) + \
            ((v.get("dynamic_cover") or {}).get("url_list") or [])
    music = ((it.get("music") or {}).get("play_url") or {}).get("url_list") or []
    author = (it.get("author") or {}).get("nickname") or ""
    return Media(
        aweme_id=str(it.get("aweme_id") or ""),
        desc=(it.get("desc") or "").strip(),
        author=author,
        create_time=int(it.get("create_time") or 0),
        video_urls=_dedup([_nowm(u) for u in (bitrate + play_h264 + play)]),
        image_urls=_dedup([_nowm(u) for u in imgs]),
        cover_urls=_dedup(cover),
        music_urls=_dedup(music),
        raw=it,
    )


def media_from_detail(d: dict) -> Media:
    """从 aweme/v1/web/aweme/detail 的 aweme_detail 结构提取"""
    v = d.get("video") or {}
    play = ((v.get("play_addr") or {}).get("url_list") or [])
    play_h264 = ((v.get("play_addr_h264") or {}).get("url_list") or [])
    dl = ((v.get("download_addr") or {}).get("url_list") or [])
    bitrate = []
    for br in (v.get("bit_rate") or []):
        bitrate += ((br.get("play_addr") or {}).get("url_list") or [])
    imgs = []
    for im in (d.get("images") or []):
        imgs += (im.get("url_list") or [])
    cover = ((v.get("cover") or {}).get("url_list") or []) + \
            ((v.get("origin_cover") or {}).get("url_list") or []) + \
            ((v.get("dynamic_cover") or {}).get("url_list") or [])
    music = ((d.get("music") or {}).get("play_url") or {}).get("url_list") or []
    author = (d.get("author") or {}).get("nickname") or ""
    return Media(
        aweme_id=str(d.get("aweme_id") or ""),
        desc=(d.get("desc") or "").strip(),
        author=author,
        create_time=int(d.get("create_time") or 0),
        video_urls=_dedup([_nowm(u) for u in (bitrate + play_h264 + play + dl)]),
        image_urls=_dedup([_nowm(u) for u in imgs]),
        cover_urls=_dedup(cover),
        music_urls=_dedup(music),
        raw=d,
    )


# ---------------------------------------------------------------- 快通道: 分享页
def fetch_by_share_page(url: str, aweme_id: str, log=None) -> Optional[Media]:
    with new_client(20.0) as c:
        ttwid = get_ttwid(c)
        kind = "note" if "/note/" in url else "video"
        for k in ([kind] if kind == "note" else ["video", "note", "slides"]):
            page_url = "https://www.iesdouyin.com/share/%s/%s/" % (k, aweme_id)
            try:
                r = c.get(page_url, headers={"User-Agent": UA_MOBILE, "Cookie": "ttwid=%s" % ttwid})
            except Exception as e:
                if log:
                    log("分享页请求失败: %s" % e)
                continue
            m = re.search(r"_ROUTER_DATA\s*=\s*(\{.*?\})</script>", r.text, re.S)
            if not m:
                continue
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue
            for key, page in (data.get("loaderData") or {}).items():
                if not isinstance(page, dict):
                    continue
                vir = page.get("videoInfoRes") or {}
                items = vir.get("item_list") or []
                if items:
                    media = media_from_share_item(items[0])
                    if media.video_urls or media.image_urls:
                        if log:
                            log("分享页解析成功 (%s)" % k)
                        return media
                for fl in (vir.get("filter_list") or []):
                    if log:
                        log("分享页提示: %s %s" % (fl.get("filter_reason"), fl.get("notice") or ""))
    return None


# ---------------------------------------------------------------- 慢通道: 浏览器
_BROWSER_LOCK = threading.Lock()


def _launch(pw):
    last = None
    for ch in ("chrome", "msedge", None):
        try:
            kw = {"headless": True, "args": ["--disable-blink-features=AutomationControlled",
                                             "--mute-audio", "--no-first-run"]}
            if ch:
                kw["channel"] = ch
            return pw.chromium.launch(**kw)
        except Exception as e:
            last = e
    raise RuntimeError("无法启动浏览器(需要本机安装 Chrome 或 Edge): %s" % last)


def fetch_by_browser(aweme_id: str, log=None, headless: bool = True) -> Optional[Media]:
    from playwright.sync_api import sync_playwright
    holder: Dict[str, dict] = {}
    with _BROWSER_LOCK:
        with sync_playwright() as p:
            b = _launch(p) if headless else None
            if b is None:
                b = p.chromium.launch(channel="chrome", headless=False,
                                      args=["--disable-blink-features=AutomationControlled", "--mute-audio"])
            ctx = b.new_context(user_agent=UA_DESKTOP, viewport={"width": 1440, "height": 900}, locale="zh-CN")
            page = ctx.new_page()

            def on_resp(r):
                if "/aweme/v1/web/aweme/detail/" in r.url:
                    try:
                        j = r.json()
                        d = j.get("aweme_detail")
                        if d:
                            holder["d"] = d
                    except Exception:
                        pass

            page.on("response", on_resp)
            if log:
                log("启动浏览器解析 %s ..." % aweme_id)
            try:
                page.goto("https://www.douyin.com/video/%s" % aweme_id,
                          wait_until="domcontentloaded", timeout=45000)
            except Exception as e:
                if log:
                    log("页面加载异常: %s" % str(e)[:80])
            for _ in range(25):
                if "d" in holder:
                    break
                page.wait_for_timeout(600)
            d = holder.get("d")
            if d:
                media = media_from_detail(d)
            else:
                media = _media_from_dom(page, aweme_id, log)
            b.close()
    return media


def _media_from_dom(page, aweme_id: str, log=None) -> Optional[Media]:
    """兜底: 从页面 DOM 里找 video 标签 src / 图片列表"""
    try:
        srcs = page.eval_on_selector_all(
            "video", "els => els.map(e => e.currentSrc || e.src || '').filter(Boolean)")
    except Exception:
        srcs = []
    imgs = []
    try:
        imgs = page.eval_on_selector_all(
            "img", "els => els.map(e => e.src || '').filter(s => s.includes('douyinpic') || s.includes('byteimg'))")
    except Exception:
        pass
    title = ""
    try:
        title = page.title()
    except Exception:
        pass
    if not srcs and not imgs:
        return None
    if log:
        log("DOM 兜底提取 (video=%d, img=%d)" % (len(srcs), len(imgs)))
    return Media(aweme_id=aweme_id, desc=title,
                 video_urls=_dedup([_nowm(u) for u in srcs]),
                 image_urls=_dedup(imgs))


# ---------------------------------------------------------------- 主页批量
def _parse_post_json(j: dict) -> List[dict]:
    out = []
    for a in (j.get("aweme_list") or []):
        if isinstance(a, dict) and a.get("aweme_id"):
            out.append(a)
    return out


def fetch_user_posts(sec_uid: str, limit: int = 20, log=None) -> List[Media]:
    """打开用户主页, 拦 aweme/post 接口拿作品列表; 接口没吐就用 DOM 上的作品链接兜底"""
    from playwright.sync_api import sync_playwright
    items: Dict[str, dict] = {}
    order: List[str] = []
    dom_ids: List[str] = []
    finished = {"flag": False}

    with _BROWSER_LOCK:
        with sync_playwright() as p:
            b = _launch(p)
            ctx = b.new_context(user_agent=UA_DESKTOP, viewport={"width": 1440, "height": 950},
                                locale="zh-CN", extra_http_headers={"Accept-Language": "zh-CN,zh;q=0.9"})
            page = ctx.new_page()

            def on_resp(r):
                if "/aweme/v1/web/aweme/post/" in r.url and r.status == 200:
                    try:
                        j = r.json()
                    except Exception:
                        try:
                            j = json.loads(r.body().decode("utf-8", "ignore"))
                        except Exception:
                            return
                    for a in _parse_post_json(j):
                        aid = str(a.get("aweme_id"))
                        if aid not in items:
                            items[aid] = a
                            order.append(aid)
                    if j.get("has_more") == 0:
                        finished["flag"] = True

            page.on("response", on_resp)
            url = "https://www.douyin.com/user/%s" % sec_uid
            if log:
                log("打开主页: %s" % url)
            ok_load = False
            for attempt in range(2):
                try:
                    page.goto(url, wait_until="commit", timeout=30000)
                    ok_load = True
                    break
                except Exception as e:
                    if log:
                        log("主页加载第%d次失败: %s" % (attempt + 1, str(e)[:70]))
                    page.wait_for_timeout(1500)
            if ok_load:
                try:
                    page.wait_for_load_state("domcontentloaded", timeout=20000)
                except Exception:
                    pass
            page.wait_for_timeout(3500)

            t0 = time.time()
            while len(items) < limit and not finished["flag"] and time.time() - t0 < 75:
                try:
                    page.mouse.wheel(0, 4000)
                except Exception:
                    pass
                page.wait_for_timeout(1600)
            # DOM 兜底: 页面上出现的作品链接
            try:
                hrefs = page.eval_on_selector_all(
                    "a[href*='/video/'], a[href*='/note/']",
                    "els => els.map(e => e.getAttribute('href') || '')")
                for h in hrefs:
                    m = re.search(r"/(?:video|note)/(\d{15,})", h)
                    if m and m.group(1) not in dom_ids:
                        dom_ids.append(m.group(1))
            except Exception:
                pass
            b.close()

    medias: List[Media] = [media_from_detail(items[a]) for a in order[:limit]]
    if len(medias) < limit and dom_ids:
        if log:
            log("接口只给到 %d 个, 用页面链接补齐…" % len(medias))
        have = {m.aweme_id for m in medias}
        for aid in dom_ids:
            if len(medias) >= limit:
                break
            if aid in have:
                continue
            try:
                m = fetch_by_browser(aid, log)
                if m and (m.video_urls or m.image_urls):
                    medias.append(m)
                    have.add(aid)
            except Exception:
                continue
    if log:
        log("主页共获取 %d 个作品" % len(medias))
    return medias


# ---------------------------------------------------------------- 下载
_BAD_CHARS = re.compile(r'[\\/:*?"<>|\r\n\t]+')


def safe_name(s: str, limit: int = 60) -> str:
    s = _BAD_CHARS.sub("_", (s or "").strip())
    s = re.sub(r"\s+", " ", s).strip(" ._")
    return (s[:limit] or "douyin").strip()


def build_basename(m: Media, naming: str) -> str:
    date = time.strftime("%Y%m%d", time.localtime(m.create_time or time.time()))
    desc = safe_name(re.sub(r"#\S+", "", m.desc).strip() or m.desc, 50)
    author = safe_name(m.author, 20)
    try:
        name = naming.format(date=date, desc=desc, id=m.aweme_id, author=author)
    except Exception:
        name = "%s_%s" % (date, desc)
    return safe_name(name, 90)


def download_file(url: str, path: str, referer: str = "https://www.douyin.com/",
                  progress: Optional[Callable[[int, int], None]] = None,
                  stop_flag: Optional[Callable[[], bool]] = None,
                  timeout: float = 60.0) -> int:
    headers = {"User-Agent": UA_DESKTOP, "Referer": referer}
    tmp = path + ".part"
    with httpx.Client(timeout=timeout, trust_env=False, follow_redirects=True) as c:
        with c.stream("GET", url, headers=headers) as r:
            if r.status_code not in (200, 206):
                raise RuntimeError("HTTP %s" % r.status_code)
            total = int(r.headers.get("content-length") or 0)
            done = 0
            with open(tmp, "wb") as f:
                for chunk in r.iter_bytes(1 << 16):
                    if stop_flag and stop_flag():
                        raise RuntimeError("已取消")
                    f.write(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done, total)
    if os.path.exists(path):
        os.remove(path)
    shutil.move(tmp, path)
    return done


def save_media(m: Media, conf: dict, log=None,
               progress: Optional[Callable[[str, int, int], None]] = None,
               stop_flag: Optional[Callable[[], bool]] = None) -> List[str]:
    """把一个作品落盘, 返回生成的文件列表"""
    ref = m.referer or "https://www.douyin.com/"
    base = build_basename(m, conf.get("naming") or "{date}_{desc}")
    out_dir = conf["save_dir"]
    os.makedirs(out_dir, exist_ok=True)
    saved: List[str] = []
    ok = False
    errs = []

    if m.is_image:
        groups = m.image_groups or [[u] for u in m.image_urls]
        for i, group in enumerate(groups):
            p = os.path.join(out_dir, "%s_%02d.jpg" % (base, i + 1))
            done = False
            for u in group:
                try:
                    download_file(u, p, referer=ref,
                                  progress=(lambda d, t: progress(os.path.basename(p), d, t)) if progress else None,
                                  stop_flag=stop_flag)
                    saved.append(p)
                    ok = True
                    done = True
                    break
                except Exception as e:
                    errs.append("图%d:%s" % (i + 1, str(e)[:60]))
                    if os.path.exists(p + ".part"):
                        try:
                            os.remove(p + ".part")
                        except Exception:
                            pass
            if not done and stop_flag and stop_flag():
                break
    else:
        p = os.path.join(out_dir, base + ".mp4")
        for u in m.video_urls[:4]:
            try:
                download_file(u, p, referer=ref,
                              progress=(lambda d, t: progress(os.path.basename(p), d, t)) if progress else None,
                              stop_flag=stop_flag)
                saved.append(p)
                ok = True
                break
            except Exception as e:
                errs.append(str(e))
                if os.path.exists(p + ".part"):
                    try:
                        os.remove(p + ".part")
                    except Exception:
                        pass

    if ok:
        want_cover = bool(conf.get("save_cover")) and bool(m.cover_urls)
        if want_cover and m.is_image:
            # 图集作品的封面通常就是第一张图, 避免重复存一份
            try:
                first = (m.image_urls or [""])[0]
                want_cover = not (first and m.cover_urls[0].split("?")[0].endswith(first.split("?")[0].rsplit("/", 1)[-1]))
            except Exception:
                want_cover = True
        if want_cover:
            try:
                p = os.path.join(out_dir, base + "_cover.jpg")
                download_file(m.cover_urls[0], p, referer=ref)
                saved.append(p)
            except Exception:
                pass
        if conf.get("save_music") and m.music_urls:
            try:
                p = os.path.join(out_dir, base + "_music.mp3")
                download_file(m.music_urls[0], p, referer=ref)
                saved.append(p)
            except Exception:
                pass
        if conf.get("save_desc") and m.desc:
            try:
                p = os.path.join(out_dir, base + ".txt")
                if m.source == "xiaohongshu":
                    link = "https://www.xiaohongshu.com/explore/%s" % m.aweme_id
                else:
                    link = "https://www.douyin.com/video/%s" % m.aweme_id
                with open(p, "w", encoding="utf-8") as f:
                    f.write("作者: %s\n作品ID: %s\n链接: %s\n\n%s\n"
                            % (m.author, m.aweme_id, link, m.desc))
                saved.append(p)
            except Exception:
                pass
    if not ok and errs:
        raise RuntimeError("; ".join(errs[:3]))
    return saved


# ---------------------------------------------------------------- 对外主流程
def resolve_any(text: str, conf: dict, log=None) -> Media:
    """按链接自动分发到抖音 / 小红书"""
    url = extract_url(text) or (text or "").strip()
    low = url.lower()
    if any(d in low for d in ("xiaohongshu.com", "xhslink.com", "rednote.com")):
        import xhs
        return xhs.resolve_one(text, conf, log)
    return resolve_one(text, conf, log)


def resolve_one(text: str, conf: dict, log=None) -> Media:
    """输入分享文本/链接, 返回可下载的 Media"""
    url = extract_url(text)
    if not url:
        raise RuntimeError("没找到链接, 请粘贴抖音分享文本或链接")
    with new_client(25.0) as c:
        url = follow_short_link(c, url, log)
    aid = aweme_id_from_url(url)
    if not aid:
        raise RuntimeError("无法从链接中识别作品ID: %s" % url[:100])
    if log:
        log("作品ID: %s" % aid)

    media = None
    try:
        media = fetch_by_share_page(url, aid, log)
    except Exception as e:
        if log:
            log("分享页通道异常: %s" % str(e)[:80])
    if (not media or not (media.video_urls or media.image_urls)) and conf.get("use_browser_fallback"):
        try:
            media = fetch_by_browser(aid, log)
        except Exception as e:
            if log:
                log("浏览器通道异常: %s" % str(e)[:120])
    if not media or not (media.video_urls or media.image_urls):
        raise RuntimeError("解析失败: 作品可能已删除/私密, 或本机网络无法访问抖音")
    return media
