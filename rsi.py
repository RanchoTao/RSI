# -*- coding: utf-8 -*-
"""RSI 统一面板。

用法（在本机运行）：
  python rsi.py                 打开桌面窗口（需要 pywebview；没有就退回浏览器）
  python rsi.py --browser       在浏览器里打开
  python rsi.py --export 面板.html   导出一份离线快照
数据只在本机读取，不上传；仓库里只有代码。
"""
import argparse, json, os, sys, threading, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 打包成可执行文件时：网页和默认配置在包内，本地配置放在可执行文件旁边
BUNDLE = Path(getattr(sys, "_MEIPASS", HERE))
APPDIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else HERE
sys.path.insert(0, str(HERE))
from rsi.collect import collect  # noqa: E402


def load_config():
    cfg = json.loads((BUNDLE / "config.json").read_text(encoding="utf-8"))
    local = APPDIR / "config.local.json"
    if local.exists():
        cfg.update(json.loads(local.read_text(encoding="utf-8")))
    cfg["root"] = os.environ.get("RSI_ROOT", cfg["root"])
    return cfg


def state(cfg):
    return collect(cfg["root"], systems=set(cfg.get("systems", [])))


def page():
    return (BUNDLE / "web" / "index.html").read_text(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="RSI 统一面板")
    ap.add_argument("--port", type=int, default=0, help="默认自动选空闲端口")
    ap.add_argument("--export", metavar="文件")
    ap.add_argument("--browser", action="store_true", help="用浏览器打开，不开桌面窗口")
    a = ap.parse_args()
    cfg = load_config()

    if a.export:
        data = json.dumps(state(cfg), ensure_ascii=False)
        html = page().replace("/*__RSI_DATA__*/null", data)
        Path(a.export).write_text(html, encoding="utf-8")
        print("已导出：", a.export)
        return

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/api/state"):
                body = json.dumps(state(cfg), ensure_ascii=False).encode("utf-8")
                ctype = "application/json; charset=utf-8"
            elif self.path in ("/", "/index.html"):
                body, ctype = page().encode("utf-8"), "text/html; charset=utf-8"
            else:
                self.send_error(404); return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)  # 只监听本机
    url = f"http://127.0.0.1:{srv.server_address[1]}"

    webview = None
    if not a.browser:
        try:
            import webview  # pywebview：用系统自带的网页内核开一个原生窗口
        except ImportError:
            webview = None

    if webview:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        webview.create_window("RSI · Rancho System I", url, width=1320, height=880,
                              min_size=(720, 520), background_color="#17181b")
        webview.start()          # 关闭窗口即退出
        srv.shutdown()
        return

    print("RSI 面板：", url, "（Ctrl+C 退出）")
    webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
