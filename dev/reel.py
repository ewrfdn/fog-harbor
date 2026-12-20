"""Use the gameplay event timestamps to position chapters, cuts and pickup photos."""
from pathlib import Path
import re, sys, math

ROOT = Path(__file__).resolve().parents[1]
TEMP = ROOT/'dev'/'tmp'

class Reel:
    def __init__(self, folder=''):
        if folder and not re.fullmatch(r'[a-zA-Z0-9_-]+',folder):raise ValueError(folder)
        log=(TEMP/folder/'filmcampaign.out').read_text(encoding='utf8')
        if 'END won' not in log or 'down 3' not in log:raise ValueError('需要一份包含三次首领击杀的通关日志')
        self.events=[(float(at),entry.strip()) for at,entry in re.findall(r'^CAMERA ([0-9.]+) (.+)$',log,re.M)]
        self.control=self.find('intro end')
        self.light=self.find('BOSS 1 WARNING')
        self.guard=self.find('BOSS 1 SPAWN')
        self.down=self.find('BOSS 1 KILL')
        self.third=self.find('phase 1 gears 3')
        self.fourth=self.find('phase 1 gears 4')
        self.fifth=self.find('phase 1 gears 5')
        self.pursuit=self.find('BOSS 2 SPAWN')
        self.escape=self.find('BOSS 2 KILL')
        self.pier=self.find('wave 1')
        self.siege=self.find('wave 5')
        self.impact=self.find('BOSS 3 WARNING')
        self.last=self.find('BOSS 3 KILL')
        self.wave6=self.find('wave 6')
        self.leave=self.find('departure  airlift')
        self.score=self.find('score  won')
        self.end=self.find('end  won')
        self.gatling=next((t for t,s in self.events if s=='weapon 转管机枪'),None)
        self.fire=next((t for t,s in self.events if s.startswith('barrel') and self.escape+2<t<self.pier-3),self.escape+5)
        assert self.control<self.guard<self.down<=self.third<self.pursuit<self.escape<self.pier<self.siege<self.last<self.leave<self.score<self.end
    def find(self,prefix):
        return next(at for at,entry in self.events if entry.startswith(prefix))
    def cuts(self):
        # 60 seconds at production speed. The early street and menu choices
        # use the fixed opening of playtest.gd. The remainder tracks the run.
        ranges=[(1,63),(17,40),(20.2,51),(28.1,147),(34.6,140),(39.4,39),(44,104),
                (self.light-.88,74),(min(self.down-.80,self.third-2.45),109),
                (self.pursuit-.31,132),(self.fire-.38,72),(self.pier-1.63,81),
                (max(self.siege,self.last-3.73),129)]
        ranges += [(self.leave+t,n) for t,n in
                    [(-.87,38),(4.39,46),(7.32,89),(12.38,45),(14.76,42),(16.94,359)]]
        assert sum(n for t,n in ranges)==1800
        return [(round(t*30)/30,(round(t*30)+n)/30) for t,n in ranges]
    def feature(self):
        n=round(self.end)
        chapters=[[0,'出发'],[round(self.control-.24,3),'油桶'],[round(self.guard-.5,3),'守卫'],
            [round(self.down-.72,3),'第三枚齿轮'],[round(self.pursuit-.51,3),'封港'],
            [round(self.pier-1.8,3),'抵达闸机'],[round(self.siege-.35,3),'狂潮'],
            [self.wave6,'第六波'],[self.leave,'直升机'],[round(self.leave+17.,3),'导弹'],
            [round(self.score-1.89,3),'飞越与计分']]
        return ['整局实录',f'{n//60:02d}:{n%60:02d}','雾港撤离-自动试玩全程.mp4',
                '使用自动操作完成的一整局。可从任一章节开始看。守卫倒下后，主角还要回到指定齿轮旁才能取得第三枚。',chapters]

def take():
    return Reel(sys.argv[1] if len(sys.argv)>1 else '')

