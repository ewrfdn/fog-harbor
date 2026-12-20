"""Configure lossless or high-quality desktop VRAM textures for every active surface."""
import pathlib,re
root=pathlib.Path(__file__).parents[1]/'godot'/'assets'
def fix(folder):
 for f in (root/folder).glob('*.jpg.import'):
  data=f.read_text(encoding='utf8')
  before=data
  params={'compress/mode':'2','compress/high_quality':'true','mipmaps/generate':'true','detect_3d/compress_to':'0','compress/normal_map':'1' if '_nor_gl.' in f.name else '2'}
  for k,v in params.items():
   data=re.sub('^'+re.escape(k)+'=.*$',k+'='+v,data,flags=re.M)
  if data!=before:f.write_text(data,encoding='utf8')
fix('surfaces')
fix('cards')
