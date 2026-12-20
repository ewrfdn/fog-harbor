"""Test a clean, nested HTTP deployment. The test server is loopback-only."""
import functools, http.server, os, tempfile, threading, subprocess
from pathlib import Path
from zipfile import ZipFile
root=Path(__file__).resolve().parent.parent
work=root/'dev'/'tmp'
work.mkdir(exist_ok=True)
class Host(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def copyfile(self,source,outputfile):
        try:
            return super().copyfile(source,outputfile)
        except (ConnectionResetError,ConnectionAbortedError,BrokenPipeError):
            # Skipping a film cancels the remaining HTTP body.
            if not self.path.partition('?')[0].lower().endswith('.mp4'): raise
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.js':'application/javascript','.webmanifest':'application/manifest+json','.bin':'application/octet-stream'}
with tempfile.TemporaryDirectory(prefix='site-',dir=work) as tmp:
    folder=Path(tmp)/'install'/'harbor'
    folder.mkdir(parents=True)
    with ZipFile(root/'releases'/'网页部署包.zip') as z:
        assert z.testzip() is None
        for name in z.namelist():
            assert (folder/name).resolve().is_relative_to(folder.resolve())
        z.extractall(folder)
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Host,directory=tmp))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        url=f'http://127.0.0.1:{server.server_port}/install/harbor/'
        for args in [['release.mjs','site','mobile','mobilegl'],['offline.mjs','chrome']]:
            subprocess.run(['node','qa/'+args[0],*args[1:]],env={**os.environ,'SITE':url},cwd=root/'web-src',check=True)
    finally:
        server.shutdown()
        server.server_close()
print('Nested deployment verified and server stopped.')
