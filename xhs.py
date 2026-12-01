# -*- coding: utf-8 -*-
"""
小红书去水印下载引擎 (Xiaohongshu / RedNote)

原理:
  1) 分享链接 / 文本 -> 提取 note_id + xsec_token
  2) 用移动端 UA 打开 https://www.xiaohongshu.com/explore/<id>?xsec_token=...
     服务端会把整条笔记渲染进 window.__INITIAL_STATE__ (不需要登录、不需要签名)
  3) 图文: imageList[i].fileId -> https://ci.xiaohongshu.com/<fileId>  (原始分辨率、无水印、无压缩)
  4) 视频: video.consumer.originVideoKey -> https://sns-video-bd.xhscdn.com/<key> (原始码流，无水印)
     失败再退回 video.media.stream[h264/h265].masterUrl
"""
import json
import re
from typing import List, Optional, Tuple

import httpx

import core
from core import Media, UA_MOBILE, UA_DESKTOP, new_client

UA_XHS_MOBILE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)

_NOTE_ID_RE = re.compile(r"/(?:explore|discovery/item|item)/([0-9a-f]{24})")
_TOKEN_RE = re.compile(r"[?&]xsec_token=([A-Za-z0-9_\-=%]+)")
_INIT_RE = re.compile(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*</script>", re.S)


def is_xhs_url(url: str) -> bool:
    u = (url or "").lower()
    return any(d in u for d in ("xiaohongshu.com", "xhslink.com", "rednote.com"))


def parse_target(text: str) -> Tuple[Optional[str], str]:
    """返回 (note_id, xsec_token)"""
    text = text or ""
    m = _NOTE_ID_RE.search(text)
    nid = m.group(1) if m else None
    tok = ""
    mt = _TOKEN_RE.search(text)
    if mt:
        tok = mt.group(1)
    return nid, tok


def resolve_short_link(url: str, log=None) -> str:
    """xhslink.com 短链 -> 完整链接(带 xsec_token)"""
    if "xhslink.com" not in url:
        return url
    try:
        with httpx.Client(timeout=20, trust_env=False, follow_redirects=True) as c:
            r = c.get(url, headers={"User-Agent": UA_XHS_MOBILE})
            final = str(r.url)
            if log:
                log("短链解析: %s" % final[:110])
            return final
    except Exception as e:
        if log:
            log("短链解析失败: %s" % str(e)[:80])
        return url


def _state_from_html(html: str) -> Optional[dict]:
    m = _INIT_RE.search(html)
    if not m:
        return None
    raw = m.group(1)
    # 页面里存在裸 undefined，替换成 null 再解析
    raw = re.sub(r'(?<=[:,\[])undefined', 'null', raw)
    try:
        return json.loads(raw)
    except Exception:
        return None


def _note_from_state(st: dict) -> Optional[dict]:
    if not st:
        return None
    nd = ((st.get("noteData") or {}).get("data") or {}).get("noteData") or {}
    if nd.get("noteId"):
        return nd
    # 少数页面把笔记放在 note.noteDetailMap
    ndm = (st.get("note") or {}).get("noteDetailMap") or {}
    for k, v in ndm.items():
        n = (v or {}).get("note") or {}
        if n.get("noteId"):
            return n
    return None


def fetch_note_raw(note_id: str, token: str, log=None) -> Optional[dict]:
    """抓取笔记 JSON(来自服务端渲染的 __INITIAL_STATE__)"""
    paths = ["explore", "discovery/item"]
    urls = []
    for p in paths:
        u = "https://www.xiaohongshu.com/%s/%s" % (p, note_id)
        if token:
            u += "?xsec_token=%s&xsec_source=pc_share" % token
        urls.append(u)
    if token:
        urls.insert(0, "https://www.rednote.com/explore/%s?xsec_token=%s&xsec_source=pc_feed" % (note_id, token))

    with new_client(25.0) as c:
        for u in urls:
            try:
                r = c.get(u, headers={"User-Agent": UA_XHS_MOBILE,
                                      "Accept-Language": "zh-CN,zh;q=0.9",
                                      "Referer": "https://www.xiaohongshu.com/"})
            except Exception as e:
                if log:
                    log("请求失败: %s" % str(e)[:70])
                continue
            note = _note_from_state(_state_from_html(r.text))
            if note:
                if log:
                    log("笔记解析成功 (%s)" % ("video" if (note.get("video") or {}).get("media") else "image"))
                return note
            if log:
                log("该入口无数据 (HTTP %s)" % r.status_code)
    return None


def _img_original(file_id: str) -> List[str]:
    """fileId -> 原图候选(按优先级)"""
    if not file_id:
        return []
    fid = file_id.lstrip("/")
    return [
        "https://ci.xiaohongshu.com/%s" % fid,
        "https://sns-img-bd.xhscdn.com/%s" % fid,
        "https://sns-img-qc.xhscdn.com/%s" % fid,
    ]


def _video_sources(note: dict) -> List[str]:
    """视频直链候选: 先原始码流，再各清晰度"""
    v = note.get("video") or {}
    urls: List[str] = []

    # 1) 原始码流(无水印、最高画质)
    key = ((v.get("consumer") or {}).get("originVideoKey") or "").lstrip("/")
    if key:
        urls += [
            "https://sns-video-bd.xhscdn.com/%s" % key,
            "https://sns-video-hw.xhscdn.com/%s" % key,
        ]

    # 2) 各清晰度 stream(masterUrl + backupUrls)
    stream = (v.get("media") or {}).get("stream") or {}
    order = ["h264", "h265", "av1", "h266"]
    codecs = [k for k in order if k in stream] + [k for k in stream if k not in order]
    for codec in codecs:
        variants = stream.get(codec) or []
        variants = sorted(variants, key=lambda a: (0 if a.get("qualityType") == "HD" else 1,
                                                   -(a.get("size") or 0)))
        for a in variants:
            if a.get("masterUrl"):
                urls.append(a["masterUrl"])
            urls += (a.get("backupUrls") or [])
    return core._dedup(urls)


def _cover(note: dict) -> List[str]:
    v = note.get("video") or {}
    out = []
    im = (v.get("image") or {})
    if isinstance(im, dict):
        out += (im.get("firstFrameFileid") and _img_original(im["firstFrameFileid"]) or [])
        th = im.get("thumbnailFileid")
        if th:
            out += _img_original(th)
    for i in (note.get("imageList") or [])[:1]:
        out += _img_original(i.get("fileId") or "")
    return core._dedup(out)


def note_to_media(note: dict) -> Media:
    is_video = bool(((note.get("video") or {}).get("media")) or ((note.get("video") or {}).get("consumer")))
    video_urls: List[str] = []
    image_urls: List[str] = []
    groups: List[List[str]] = []

    if is_video:
        video_urls = _video_sources(note)
    else:
        for i in (note.get("imageList") or []):
            cands = _img_original(i.get("fileId") or "")
            if cands:
                groups.append(cands)
                image_urls.append(cands[0])

    user = note.get("user") or {}
    return Media(
        aweme_id=str(note.get("noteId") or ""),
        desc=(note.get("desc") or note.get("title") or "").strip(),
        author=user.get("nickName") or user.get("nickname") or "",
        create_time=int((note.get("time") or 0) // 1000),
        video_urls=video_urls,
        image_urls=image_urls,
        cover_urls=_cover(note),
        music_urls=[],
        image_groups=groups,
        referer="https://www.xiaohongshu.com/",
        source="xiaohongshu",
        raw=note,
    )


def resolve_one(text: str, conf: dict, log=None) -> Media:
    url = core.extract_url(text) or text.strip()
    url = resolve_short_link(url, log)
    nid, token = parse_target(url)
    if not nid:
        nid, token = parse_target(text)
    if not nid:
        raise RuntimeError("没识别出小红书笔记ID，请粘贴完整分享链接（带 xsec_token）")
    if log:
        log("笔记ID: %s   token: %s" % (nid, "有" if token else "无(可能失败)"))
    note = fetch_note_raw(nid, token, log)
    if not note:
        raise RuntimeError("解析失败: 笔记不存在/已删除，或链接缺少 xsec_token（请用 App 里『分享 → 复制链接』得到的新链接）")
    media = note_to_media(note)
    if not media.video_urls and not media.image_urls:
        raise RuntimeError("解析到笔记但没找到媒体地址")
    return media


def note_link(note_id: str) -> str:
    return "https://www.xiaohongshu.com/explore/%s" % note_id
