// Shared contract across renderer, game, HUD and input. Godot X/Z ground plane in metres, +Z south, Y up.
// Yaw zero faces +Z, positive yaw turns toward +X. Screen-right = (0.9266,-0.376), back = (0.376,0.9266).
export type P={x:number,z:number}
export type P3=P & {y:number}
export type Phase='title'|'hunt'|'return'|'hold'|'won'|'lost'
export type Page='title'|'play'|'pause'|'options'|'controls'|'map'|'upgrade'|'won'|'lost'|'confirm'
export type Weapon='rifle'|'shotgun'|'gatling'
export type Kind='walker'|'brute'|'runner'|'colossus'
export type Layout={props?:number[][],barriers:number[][],lights:[number,number,number,string,number,number,string][],steam:number[][],gears:number[][],supplies:number[][],rooms:number[][],exits:number[][],start:number[],defence:number[]}
export const difficulties=[
  {name:'简单',hp:1,  density:1,  supply:1},
  {name:'普通',hp:1.5,density:1.2,supply:1},
  {name:'困难',hp:2,  density:1.5,supply:.5},
  {name:'噩梦',hp:2,  density:1.5,supply:0},
] as const
export type Settings={resolution?:number,shake?:boolean,difficulty:number,auto:boolean, muted:boolean, volume:number, high:boolean, route:boolean, help:boolean, zoom:number}
export type Actor=P & {model:string,yaw:number,stride:number,motion:number,hit:number,scale:number,hp:number,maxHp:number}
export type Hero=Actor & {shotNumber:number,stamina:number,sprint:boolean,weapon:Weapon,weaponTime:number,flash:number,kits:number,fireBonus:number,damageBonus:number,speedBonus:number,regen:number}
export const kitCapacity=3, kitRecovery=.6, weaponDuration=30
export const canHeal=(h:Hero)=>h.kits>0&&h.hp<=h.maxHp-.5
export type Boss={
  stage:number,title:string,roar:number,rage:boolean,assault:''|'投掷'|'重砸',
  warning:P,radius:number,duration:number,recover:number,
  footCool:number,stepPhase:number,missing:number,
}
export type Zombie=Actor & {kind:Kind,windup:number,telegraph:number,rush:P,dead:number,boss?:Boss}
export type Rock=P3 & {source:P3,target:P,age:number,travel:number,extent:number,damage:number}
export type Gear=P & {id:number,got:boolean}
export type Pack=P & {kind:number,used:boolean}
export type Tracer=P & {yaw:number,style:Weapon,age?:number}
export type Streak=Tracer & {aim:number,reach:number,age:number,seed:number}
export type Drum=P & {kind:'barrel'|'crate',payload:number,yaw:number,spent:boolean,fuse:number,age:number}
export type Fx=P3 & {type:'spark'|'blood'|'pool'|'xp'|'smash'|'strike',scale:number,yaw:number,life:number}
export type FrameState={
  lift?:number,
  props:Drum[],streaks:Streak[],
  timedOut:boolean,boss:Zombie|null,lockedGear:number,guardianSlain:boolean,titansDown:number,
  encounters:[boolean,boolean,boolean],rocks:Rock[],
  hero:Hero,zombies:Zombie[],gears:Gear[],packs:Pack[],shots:Tracer[],fx:Fx[],phase:Phase,page:Page,time:number,elapsed:number,found:number,kills:number,level:number,xp:number,xpNeeded:number,wave:number,pinned:number,target:number,destination:P,route:P[],exit:P,deck:P,interior:number,region:number,choices:string[],msg:string,msgTime:number,hurt:number,hit:number,shake:number,lostReason:string,settings:Settings}
export type Controls={moveX:number,moveY:number,sprint:boolean,fire:boolean,aimX:number,aimZ:number}
export type Command='start'|'restart'|'title'|'pause'|'resume'|'map'|'heal'|'pin'|'perk'|'options'|'controls'|'back'|'confirm'
export interface Simulation{state:FrameState;step(dt:number,input:Controls):void;command(name:Command,value?:number):void}
export type Sound=(name:string,db?:number,pitch?:number)=>void
// Web HUD consumes CSS pixel coordinates, independent of scene rendering resolution.
export type Project=(x:number,y:number,z:number)=>{x:number,y:number,visible:boolean}
export type DeviceInfo={touch:boolean,backend:'WebGPU'|'WebGL 2',fps:number}
export type HudInput={moveX:number,moveY:number,sprint:boolean,fire:boolean,pointerX:number,pointerY:number,stickX:number,stickY:number}
export interface Hud{input:HudInput;draw(dt:number,project:Project,info:DeviceInfo):void}
export const districts=['圣湾急诊中心','钟楼市政厅','东线车站','河岸夜市','长夜影院','六码头']
export const perks=['shotgun_30s','gatling_30s','fire_rate','damage','max_hp','hp_regen','move_speed']


export function scorecard(s:FrameState){
  const secured=s.phase==='won'?6:Math.max(0,s.wave-1)
  const points=[s.kills*100,s.titansDown*2500,s.found*1000,secured*500,s.phase==='won'?5000:0]
  const labels=['击杀 × '+s.kills,'首领奖励 × '+s.titansDown,'零件 × '+s.found,'防守 × '+secured,'成功撤离']
  return {labels,points,total:points.reduce((sum,n)=>sum+n,0)}
}
