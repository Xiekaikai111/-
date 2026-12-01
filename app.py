# -*- coding: utf-8 -*-
"""
抖音去水印下载器 - 图形界面
"""
import os
import queue
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

APP_TITLE = "满满去水印  v1.1"
APP_NAME = core.APP_NAME
POLL_MS = 120


def enable_dpi():
    if os.name != "nt":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        enable_dpi()
        self.title(APP_TITLE)
        self.geometry("880x680")
        self.minsize(760, 600)

        self.q = queue.Queue()
        self.worker = None
        self.cancel_flag = threading.Event()
        self.conf = core.load_conf()
        self.last_dir = self.conf["save_dir"]
        try:
            self.iconbitmap(default=os.path.join(core.BASE_DIR, "app.ico"))
        except Exception:
            pass

        self._build_ui()
        self.after(POLL_MS, self._pump)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------ UI
    def _build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except Exception:
            pass

        pad = 10
        head = ttk.Frame(self, padding=(pad, pad, pad, 4))
        head.pack(fill="x")
        ttk.Label(head, text="粘贴抖音 / 小红书分享文本或链接（一行一个，可批量）",
                  font=("Microsoft YaHei UI", 10, "bold")).pack(anchor="w")

        box = ttk.Frame(self, padding=(pad, 0, pad, 0))
        box.pack(fill="both", expand=False)
        self.txt = tk.Text(box, height=5, wrap="word", font=("Microsoft YaHei UI", 10),
                           relief="solid", bd=1, undo=True)
        self.txt.pack(fill="both", expand=True)
        self.txt.insert("1.0", "")
        self.txt.bind("<Control-Return>", lambda e: self.start_download())

        hint = ttk.Frame(self, padding=(pad, 2, pad, 0))
        hint.pack(fill="x")
        ttk.Label(hint, text="提示：App/网页里点「分享 → 复制链接」，整段粘贴进来即可（小红书需带 xsec_token 的完整链接）；Ctrl+Enter 开始下载。",
                  foreground="#666").pack(anchor="w")

        # --- 选项区
        opt = ttk.LabelFrame(self, text="选项", padding=(pad, 6))
        opt.pack(fill="x", padx=pad, pady=(8, 4))

        row1 = ttk.Frame(opt)
        row1.pack(fill="x")
        self.v_cover = tk.BooleanVar(value=self.conf.get("save_cover", True))
        self.v_music = tk.BooleanVar(value=self.conf.get("save_music", False))
        self.v_desc = tk.BooleanVar(value=self.conf.get("save_desc", True))
        self.v_browser = tk.BooleanVar(value=self.conf.get("use_browser_fallback", True))
        ttk.Checkbutton(row1, text="保存封面", variable=self.v_cover).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row1, text="保存原声", variable=self.v_music).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row1, text="保存文案", variable=self.v_desc).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row1, text="解析失败时用浏览器兜底(更慢更稳)",
                        variable=self.v_browser).pack(side="left")

        row2 = ttk.Frame(opt)
        row2.pack(fill="x", pady=(8, 0))
        ttk.Label(row2, text="保存到：").pack(side="left")
        self.v_dir = tk.StringVar(value=self.conf["save_dir"])
        ttk.Entry(row2, textvariable=self.v_dir).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(row2, text="浏览…", width=8, command=self.pick_dir).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="打开文件夹", width=10, command=self.open_dir).pack(side="left")

        # --- 主页批量
        home = ttk.LabelFrame(self, text="抖音主页批量下载（可选）", padding=(pad, 6))
        home.pack(fill="x", padx=pad, pady=(0, 4))
        hrow = ttk.Frame(home)
        hrow.pack(fill="x")
        ttk.Label(hrow, text="用户主页链接：").pack(side="left")
        self.v_home = tk.StringVar()
        ttk.Entry(hrow, textvariable=self.v_home).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Label(hrow, text="最多").pack(side="left")
        self.v_limit = tk.StringVar(value=str(self.conf.get("max_homepage", 20)))
        ttk.Spinbox(hrow, from_=1, to=200, width=5, textvariable=self.v_limit).pack(side="left", padx=(4, 6))
        ttk.Label(hrow, text="个").pack(side="left")
        ttk.Button(hrow, text="抓取并下载", width=12, command=self.start_homepage).pack(side="left", padx=(8, 0))

        # --- 按钮 + 进度
        bar = ttk.Frame(self, padding=(pad, 2, pad, 0))
        bar.pack(fill="x")
        self.btn_run = ttk.Button(bar, text="▶ 开始下载", width=14, command=self.start_download)
        self.btn_run.pack(side="left")
        self.btn_cancel = ttk.Button(bar, text="■ 取消", width=10, command=self.cancel, state="disabled")
        self.btn_cancel.pack(side="left", padx=(8, 0))
        self.btn_clear = ttk.Button(bar, text="清空日志", width=10, command=self.clear_log)
        self.btn_clear.pack(side="left", padx=(8, 0))
        self.v_status = tk.StringVar(value="就绪")
        ttk.Label(bar, textvariable=self.v_status, foreground="#0a6").pack(side="right")

        self.pb = ttk.Progressbar(self, mode="determinate", maximum=100)
        self.pb.pack(fill="x", padx=pad, pady=(6, 4))

        # --- 日志
        logf = ttk.LabelFrame(self, text="日志", padding=(6, 4))
        logf.pack(fill="both", expand=True, padx=pad, pady=(0, pad))
        self.log = tk.Text(logf, height=10, wrap="word", font=("Consolas", 9),
                           bg="#111417", fg="#d7e2ea", insertbackground="#d7e2ea",
                           relief="flat", bd=0)
        vs = ttk.Scrollbar(logf, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=vs.set)
        vs.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.log.tag_config("ok", foreground="#5ddc7a")
        self.log.tag_config("err", foreground="#ff6b6b")
        self.log.tag_config("warn", foreground="#ffcd5c")
        self.log.tag_config("dim", foreground="#8a97a3")

    # ------------------------------------------------------------ 工具
    def logline(self, text, tag=None):
        ts = time.strftime("%H:%M:%S")
        text = (text or "").strip() or "…"
        self.log.insert("end", "[%s] %s\n" % (ts, text), tag or ())
        self.log.see("end")

    def clear_log(self):
        self.log.delete("1.0", "end")

    def pick_dir(self):
        d = filedialog.askdirectory(initialdir=self.v_dir.get() or self.last_dir)
        if d:
            self.v_dir.set(d)
            self.last_dir = d

    def open_dir(self):
        d = self.v_dir.get()
        os.makedirs(d, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(d)  # noqa
            else:
                subprocess.Popen(["xdg-open", d])
        except Exception as e:
            messagebox.showerror("打不开", str(e))

    def _collect_conf(self):
        conf = core.load_conf()
        conf["save_dir"] = self.v_dir.get().strip() or core.DEFAULT_CONF["save_dir"]
        conf["save_cover"] = bool(self.v_cover.get())
        conf["save_music"] = bool(self.v_music.get())
        conf["save_desc"] = bool(self.v_desc.get())
        conf["use_browser_fallback"] = bool(self.v_browser.get())
        try:
            conf["max_homepage"] = max(1, int(self.v_limit.get()))
        except Exception:
            conf["max_homepage"] = 20
        os.makedirs(conf["save_dir"], exist_ok=True)
        core.save_conf(conf)
        return conf

    def _busy(self, busy):
        self.btn_run.configure(state="disabled" if busy else "normal")
        self.btn_cancel.configure(state="normal" if busy else "disabled")
        self.v_status.set("处理中…" if busy else "就绪")

    def _pump(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "log":
                    self.logline(payload[0], payload[1] if len(payload) > 1 else None)
                elif kind == "prog":
                    done, total = payload
                    if total > 0:
                        self.pb.configure(mode="determinate", maximum=100,
                                          value=min(100, done * 100.0 / total))
                        self.v_status.set("%.1f / %.1f MB" % (done / 1048576.0, total / 1048576.0))
                    else:
                        self.pb.configure(mode="indeterminate")
                        self.pb.start(60)
                        self.v_status.set("%.1f MB" % (done / 1048576.0))
                elif kind == "prog_end":
                    try:
                        self.pb.stop()
                    except Exception:
                        pass
                    self.pb.configure(mode="determinate", value=0)
                elif kind == "done":
                    self._busy(False)
                    self.q.put(("log", ("全部完成 ✔", "ok")))
                elif kind == "error":
                    self._busy(False)
                    self.q.put(("log", ("出错：%s" % payload, "err")))
                elif kind == "status":
                    self.v_status.set(payload)
        except queue.Empty:
            pass
        self.after(POLL_MS, self._pump)

    # ------------------------------------------------------------ 任务
    def _run_in_thread(self, fn):
        if self.worker and self.worker.is_alive():
            messagebox.showinfo("稍等", "已有任务在进行中。")
            return
        self.cancel_flag.clear()
        self._busy(True)
        self.worker = threading.Thread(target=fn, daemon=True)
        self.worker.start()

    def start_download(self):
        raw = self.txt.get("1.0", "end").strip()
        if not raw:
            messagebox.showwarning("没内容", "先把抖音分享文本或链接粘进来。")
            return
        conf = self._collect_conf()

        def job():
            try:
                lines = [l for l in re.split(r"[\r\n]+", raw) if l.strip()]
                targets = []
                for l in lines:
                    u = core.extract_url(l)
                    targets.append(u or l.strip())
                # 一行里多个链接也允许
                flat = []
                for t in targets:
                    flat.extend(core._URL_RE.findall(t) or [t])
                okc = failc = 0
                for idx, t in enumerate(flat, 1):
                    if self.cancel_flag.is_set():
                        self.q.put(("log", ("已取消", "warn")))
                        break
                    tag = "xhs" if any(d in t.lower() for d in ("xiaohongshu.com", "xhslink.com", "rednote.com")) else "dy"
                    self.q.put(("log", ("(%d/%d) [%s] 解析 %s" % (idx, len(flat), tag, t[:88]), "dim")))
                    try:
                        m = core.resolve_any(t, conf, lambda s: self.q.put(("log", (s, "dim"))))
                        self.q.put(("log", ("  ↳ %s | %s | 视频%d 图%d"
                                            % (m.aweme_id, m.author, len(m.video_urls),
                                               len(m.image_groups) or len(m.image_urls)), "dim")))
                        files = core.save_media(
                            m, conf,
                            log=lambda s: self.q.put(("log", (s, "dim"))),
                            progress=lambda n, d, tt: self.q.put(("prog", (d, tt))),
                            stop_flag=self.cancel_flag.is_set)
                        self.q.put(("prog_end", None))
                        for f in files:
                            self.q.put(("log", ("  ✓ %s  (%.1f MB)"
                                                % (os.path.basename(f), os.path.getsize(f) / 1048576.0), "ok")))
                        okc += 1
                    except Exception as e:
                        failc += 1
                        self.q.put(("log", ("  ✗ 失败：%s" % e, "err")))
                self.q.put(("log", ("结束：成功 %d，失败 %d" % (okc, failc),
                                    "ok" if failc == 0 else "warn")))
            except Exception as e:
                self.q.put(("error", str(e)))
                return
            self.q.put(("prog_end", None))
            self.q.put(("done", None))

        self._run_in_thread(job)

    def start_homepage(self):
        url = self.v_home.get().strip()
        if not url:
            messagebox.showwarning("没内容", "填一个用户主页链接，例如 https://www.douyin.com/user/MS4wLjABAAAA...")
            return
        conf = self._collect_conf()
        limit = conf["max_homepage"]

        def job():
            try:
                sec = core.sec_uid_from_url(url)
                if not sec:
                    u = core.extract_url(url) or url
                    with core.new_client(20.0) as c:
                        u = core.follow_short_link(c, u, lambda s: self.q.put(("log", (s, "dim"))))
                    sec = core.sec_uid_from_url(u)
                if not sec:
                    raise RuntimeError("没识别出主页 sec_uid")
                self.q.put(("log", ("主页 sec_uid: %s" % sec, "dim")))
                medias = core.fetch_user_posts(sec, limit, lambda s: self.q.put(("log", (s, "dim"))))
                if not medias:
                    raise RuntimeError("没抓到作品（可能主页私密/需要登录）")
                okc = failc = 0
                for i, m in enumerate(medias, 1):
                    if self.cancel_flag.is_set():
                        self.q.put(("log", ("已取消", "warn")))
                        break
                    self.q.put(("log", ("(%d/%d) %s" % (i, len(medias), m.desc[:50] or m.aweme_id))))
                    try:
                        files = core.save_media(
                            m, conf,
                            log=lambda s: self.q.put(("log", (s, "dim"))),
                            progress=lambda n, d, tt: self.q.put(("prog", (d, tt))),
                            stop_flag=self.cancel_flag.is_set)
                        self.q.put(("prog_end", None))
                        for f in files:
                            self.q.put(("log", ("  ✓ %s (%.1f MB)"
                                                % (os.path.basename(f), os.path.getsize(f) / 1048576.0), "ok")))
                        okc += 1
                    except Exception as e:
                        failc += 1
                        self.q.put(("log", ("  ✗ %s" % e, "err")))
                self.q.put(("log", ("结束：成功 %d，失败 %d" % (okc, failc),
                                    "ok" if failc == 0 else "warn")))
            except Exception as e:
                self.q.put(("error", str(e)))
                return
            self.q.put(("prog_end", None))
            self.q.put(("done", None))

        self._run_in_thread(job)

    def cancel(self):
        self.cancel_flag.set()
        self.q.put(("log", ("正在取消…", "warn")))

    def _on_close(self):
        if self.worker and self.worker.is_alive():
            if not messagebox.askyesno("退出", "任务还在跑，确定退出？"):
                return
        self.destroy()


def _selftest(argv):
    """隐藏自检: exe --selftest [url] [outdir]，结果写到 outdir/selftest.log"""
    import traceback
    url = ""
    outdir = ""
    for a in argv:
        if a.startswith("http"):
            url = a
        elif os.path.isabs(a) or (len(a) > 2 and a[1] == ":"):
            outdir = a
    outdir = outdir or os.path.join(core.DATA_DIR)
    os.makedirs(outdir, exist_ok=True)
    logpath = os.path.join(outdir, "selftest.log")
    lines = []

    def put(s):
        lines.append(str(s))
        try:
            with open(logpath, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
        except Exception:
            pass

    put("frozen=%s" % getattr(sys, "frozen", False))
    put("BASE_DIR=%s" % core.BASE_DIR)
    put("DATA_DIR=%s" % core.DATA_DIR)
    put("save_dir=%s" % core.DEFAULT_CONF["save_dir"])
    put("browser=%s" % _has_browser())
    try:
        import httpx
        put("httpx=%s" % httpx.__version__)
    except Exception as e:
        put("httpx FAIL %s" % e)
    try:
        import playwright
        put("playwright=%s" % playwright.__file__)
    except Exception as e:
        put("playwright FAIL %s" % e)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = core._launch(p)
            v = b.version
            b.close()
        put("browser_launch=OK %s" % v)
    except Exception as e:
        put("browser_launch=FAIL %s" % traceback.format_exc()[-500:])
    if url:
        try:
            conf = core.load_conf()
            m = core.resolve_any(url, conf, lambda s: put("[L] " + s))
            put("resolved=%s author=%s v=%d img=%d" % (m.aweme_id, m.author,
                                                       len(m.video_urls), len(m.image_groups) or len(m.image_urls)))
        except Exception as e:
            put("resolve FAIL %s" % e)
            put(traceback.format_exc()[-800:])
    put("DONE")


def main():
    if "--selftest" in sys.argv:
        _selftest(sys.argv[1:])
        return
    app = App()
    app.logline("%s 已就绪（支持抖音 / 小红书）。" % APP_NAME, "ok")
    app.logline("保存目录：%s" % app.v_dir.get(), "dim")
    app.logline("用法：粘贴分享文本 → 开始下载。批量就一行一个，两个平台可混着粘。", "dim")
    if not _has_browser():
        app.logline("提示：没检测到 Chrome/Edge，抖音「浏览器兜底」通道将不可用。", "warn")
    app.mainloop()


def _has_browser() -> bool:
    """粗查本机是否有 Chrome / Edge (浏览器兜底通道需要)"""
    if os.name != "nt":
        return True
    import glob
    pats = [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                     r"Google\Chrome\Application\chrome.exe"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                     r"Google\Chrome\Application\chrome.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                     r"Microsoft\Edge\Application\msedge.exe"),
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                     r"Microsoft\Edge\Application\msedge.exe"),
    ]
    return any(os.path.exists(p) for p in pats)


if __name__ == "__main__":
    main()
