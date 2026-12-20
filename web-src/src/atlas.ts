import {urlFor,releaseURL} from './files'
import type { FrameState, Layout, P } from './contract'
import type { Area, Point } from './controls'

export const C={ink:'#0a1117',panel:'rgba(4,13,18,.91)',paper:'#f4f2e6',muted:'#afbec1',soft:'#839da3',
  edge:'rgba(166,203,213,.25)',gold:'#ffbd56',red:'#ff6847',green:'#75e9cc',blue:'#7ccdf9',
  bars:'#405059',packs:['#84e6b2','#ff9a62','#ffcb78']}
const tau=Math.PI*2
const CITY={x:-199.5,z:-151.5,w:399,d:303}
const PIER={x:100.23,z:187.23,w:55.54,d:47.54}
const inRegion=(p:P,hold:boolean)=>hold?p.z>175:p.z<175
const cog=new Path2D()
for(let i=0;i<32;i++){
  const a=(i-.5)*tau/32,r=i%4<2?1:.73
  const x=Math.cos(a)*r,y=Math.sin(a)*r
  i?cog.lineTo(x,y):cog.moveTo(x,y)
}
cog.closePath()
cog.moveTo(.42,0)
cog.arc(0,0,.42,0,tau)
export type SymbolName='gear'|'kit'|'medbag'|'ammo'|'exit'|'pause'|'sprint'|'map'|'expand'|'rotate'|'reticle'

/** Shared canvas drawing primitives. All arguments use CSS pixels. */
export class Ink {
  constructor(readonly ctx:CanvasRenderingContext2D){}
  rect(x:number,y:number,w:number,h:number,c:string){
    this.ctx.fillStyle=c
    this.ctx.fillRect(x,y,w,h)
  }
  outline(x:number,y:number,w:number,h:number,c:string,weight=1){
    this.ctx.lineWidth=weight
    this.ctx.strokeStyle=c
    this.ctx.strokeRect(x,y,w,h)
  }
  line(x:number,y:number,a:number,b:number,c:string,weight=1){
    const g=this.ctx
    g.beginPath()
    g.moveTo(x,y);g.lineTo(a,b)
    g.lineWidth=weight
    g.strokeStyle=c
    g.stroke()
  }
  circle(x:number,y:number,r:number,co:string,stroke=0){
    if(r<=0)return
    const g=this.ctx
    g.beginPath()
    g.arc(x,y,r,0,tau)
    if(stroke){g.strokeStyle=co;g.lineWidth=stroke;g.stroke()}
    else{g.fillStyle=co;g.fill()}
  }
  font(px:number,num=false){
    return `700 ${px.toFixed(2)}px ${num?'Barlow, "Arial Narrow",':'Harbour, "Microsoft YaHei", "PingFang SC",'} sans-serif`
  }
  text(value:string,x:number,y:number,px:number,colour=C.paper,align:CanvasTextAlign='left',num=false,maxWidth=1e6,edge=false){
    const g=this.ctx
    g.textAlign=align
    g.textBaseline='middle'
    g.font=this.font(px,num)
    if(edge){
      g.lineWidth=Math.max(2,px*.24)
      g.strokeStyle='rgba(0,4,7,.76)'
      g.strokeText(value,x,y,maxWidth)
    }
    g.fillStyle=colour
    g.fillText(value,x,y,maxWidth)
  }
  symbol(kind:SymbolName,x:number,y:number,r:number,c:string){
    const g=this.ctx
    g.save()
    g.translate(x,y)
    g.scale(r,r)
    g.fillStyle=c;g.strokeStyle=c
    g.lineWidth=.174
    g.lineJoin='round'
    g.lineCap='round'
    g.beginPath()
    if(kind==='gear')g.fill(cog,'evenodd')
    else if(kind==='kit'){
      g.fillRect(-1,-.29,2,.58)
      g.fillRect(-.29,-1,.58,2)
    }else if(kind==='medbag'){
      g.strokeRect(-.4,-.88,.8,.48)
      g.fillRect(-1,-.58,2,1.4)
      g.fillStyle=C.ink
      g.fillRect(-.47,-.02,.94,.28)
      g.fillRect(-.14,-.35,.28,.94)
    }else if(kind==='pause'){
      g.fillRect(-.62,-.74,.414,1.48)
      g.fillRect(.206,-.74,.414,1.48)
    }else if(kind==='ammo'){
      for(const a of [-.592,0,.592]){
        g.moveTo(a-.162,.78);g.lineTo(a-.162,-.53);g.lineTo(a,-.831)
        g.lineTo(a+.162,-.53);g.lineTo(a+.162,.78);g.closePath()
        g.fillRect(a-.162,.849,.324,.111)
      }
      g.fill()
    }else if(kind==='exit'){
      g.arc(0,-.631,.229,0,tau)
      g.moveTo(0,-.398);g.lineTo(0,.868)
      g.moveTo(-.594,-.132);g.lineTo(.594,-.132)
      g.moveTo(.873,.198);g.arc(0,0,.89,.226,Math.PI-.226)
      for(const s of [-1,1]){
        g.moveTo(s*.872,.198);g.lineTo(s*.519,.339)
      }
      g.stroke()
    }else if(kind==='sprint'){
      g.arc(.442,-.741,.206,0,tau);g.fill()
      g.lineWidth=.193;g.beginPath()
      g.moveTo(-.685,-.189);g.lineTo(-.202,-.47);g.lineTo(.248,-.344)
      g.lineTo(.659,-.017);g.lineTo(.907,-.24)
      g.moveTo(.184,-.35);g.lineTo(-.194,.166);g.lineTo(-.431,.572);g.lineTo(-.974,.533)
      g.moveTo(-.194,.166);g.lineTo(.298,.378);g.lineTo(.323,.964);g.stroke()
    }else if(kind==='map'){
      g.moveTo(-.901,-.538);g.lineTo(-.343,-.83);g.lineTo(.257,-.539);g.lineTo(.917,-.844)
      g.lineTo(.917,.54);g.lineTo(.257,.829);g.lineTo(-.343,.549);g.lineTo(-.901,.839);g.closePath()
      g.moveTo(-.343,-.83);g.lineTo(-.343,.549);g.moveTo(.257,-.539);g.lineTo(.257,.829)
      g.stroke()
    }else if(kind==='expand'){
      for(let k=0;k<4;k++){
        g.moveTo(.32,-.878);g.lineTo(.878,-.878);g.lineTo(.878,-.32);g.rotate(Math.PI*.5)
      }
      g.stroke()
    }else if(kind==='rotate'){
      g.arc(0,0,.903,-1.05,.991)
      g.moveTo(.566,.382);g.lineTo(.483,.778);g.lineTo(.904,.746)
      g.stroke()
      g.rotate(-.527)
      g.strokeRect(-.582,-.796,.737,1.448)
    }else{
      g.arc(0,0,.698,0,tau)
      for(let k=0;k<4;k++){
        g.moveTo(0,-.466);g.lineTo(0,-1.025);g.rotate(Math.PI*.5)
      }
      g.stroke()
    }
    g.restore()
  }
}

function geometry(layout:Layout,deck:boolean){
  const large=new Path2D(),small=new Path2D(),rooms=new Path2D(),street=new Path2D()
  for(const [x,z,w,d,a] of layout.barriers){
    if(!inRegion({x,z},deck))continue
    const path=Math.max(w,d)>6?large:small
    const m=Math.cos(a),n=Math.sin(a)
    path.moveTo(x-w*m/2-d*n/2,z+w*n/2-d*m/2)
    path.lineTo(x+w*m/2-d*n/2,z-w*n/2-d*m/2)
    path.lineTo(x+w*m/2+d*n/2,z-w*n/2+d*m/2)
    path.lineTo(x-w*m/2+d*n/2,z+w*n/2+d*m/2)
    path.closePath()
  }
  if(!deck){
    for(const [,x,z,w,d] of layout.rooms)rooms.rect(x-w/2,z-d/2,w,d)
    for(let i=-3;i<=3;i++)street.rect(i*64-5.45,-152,10.9,304)
    for(let j=-2;j<=2;j++)street.rect(-200,j*72-5.45,400,10.9)
  }
  return {large,small,rooms,street}
}

export class Atlas extends Ink {
  private city:ReturnType<typeof geometry>
  private ground:HTMLImageElement[]=[]
  private deck:ReturnType<typeof geometry>
  constructor(ctx:CanvasRenderingContext2D,layout:Layout){
    super(ctx)
    this.city=geometry(layout,false)
    this.deck=geometry(layout,true)
    for(const section of ['Centre','Deck']){
      const img=new Image(), name='tactical/'+section+'.webp'
      img.decoding='async'
      img.onload=()=>releaseURL(name)
      img.src=urlFor(name)
      this.ground.push(img)
    }
  }
  private terrain(deck:boolean,local=false){
    const g=this.ctx
    const paths=deck?this.deck:this.city
    g.fillStyle=local?'#16232b':'#30464d'
    g.fill(paths.street)
    g.fillStyle=local?'#485f66':'#081218'
    g.fill(paths.large)
    g.fillStyle=local?'#465e64':'#526970'
    g.fill(paths.small)
    g.lineWidth=local ? .595 : .64
    g.strokeStyle='#8ba0a4'
    g.stroke(paths.rooms)
  }
  private trail(path:P[],color:string,width:number){
    if(path.length<2)return
    const g=this.ctx
    g.beginPath()
    g.moveTo(path[0].x,path[0].z)
    for(let i=1;i<path.length;i++)g.lineTo(path[i].x,path[i].z)
    g.strokeStyle=color
    g.lineWidth=width
    g.stroke()
  }
  radar(state:FrameState,x:number,y:number,r:number){
    const g=this.ctx, deck=state.phase==='hold'
    const unit=r/(deck?35:54.5)
    const angle=Math.atan2(.376,.9266)
    const m=Math.cos(angle),n=Math.sin(angle)
    const hero=state.hero
    const relative=(p:P,limit=r+1e4)=>{
      const ax=(p.x-hero.x)*unit,az=(p.z-hero.z)*unit
      const norm=Math.min(1,limit/Math.max(.001,Math.hypot(ax,az)))
      return {x:x+norm*(ax*m-az*n),y:y+norm*(ax*n+az*m)}
    }
    g.save()
    this.circle(x,y,r+3,C.panel)
    g.beginPath();g.arc(x,y,r,0,tau);g.clip()
    g.save()
    g.translate(x,y)
    g.rotate(angle)
    g.scale(unit,unit)
    g.translate(-hero.x,-hero.z)
    this.terrain(deck,true)
    if(!deck)this.trail(state.route,state.found===6?'#72e3bcaa':'#eab658bc',1.37/unit)
    g.restore()
    this.line(x-r,y,x+r,y,C.edge)
    this.line(x,y-r,x,y+r,C.edge)
    for(let i=1;i<3;i++)this.circle(x,y,i*r/3,C.edge,.7)
    for(const pack of state.packs){
      if(pack.used||!inRegion(pack,deck))continue
      const p=relative(pack)
      if(Math.hypot(p.x-x,p.y-y)<r-4)this.symbol(pack.kind===0?'kit':'ammo',p.x,p.y,Math.max(2.1,r*.042),C.packs[pack.kind])
    }
    for(const z of state.zombies){
      if(z.hp<=0||!inRegion(z,deck))continue
      if(z.boss){
        const p=relative(z,r-6)
        this.circle(p.x,p.y,Math.max(3.5,r*.061),C.red)
        this.circle(p.x,p.y,Math.max(5,r*.089),C.paper,1.41)
      }else{
        const p=relative(z)
        this.circle(p.x,p.y,Math.max(1.6,r*.024)*(z.kind==='brute'?1.52:1),C.red)
      }
    }
    if(!deck){
      const p=relative(state.destination,r-6)
      this.circle(p.x,p.y,Math.max(4,r*.068),C.ink)
      this.circle(p.x,p.y,Math.max(2.75,r*.051),state.found===6?C.green:C.gold)
    }
    const aim=hero.yaw-angle
    this.line(x,y,x+Math.sin(aim)*r*.163,y+Math.cos(aim)*r*.163,C.paper,1.9)
    this.circle(x,y,Math.max(2.1,.046*r),C.paper)
    g.restore()
    this.circle(x,y,r,'#879faa',1.22)
    if(r>45)this.text('N',x+n*(r-11),y-m*(r-11),Math.max(10,r*.149),C.paper,'center',true,32,true)
  }

  chart(state:FrameState,box:Area,time:number,pin:(id:number,p:Point,r:number)=>void){
    const g=this.ctx
    const deck=state.phase==='hold'
    const range=deck?PIER:CITY
    const u=Math.min(box.w/range.w,box.h/range.d)
    const w=u*range.w,h=u*range.d
    const x=box.x+(box.w-w)/2,y=box.y+(box.h-h)/2
    const ox=x-range.x*u,oy=y-range.z*u
    const project=(p:P)=>({x:ox+p.x*u,y:oy+p.z*u})
    const radius=Math.max(8,Math.min(18,w*.016))
    this.rect(x,y,w,h,'#15252c')
    g.save()
    g.beginPath();g.rect(x,y,w,h);g.clip()
    g.save()
    g.translate(ox,oy)
    g.scale(u,u)
    if(!deck)for(let i=0;i<6;i++){
      const got=state.gears[i]?.got
      this.rect((i%3-1)*128-61,Math.floor(i/3)*144-140,122,136,
        got?'#74e5c418':state.target===i?'#ffbd561c':'#b4c5d10d')
    }
    this.terrain(deck)
    const land=this.ground[deck?1:0]
    if(land.complete&&land.naturalWidth>0){
      g.globalAlpha=deck?.53:.49
      g.drawImage(land,range.x,range.z,range.w,range.d)
      g.globalAlpha=1
      if(!deck){
        g.lineWidth=.57
        g.strokeStyle='#93b8bf'
        g.stroke(this.city.rooms)
        for(let i=0;i<6;i++){
          const got=state.gears[i]?.got
          this.outline((i%3-1)*128-63.5,Math.floor(i/3)*144-143.5,127,143,
            got?'#74e5c433':state.target===i?'#ffbd567a':'#b4c5d11c',state.target===i?.75:.46)
        }
      }
    }
    if(!deck){
      this.trail(state.route,C.ink,Math.max(3.4,w*.006)/u)
      this.trail(state.route,state.found===6?C.green:C.gold,Math.max(1.58,w*.003)/u)
    }
    g.restore()
    for(const pack of state.packs){
      if(pack.used||!inRegion(pack,deck))continue
      const p=project(pack)
      this.symbol(pack.kind===0?'kit':'ammo',p.x,p.y,Math.max(deck?4.6:2.65,w*(deck ? .009 : .0053)),C.packs[pack.kind])
    }
    if(!deck){
      for(const gear of state.gears){
        if(gear.got)continue
        const p=project(gear)
        pin(gear.id,p,Math.max(18,radius*1.59))
        this.circle(p.x,p.y,radius,C.ink)
        this.symbol('gear',p.x,p.y,radius*.756,state.lockedGear===gear.id&&!state.guardianSlain?C.red:C.gold)
        this.text(String(gear.id+1),p.x+radius*1.15,p.y-radius*.971,Math.max(11,radius*1.53),C.paper,'left',true,30,true)
        if(state.target===gear.id)this.circle(p.x,p.y,radius*(1.482+.098*Math.sin(time*4)),C.gold,1.7)
      }
      const end=project(state.exit)
      const ey=Math.min(end.y,y+h-radius-2)
      const unlocked=state.found>=6
      this.circle(end.x,ey,radius+1,C.ink)
      this.symbol('exit',end.x,ey,radius*.84,unlocked?C.green:C.muted)
      this.text(unlocked?'闸机':'未开启',end.x+radius+5,ey,Math.max(10,radius*1.068),unlocked?C.green:C.muted,'left',false,Math.max(25,x+w-end.x-radius-8),true)
    }else{
      for(const z of state.zombies){
        if(z.hp<=0)continue
        const p=project(z)
        this.circle(p.x,p.y,z.kind==='brute'?radius*.58:radius*.352,C.red)
      }
    }
    if(state.boss){
      const boss=project(state.boss)
      this.circle(boss.x,boss.y,radius*.57,C.red)
      this.circle(boss.x,boss.y,radius*.83,C.paper,1.33)
      this.text('断链者',boss.x,boss.y-radius*1.66,Math.max(10,radius*1.04),C.red,'center',false,97,true)
    }
    const p=project(state.hero)
    this.line(p.x,p.y,p.x+Math.sin(state.hero.yaw)*radius*1.385,p.y+Math.cos(state.hero.yaw)*radius*1.385,C.paper,2.1)
    this.circle(p.x,p.y,Math.max(5,radius*.591),C.ink)
    this.circle(p.x,p.y,Math.max(3.21,radius*.397),C.paper)
    g.restore()
    this.outline(x,y,w,h,'#546870')
    return {x,y,w,h}
  }
}

