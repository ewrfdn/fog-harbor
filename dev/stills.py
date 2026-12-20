"""Save unmodified still frames from the complete game run. No overlays or QA teleports."""
import concurrent.futures
from pathlib import Path
import subprocess
import imageio_ffmpeg
base=Path(__file__).resolve().parents[1]/'previews'
source=base/'雾港撤离-自动试玩全程.mp4'
out=base/'screenshots'
out.mkdir(exist_ok=True)
from reel import take
r=take()
frames=[('01-开场',2.65),('02-雨夜路口',r.control+.67),('03-战术地图',39.71),
        ('04-升级三选一',46.5),('05-影院区巡逻车',60.8),('06-市政区旅馆',48.88),
        ('07-急诊区路口',r.fifth-6.6),('08-河岸夜市',r.pursuit-.16),('09-球场',r.down-.82),
        ('10-东线车站',r.fourth+.09),('11-收齐齿轮',r.pursuit+.29),('12-码头闸机',r.pier-.36),
        ('13-最后一波',r.wave6+.34),('14-撤离成功',r.score+2.68),
        ('21-雨夜灯箱',7.62),('22-店面招牌',17.75),('23-尸群过街',22.01),
        ('24-门内背光',32.67),('25-开场机位交接',35.55),('26-断链者投掷',r.light+.53),
        ('27-第三枚齿轮',r.third+.17),('28-夜市追击',r.pursuit+1.97),
        ('29-转管机枪',r.gatling+1.13) if r.gatling else ('29-街道交火',r.fire+.15),
        ('30-防波堤首领',r.last-1.7),('31-直升机进场',r.leave+4.93),('32-踩上滑橇',r.leave+8.33),
        ('33-离岸风浪',r.leave+15.44),('34-落向市中心',r.leave+18.67),('35-冲击波抵达',r.leave+21.08),
        ('36-失稳后拉平',r.leave+24.2),('37-掠过镜头',r.leave+25.06)]
def frame(pair):
    key,time=pair
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-nostdin','-hide_banner','-loglevel','error','-threads','2','-ss',str(time),'-i',str(source),'-frames:v','1','-q:v','2',str(out/(key+'.jpg'))],check=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    list(pool.map(frame,frames))
print(len(frames),'native stills')

# Captures of the real browser renderer live alongside the native images.
import shutil
temp=base.parents[0]/'dev'/'tmp'
for name,key in [('15-电脑网页-WebGPU','journey-pc-10-airborne'),
                 ('16-模拟手机横屏-WebGPU','web-mobile-double'),
                 ('17-模拟手机横屏-WebGL2','journey-gl-09-windup'),
                 ('18-模拟手机竖屏-WebGL2','web-portrait-double'),
                 ('19-模拟手机守点','journey-gl-24-wave-6'),
                 ('20-模拟手机撤离','journey-gl-28-aftermath'),
                 ('38-收集超时','fallout-mobile-timeout')]:
    p=temp/(key+'.jpg')
    if p.is_file():shutil.copy2(p,out/(name+'.jpg'))

