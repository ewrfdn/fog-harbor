"""Private, read-only LAN preview of the static release. Nothing outside the game is served."""
from __future__ import annotations
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit
from pathlib import Path
import argparse, ipaddress, re, secrets, shutil, socket, sys, threading, webbrowser
from html import escape
sys.path.insert(0,str(Path(__file__).with_name('qr')))
from qrcodegen import QrCode

SITE=Path(__file__).resolve().parents[2]/'web'
TYPES={'.mp4':'video/mp4','.jpg':'image/jpeg','.webmanifest':'application/manifest+json; charset=utf-8','.png':'image/png','.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.otf':'font/otf','.ttf':'font/ttf','.bin':'application/octet-stream','.mp3':'audio/mpeg','.wav':'audio/wav','.svg':'image/svg+xml','.webp':'image/webp','.json':'application/json; charset=utf-8','.txt':'text/plain; charset=utf-8'}
FILES={f.relative_to(SITE).as_posix():f for f in SITE.rglob('*') if f.is_file() and not f.is_symlink() and f.suffix in TYPES and (f.name in ['main.js','index.html','style.css','game.webmanifest'] or f.relative_to(SITE).parts[0] in ['licenses','assets'])}
BASE='/'+secrets.token_urlsafe(10)+'/'
RANGES=[ipaddress.ip_network(v) for v in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']]
def local(ip):
    address=ipaddress.ip_address(ip)
    return address.is_loopback or any(address in n for n in RANGES)
def candidates():
    result=[]
    for entry in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
        ip=entry[4][0]
        if ip not in result and local(ip) and not ip.startswith('127.'):result.append(ip)
    return result
def qr(address):
    code=QrCode.encode_text(address,QrCode.Ecc.MEDIUM)
    side=code.get_size()
    path=''.join(f'M{x},{y}h1v1h-1z' for y in range(side) for x in range(side) if code.get_module(x,y))
    return f'<svg viewBox="-4 -4 {side+8} {side+8}" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges"><rect x="-4" y="-4" width="{side+8}" height="{side+8}" fill="white"/><path d="{path}" fill="#04101b"/></svg>'
def panel(address,pc):
    return f"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>雾港撤离 · 手机试玩</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#08141b;color:#f5f2e7;font:16px/1.65 "Microsoft YaHei",sans-serif;display:grid;min-height:100dvh;place-items:center}}main{{width:min(92vw,640px);padding:32px;text-align:center}}b{{color:#ffbf66;letter-spacing:.28em}}h1{{font-size:38px;margin:12px 0 8px}}svg{{width:min(300px,70vw);margin:12px auto;display:block}}p{{color:#bfced1}}a{{color:#79edce}}footer{{border-top:1px solid #27424b;margin-top:28px;padding-top:22px;font-size:14px}}</style>
<main><b>FOG HARBOR  /  06</b><h1>手机扫码进入雾港</h1><p>将手机和电脑连到同一 Wi-Fi，横屏游玩。<br>左手移动，右手瞄准开火，点击地图选目标。</p>{qr(address)}
<span>{escape(address)}</span><p>请保持启动窗口开启。此链接仅在本次运行时有效。</p><footer>局域网使用 HTTP，手机通常会启用 WebGL 2 兼容渲染。<br><a href="{escape(pc)}">在本机浏览器试玩 WebGPU 版</a></footer></main></html>""".encode('utf8')

class Page(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*args):pass
    def handle_one_request(self):
        # Skipping a film closes the player's buffered connection. The client
        # may disconnect just as the server checks for another keep-alive GET.
        try:super().handle_one_request()
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
            self.close_connection=True
    def do_HEAD(self):self.serve(False)
    def do_GET(self):self.serve(True)
    def serve(self,body):
        if not local(self.client_address[0]):return self.send_error(403)
        url=unquote(urlsplit(self.path).path)
        content=None
        if self.server.portal and url==BASE+'connect':
            content=self.server.portal
            mime=TYPES['.html'];size=len(content)
        else:
            if not url.startswith(BASE):return self.send_error(404)
            path=FILES.get(url[len(BASE):] or 'index.html')
            if not path:return self.send_error(404)
            mime=TYPES[path.suffix];size=path.stat().st_size
            if path.suffix=='.html':
                # Expiring URLs must not register a persistent scope on the PC.
                content=path.read_bytes().replace(b'<html lang=',b'<html data-session="temporary" lang=')
                size=len(content)
        # Safari seeks within inline videos, sometimes probing bytes 0-1 first.
        first,last=0,size-1
        span=re.fullmatch(r'bytes=(\d{0,18})-(\d{0,18})',self.headers.get('Range','').strip(),re.I) if mime=='video/mp4' else None
        if span and any(span.groups()):
            if span[1]:
                first=int(span[1])
                if span[2]:last=min(last,int(span[2]))
            else:first=max(0,size-int(span[2]))
            if first>=size or last<first:
                self.send_response(416)
                self.send_header('Content-Range',f'bytes */{size}')
                self.send_header('Content-Length','0')
                self.end_headers()
                return
            self.send_response(206)
            self.send_header('Content-Range',f'bytes {first}-{last}/{size}')
        else:self.send_response(200)
        if mime=='video/mp4':self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(last-first+1))
        self.send_header('Cache-Control','no-store' if content or mime.startswith('text/html') else 'private, max-age=7200')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.end_headers()
        if body:
            try:
                if content:self.wfile.write(content)
                elif mime=='video/mp4':
                    with path.open('rb') as f:
                        f.seek(first)
                        remaining=last-first+1
                        while remaining:
                            chunk=f.read(min(remaining,256*1024))
                            if not chunk:break
                            self.wfile.write(chunk)
                            remaining-=len(chunk)
                else:
                    with path.open('rb') as f:shutil.copyfileobj(f,self.wfile,256*1024)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
                self.close_connection=True

def start(ip):
    app=ThreadingHTTPServer((ip,0),Page)
    app.portal=None
    app.daemon_threads=True
    address=f'http://{ip}:{app.server_port}{BASE}'
    return app,address
def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--loopback-test',action='store_true')
    parser.add_argument('--no-open',action='store_true')
    args=parser.parse_args()
    if 'index.html' not in FILES:raise SystemExit('未找到 web/index.html。请检查网页版构建目录。')
    addrs=['127.0.0.1'] if args.loopback_test else candidates()
    if not addrs:raise SystemExit('当前没有可用的局域网地址，请先将电脑和手机接入同一 Wi-Fi。')
    if len(addrs)>1:
        for i,ip in enumerate(addrs):print(f'  {i+1}. {ip}')
        answer=input('选择电脑的 Wi-Fi 地址。直接回车使用第 1 项  ').strip()
        if answer.isdigit() and 1<=int(answer)<=len(addrs):addrs=[addrs[int(answer)-1]]
    public,address=start(addrs[0])
    portal,pc=start('127.0.0.1')
    portal.portal=panel(address,pc)
    print('手机访问',address,'\n本机二维码',pc+'connect',flush=True)
    print('仅分享网页游戏。关闭窗口或按 Ctrl+C 停止。',flush=True)
    for server in [public,portal]:
        threading.Thread(target=server.serve_forever,daemon=True).start()
    if not args.no_open:webbrowser.open(pc+'connect')
    try:
        if args.loopback_test:input()
        else:threading.Event().wait()
    except (KeyboardInterrupt,EOFError):pass
    finally:
        for app in [public,portal]:
            app.shutdown()
            app.server_close()
if __name__=='__main__':run()

