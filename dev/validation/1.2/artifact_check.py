"""Verify the bytes in portable ZIPs, local build inputs, output list and new documentation links."""
from pathlib import Path
from zipfile import ZipFile
import sys,hashlib,zlib,re,json
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'dev'))
import distribute as d
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def crc(path):
    v=0
    with path.open('rb') as f:
        while blk:=f.read(1048576):v=zlib.crc32(blk,v)
    return v
assert root==d.ROOT
d.verify_site()
for target,base,items in [('source',root,list(d.sources())),('site',d.SITE,list(d.site_files())),('win',d.WIN,[d.WIN/f for f in ('FogHarbor.exe','FogHarbor.pck','游玩说明.txt')]+list(d.walk(d.WIN/'Licenses')))]:
    with ZipFile(d.DIST/d.NAMES[target]) as z:
        found={p.relative_to(base).as_posix():p for p in items}
        assert set(z.namelist())==set(found) and len(z.namelist())==len(found),(target,list(set(found)^set(z.namelist()))[:8])
        for info in z.infolist():
            p=found[info.filename]
            assert info.file_size==p.stat().st_size and info.CRC==crc(p),(target,p)
        if target=='source':
            assert b'1.2.0' in z.read('godot/project.godot')
            assert 'dev/frame_report.py' in z.namelist()
            assert 'dev/流畅度与显示.md' in z.namelist()
        print(target,len(found),'entries match current files',flush=True)
sha_lines=(d.DIST/'SHA256.txt').read_text(encoding='utf8').splitlines()
for line in sha_lines:
    digest,name=line.split('  ',1)
    assert digest==sha(root/name),name
print('SHA256 match',len(sha_lines),flush=True)
for f in [root/'开始这里.md',root/'源工程说明.md',root/'dev/流畅度与显示.md']:
    links=re.findall(r'\]\(([^)]+)\)',f.read_text(encoding='utf8'))
    missing=[link for link in links if '://' not in link and not (f.parent/link.partition('#')[0]).exists()]
    print(f.name,len(links),'links. Missing',missing[:8])
    assert not missing
for b in ('old','new'):
    exe=root/('dev/versions/1.1/windows' if b=='old' else 'windows')/'FogHarbor.exe'
    test=Path(__file__).resolve().parent/'exe_checks'/b/'Bench.exe'
    assert sha(exe)==sha(test)
    print(b,'tested EXE matches',sha(exe))
print('Verified',flush=True)
