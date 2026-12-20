"""Transcode authored game assets into the offline-ready browser distribution."""
from pathlib import Path
import shutil,subprocess,concurrent.futures,json,re
from fontTools.ttLib import TTFont
from fontTools import subset
from imageio_ffmpeg import get_ffmpeg_exe
root=Path(__file__).resolve().parents[2]
src=root/'godot'/'assets'
dst=root/'web'/'assets'
for d in ['cards','audio','pbr','tactical']:(dst/d).mkdir(exist_ok=True,parents=True)
shutil.copy2(src/'models'/'Layout.json',dst/'layout.json')
shutil.copy2(src/'fonts'/'BarlowCondensed-Bold.ttf',dst/'barlow.ttf')
shutil.copy2(src.parent/'icon.svg',dst/'icon.svg')
tex=['asphalt_02_Diffuse','asphalt_07_Diffuse','aerial_asphalt_01_Diffuse','concrete_debris_Diffuse','road_damaged_2_Diffuse','asphalt_02_Displacement','road_damaged_2_Displacement','asphalt_02_nor_gl','asphalt_07_nor_gl','concrete_floor_damaged_01_Diffuse','concrete_pavement_02_Diffuse','factory_brick_Diffuse','red_bricks_04_Diffuse','dirty_concrete_Diffuse','pavement_04_Diffuse','rusted_shutter_Diffuse','painted_worn_brick_Diffuse','grass_path_2_Diffuse','broken_brick_wall_Diffuse','rusty_metal_02_Diffuse','rubble_Diffuse','concrete_wall_007_Diffuse','metal_grate_rusty_Diffuse','worn_brick_wall_Diffuse','concrete_floor_damaged_01_nor_gl','concrete_floor_worn_02_Diffuse']
ff=get_ffmpeg_exe()
tasks=[]
def add(inp,out,*opts):
 if not out.exists() or out.stat().st_mtime<inp.stat().st_mtime:tasks.append([ff,'-v','error','-y','-i',str(inp),*opts,str(out)])
for i,t in enumerate(tex):add(src/'surfaces'/(t+'.jpg'),dst/'pbr'/('%02d.webp'%i),'-vf','scale=512:512:flags=lanczos','-quality','93' if i in [5,6,7,8] else '83')
add(src/'surfaces'/'Basin.png',dst/'pbr'/'basin.webp','-vf','scale=1536:1536:flags=lanczos','-quality','93')
for f in (src/'tactical').glob('*.jpg'):add(f,dst/'tactical'/(f.stem+'.webp'),'-quality','84')
for f in (src/'cards').glob('*.jpg'):add(f,dst/'cards'/(f.stem+'.webp'),'-vf','scale=540:-2:flags=lanczos','-quality','82')
# The Godot stems already include speech, radio processing and the music bed.
# Use stereo MP3 for Web Audio on iOS as well as desktop. Retain the original
# fade from the last exchange at the shutter into the live rain and port bed.
sound=src/'audio'
bank=dst/'audio'
opening=[sound/(name+'.ogg') for name in ('arrival','rain','port')]
output=bank/'arrival.mp3'
if not output.exists() or output.stat().st_mtime<max(p.stat().st_mtime for p in opening):
 mix=('[0:a]apad,atrim=0:32.66[opening];'
      '[1:a]atrim=0:3.9,afade=t=in:st=0:d=1.71,volume=0.175,adelay=28760:all=1[rain];'
      '[2:a]atrim=0:3.9,afade=t=in:st=0:d=2.06,volume=0.175,adelay=28760:all=1[street];'
      '[opening][rain][street]amix=inputs=3:normalize=0,afade=t=out:st=32.49:d=0.17[score]')
 tasks.append([ff,'-v','error','-y',*[arg for stem in opening for arg in ('-i',str(stem))],
               '-filter_complex',mix,'-map','[score]','-vn','-ar','48000','-ac','2','-c:a','libmp3lame','-b:a','192k',str(output)])
for name,duration in [('departure',26),('fallout',10)]:
 add(sound/(name+'.ogg'),bank/(name+'.mp3'),'-vn','-af',f'apad,atrim=0:{duration}',
     '-ar','48000','-ac','2','-c:a','libmp3lame','-b:a','192k')
add(sound/'surf.ogg',bank/'surf.mp3','-c:a','libmp3lame','-b:a','128k')
for name in ['rain','port','pulse']:
 add(sound/(name+'.ogg'),bank/(name+'.mp3'),'-c:a','libmp3lame','-b:a','96k')
for name in ['colossus','cast','crush','fall','barrel','crates']:
 add(sound/(name+'.ogg'),bank/(name+'.mp3'),'-c:a','libmp3lame','-b:a','160k')
weapons={'rifle','shotgun','gatling'}
for f in sound.glob('*.wav'):
 if f.stem not in weapons and not f.name.startswith('v2_'):shutil.copy2(f,bank/f.name)
for name in weapons:
 shutil.copy2(sound/('v2_'+name+'.wav'),bank/(name+'.wav'))
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(lambda cmd:subprocess.run(cmd,check=True),tasks))
(dst/'pbr'/'index.json').write_text(json.dumps(tex),encoding='utf8')
chars=''.join(f.read_text(encoding='utf8') for extension in ('*.ts','*.html') for f in (root/'web-src'/'src').glob(extension))
chars+=(src/'voice.json').read_text(encoding='utf8')
chars+='雾港撤离 生化废墟 准备降落 正在加载街区正在连接未启用兼容模式重试 开始行动进入全屏浏览器地图触控双摇杆屏幕横屏操作 设置网络错误显示缩放手机 桌面端 加载失败 禁用声音 免安装选择良好流畅精细 0123456789'
font=TTFont(src/'fonts'/'HarbourSC.otf')
opt=subset.Options()
opt.name_IDs=['*']
sub=subset.Subsetter(options=opt)
sub.populate(text=chars)
sub.subset(font)
for rec in font['name'].names:
 if rec.nameID in (1,3,4,6,16,17):
  rec.string={1:'Harbour SC',3:'Harbour SC Bold subset',4:'Harbour SC Bold',6:'HarbourSC-Bold',16:'Harbour SC',17:'Bold'}[rec.nameID].encode(rec.getEncoding())
if 'CFF ' in font:
 cff=font['CFF '].cff
 cff.fontNames=['HarbourSC-Bold']
 cff.topDictIndex[0].FullName='Harbour SC Bold'
 cff.topDictIndex[0].FamilyName='Harbour SC'
font.save(dst/'harbour.otf')
print(len(tex),'PBR texture layers and',len(set(chars)),'glyph candidates')

