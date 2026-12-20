// Node 24: node qa/colossus.mjs
// Branch and geometric checks, including a sequence matching heavy_stage.gd.
// These fixtures position the actors directly. gameplay-run.mjs covers the
// same encounters using normal movement, shooting, health and timing.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {HarborGame} from '../src/game.ts'
import {HarborNav} from '../src/nav.ts'
import {advanceRock,heavySite,bossPose,gripPosition} from '../src/colossus.ts'
const layout=JSON.parse(readFileSync(new URL('../../godot/assets/models/Layout.json',import.meta.url)))
const neutral={moveX:0,moveY:0,sprint:false,fire:false,aimX:0,aimZ:-1}
const clear={...layout,props:[],barriers:[],start:[0,0],defence:[128,211],gears:[[0,-60,-44],[1,0,-40],[2,54,-42],[3,-57,56],[4,0,55],[5,57,55]],supplies:[]}
const make=(world=clear,seed=42)=>{
  const sounds=[]
  const game=new HarborGame(world,{auto:false,volume:.6,help:true,route:true,muted:false,zoom:1,high:true},s=>sounds.push(s),seed)
  game.command('start')
  game.state.zombies.length=0
  game.nextSpawn=1e6
  return {game, s:game.state, h:game.state.hero, sounds}
}
function frame(g,n=1,input=neutral){
  for(let i=0;i<n;i++){
    while(g.state.page==='upgrade')g.command('perk',0)
    g.step(1/60,input)
  }
}
function move(p,at){p.x=at.x;p.z=at.z}
function gear(a,i){move(a.h,a.s.gears[i]);frame(a.game)}
function check(n,expected,e=1e-5){assert.ok(Math.abs(n-expected)<e,n+" != "+expected)}
function damage(a,amount=1e6){a.game.damage(a.s.boss,{damage:amount,dx:1,dz:0,style:'rifle',yaw:0})}
// The throwing solver follows the exported Blender pivots. Check the shipped
// rig directly so a renamed or shifted forearm cannot silently separate the
// projectile from the animated hand.
{
  const data=readFileSync(new URL('../../godot/assets/models/Cast.glb',import.meta.url))
  assert.equal(data.toString('ascii',0,4),'glTF')
  const gltf=JSON.parse(data.toString('utf8',20,20+data.readUInt32LE(12)))
  const named=name=>gltf.nodes.find(n=>n.name===name)
  const root=named('Colossus')
  const child=(node,part)=>{
    const result=node.children.map(id=>gltf.nodes[id]).find(n=>n.name==='Colossus'+part)
    assert.ok(result && result.mesh!==undefined,'Missing joint '+part)
    return result
  }
  const spine=child(root,'Spine'),arm=child(spine,'ArmR'),wrist=child(arm,'ForearmR')
  child(spine,'Head');child(child(spine,'ArmL'),'ForearmL')
  for(const side of ['L','R'])child(child(root,'Thigh'+side),'Shin'+side)
  for(const [bone,pivot] of [[spine,[0,1.35,0]],[arm,[.747,1.048,.031]],[wrist,[.293,-.976,.061]]]){
    pivot.forEach((v,i)=>check(bone.translation[i],v))
  }
  assert.ok(named('Breaker').mesh!==undefined)
  const ring=gltf.meshes[named('WarningRing').mesh]
  for(const p of ring.primitives)assert.equal(gltf.materials[p.material].name,'Warning')
}
console.log('Exported boss pivots, hierarchy, held prop and warning material passed')
// All randomised gear locations can host an unobstructed or reachable ambush.
const city=make(layout)
let pass=0
for(const [id,x,z] of layout.gears){
  move(city.h,{x,z})
  for(let i=0;i<12;i++){
    const p=heavySite(city.s,city.game.nav,{x:Math.sin(i),z:Math.cos(i)})
    assert.ok(p,'spawn at '+id)
    assert.ok(city.game.nav.route(city.h,p).length>0,'disconnected')
    const v={...p};city.game.nav.move(v,0,0,.66)
    check(v.x,p.x);check(v.z,p.z)
    pass++
  }
}
console.log('Connected ambush positions',pass,'of',12*layout.gears.length)
// All district orders must lock the actual third arrival. Pinning is disabled
// until this particular gear can be picked up, even on the tactical map.
for(let i=0;i<6;i++){
  const a=make(),{game,s,h}=a
  const third=i,first=(i+1)%6,second=(i+2)%6,fourth=(i+3)%6
  gear(a,first);gear(a,second);assert.equal(s.found,2)
  a.s.zombies.length=0
  const dest=s.gears[third]
  move(h,dest);h.x+=4.751;frame(game);assert.equal(s.boss,null)
  h.x-=.002;frame(game);assert.equal(s.boss.boss.stage,0)
  assert.equal(s.lockedGear,third);assert.equal(s.pinned,third)
  assert.equal(s.target,third);assert.equal(s.found,2)
  const z=s.boss
  game.command('map');game.command('pin',fourth);game.command('pin',third);frame(game,66)
  assert.equal(s.lockedGear,third);assert.equal(s.target,third);assert.equal(s.boss,z)
  game.command('map')
  gear(a,fourth);assert.equal(s.found,2);assert.equal(s.boss,z)
  gear(a,third);assert.equal(s.found,2)
  damage(a);assert.equal(s.guardianSlain,true);assert.equal(s.boss,null)
  assert.equal(s.titansDown,1);assert.equal(s.fx.find(v=>v.type==='xp').amount,145)
  gear(a,fourth);assert.equal(s.found,2)
  gear(a,third);assert.equal(s.found,3);assert.equal(s.lockedGear,-1)
  for(const g of s.gears)if(!g.got)gear(a,g.id)
  assert.equal(s.phase,'return');assert.equal(s.boss.boss.stage,1)
  const secondBoss=s.boss
  damage(a);assert.equal(s.titansDown,2);assert.ok(secondBoss.dead)
  assert.ok(s.fx.some(v=>v.type==='xp'&&v.amount===190))
  move(h,s.exit);frame(game)
  assert.equal(s.phase,'hold');assert.equal(s.wave,1);assert.equal(s.boss,null)
  s.time=120.03;frame(game);assert.equal(s.wave,4);assert.equal(s.boss,null)
  frame(game);assert.equal(s.wave,5);assert.equal(s.boss.boss.stage,2)
  assert.ok(s.boss.z>170);damage(a);assert.equal(s.titansDown,3)
  assert.equal(s.fx.find(v=>v.type==='xp').amount,235)
  s.time=60.01;frame(game);assert.equal(s.wave,6);assert.equal(s.boss,null)
  assert.deepEqual(s.encounters,[true,true,true])
  assert.equal(a.sounds.filter(v=>v==='fall').length,3)
  game.command('restart')
  assert.deepEqual(s.encounters,[false,false,false]);assert.equal(s.titansDown,0)
  assert.equal(s.guardianSlain,false);assert.equal(s.lockedGear,-1)
}
console.log('All 6 district orders: lockdown, pin protection, XP, three encounters, reset passed')
{
  const a=make({...clear,barriers:[[55,55,.32,8,0,3]]})
  gear(a,0);gear(a,1);move(a.h,{x:54,z:55});frame(a.game)
  assert.equal(a.s.boss,null)
  assert.equal(a.s.found,2)
  gear(a,5);assert.equal(a.s.boss.boss.stage,0)
}
console.log('No triggering the lock through a wall')
function encounter(distance=11,stage=0){
  const a=make()
  a.game.summon(stage)
  const z=a.s.boss
  move(z,{x:0,z:-distance})
  z.boss.roar=0;z.yaw=0;z.rushCD=0
  return {...a,z}
}
{
  const a=encounter(),{game,h,s,z}=a
  frame(game)
  assert.equal(z.boss.assault,'投掷')
  const original={...z.boss.warning}
  game.command('pause')
  const timer=z.telegraph;frame(game,60)
  assert.equal(z.telegraph,timer)
  game.command('resume')
  frame(game,29,{...neutral,moveX:1,sprint:true})
  assert.deepEqual(z.boss.warning,original)
  const pose=bossPose(z)
  assert.ok(pose.armR.x<-2.7)
  const grip=gripPosition(z);assert.ok(grip.y>3)
  frame(game,22)
  assert.equal(s.rocks.length,0)
  const release=gripPosition(z)
  assert.ok(release.y>1.8 && release.y<grip.y,'Throw must travel from above head to the hand in front')
  frame(game)
  assert.equal(s.rocks.length,1)
  const rock=s.rocks[0]
  assert.deepEqual(rock.target,original)
  assert.deepEqual(rock.source,release)
  const position={x:rock.x,y:rock.y,z:rock.z}
  game.command('map');frame(game,60);assert.equal(rock.age,0)
  assert.deepEqual(position,{x:rock.x,y:rock.y,z:rock.z})
  game.command('resume')
  frame(game,15)
  assert.ok(rock.y>position.y)
  damage(a);assert.equal(s.boss,null);assert.equal(s.rocks.length,1)
  frame(game,26)
  assert.equal(s.rocks.length,0);assert.equal(h.hp,100)
  assert.ok(s.fx.some(v=>v.type==='smash'))
}
console.log('Committed aim, pausing, raised pose, arc, dodging and death after release passed')
{
  const a=encounter()
  frame(a.game,23);damage(a);frame(a.game,88)
  assert.equal(a.s.rocks.length,0);assert.equal(a.h.hp,100)
  assert.equal(a.sounds.includes('cast'),false)
}
for(let i=0;i<3;i++){
  const a=encounter(12,i)
  const health=[2980,4260,5740][i]
  assert.equal(a.z.hp,health)
  assert.equal(a.z.maxHp,health)
  frame(a.game,95)
  assert.equal(a.h.hp,100-[23,27,32][i])
  damage(a,health/2);frame(a.game)
  assert.equal(a.z.hp,health/2)
  assert.equal(a.s.boss,a.z)
  assert.equal(a.z.boss.rage,false)
  const b=encounter(2,i)
  frame(b.game)
  assert.equal(b.z.boss.assault,'重砸')
  frame(b.game,55)
  assert.equal(b.h.hp,100-[29,34,37][i])
  const c=encounter(2,i);frame(c.game)
  frame(c.game,51,{...neutral,moveX:1,sprint:true});assert.equal(c.h.hp,100)
  const d=encounter(9,i);damage(d,d.z.hp*.7);frame(d.game)
  assert.equal(d.z.boss.rage,true);check(d.z.boss.duration,(.87-.067*i)*.9)
}
console.log('Full and half health, pre-release interruption, cast/slam damage, evasion and rage thresholds passed')
{
  const a=encounter(62)
  damage(a,290);frame(a.game,149)
  check(a.z.hp,a.z.maxHp-290)
  assert.ok(Math.hypot(a.z.x,a.z.z)<27)
  assert.equal(a.s.boss,a.z)
  assert.equal(a.s.zombies.filter(v=>v.kind==='colossus').length,1)
}
for(const height of [.5,10]){
  const nav=new HarborNav({...clear,barriers:[[2,0,.14,9,Math.PI*.25,height]]})
  const origin={x:0,y:3,z:0},aim={x:7,z:0}
  const rock={...origin,source:origin,target:aim,age:0,travel:.64,extent:2.2,damage:23}
  let hit
  for(let i=0;i<60&&!hit;i++) hit=advanceRock(rock,1/60,nav)
  assert.ok(hit)
  if(height<1)check(hit.x,7)
  else {assert.ok(hit.x<2);assert.ok(hit.y>3)}
}
console.log('Rejoining with health preserved, rotated low/high cover collision passed')


// Repeat the actual junction encounter with the same coordinates and
// collection order as the native scene regression.
{
  const a=make(layout,7421), {game,s,h}=a
  gear(a,0);gear(a,1)
  assert.equal(s.found,2)
  gear(a,5)
  assert.equal(s.found,2);assert.equal(s.lockedGear,5)
  const first=s.boss
  game.command('pin',3)
  gear(a,3)
  assert.equal(s.found,2);assert.equal(s.target,5)
  assert.equal(s.boss,first);assert.ok(!s.gears[3].got)
  move(h,{x:0,z:0});move(first,{x:-6.76,z:2})
  s.zombies.splice(0,s.zombies.length,first)
  for(let n=0;n<160&&first.boss.assault!=='投掷';n++)frame(game)
  assert.equal(first.boss.assault,'投掷')
  assert.ok(first.telegraph>0 && first.boss.radius>2)
  frame(game,102)
  assert.equal(h.hp,77)
  for(let n=0;n<178&&first.boss.assault!=='重砸';n++)frame(game)
  assert.equal(first.boss.assault,'重砸')
  const mark={...first.boss.warning}
  frame(game,31)
  move(h,{x:5,z:2});frame(game,40)
  assert.deepEqual(first.boss.warning,mark)
  assert.equal(h.hp,77)
  damage(a);frame(game,4)
  assert.ok(s.guardianSlain);assert.equal(s.found,2)
  gear(a,5)
  assert.equal(s.found,3);assert.equal(s.lockedGear,-1)
  for(const id of [3,2,4])gear(a,id)
  assert.equal(s.phase,'return');assert.equal(s.boss.boss.stage,1)
  const second=s.boss
  move(h,s.exit);frame(game)
  assert.equal(s.boss,null);assert.ok(!s.zombies.includes(second))
  assert.equal(s.titansDown,1,'An escaped encounter cannot count as a kill')
  s.time=120.01;frame(game)
  const third=s.boss
  assert.equal(s.wave,5);assert.equal(third.boss.stage,2)
  s.time=60.01;frame(game)
  assert.equal(s.wave,6);assert.equal(s.boss,third)
  assert.deepEqual(s.encounters,[true,true,true])
}
console.log('Native order [0,1,5,3,2,4], throw, dodge, bridge transition and wave 5/6 identity passed')
{
  const layout={...clear,barriers:[[0,-1.1,4,.04,0,3]]}
  const a=make(layout)
  a.game.summon(0)
  const z=a.s.boss
  move(z,{x:0,z:-2.04})
  z.boss.roar=0;z.rushCD=0
  frame(a.game)
  assert.equal(z.boss.assault,'')
  a.game.smash({x:0,y:0,z:-1.36},2.8,31,false)
  assert.equal(a.h.hp,100,'Impact must not deal damage through a wall')
  a.game.smash({x:0,y:0,z:-.89},2.8,31,false)
  assert.equal(a.h.hp,69)
}
console.log('Wall blocks direct attacks and blast damage on the opposite side')

