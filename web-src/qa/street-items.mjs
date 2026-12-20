// Node 24: node qa/street-items.mjs
// The first case repeats the real street_test.gd encounter. Small isolated
// fixtures below it test collision order, cover and the blast thresholds.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { HarborGame } from '../src/game.ts'
import { advanceRock } from '../src/colossus.ts'

const layout=JSON.parse(readFileSync(new URL('../../godot/assets/models/Layout.json',import.meta.url)))
const idle={moveX:0,moveY:0,sprint:false,fire:false,aimX:0,aimZ:0}
const dt=1/60
const dist=(p,q)=>Math.hypot(p.x-q.x,p.z-q.z)
const go=(p,q)=>{p.x=q.x;p.z=q.z}
const near=(a,b,tol=1e-6)=>assert.ok(Math.abs(a-b)<tol,a+' differs from '+b)
function make(world=layout,seed=71){
  const audio=[]
  const g=new HarborGame(world,{auto:false,muted:false,volume:.65,zoom:1,route:true,high:true,help:true},
                         name=>audio.push(name),seed)
  g.command('start')
  const s=g.state,h=s.hero
  s.zombies.length=0
  g.nextSpawn=Infinity
  // No unrelated ambushes during the fixture.
  for(const gear of s.gears)g.guarded.add(gear.id)
  const frames=(n,input=idle)=>{for(let i=0;i<n;i++)g.step(dt,input)}
  const shoot=p=>frames(1,{...idle,fire:true,aimX:p.x-h.x,aimZ:p.z-h.z})
  function target(kind,x,z){
    g.spawn(kind,{x,z})
    const actor=s.zombies.at(-1)
    actor.speed=1e-8
    actor.rushCD=actor.cooldown=30
    return actor
  }
  return {g,s,h,audio,frames,shoot,target}
}
const fixture=(props,barriers=[])=>make({...layout,start:[0,0],props,barriers,supplies:[]})

{
  const {g,s,h,audio,frames,shoot,target}=make()
  assert.equal(s.props.length,layout.props.length)
  const [drum,pair,cache,nearby]=s.props
  assert.deepEqual([drum.kind,pair.kind,cache.kind],['barrel','barrel','crate'])
  assert.equal(cache.payload,1)
  const count=s.packs.length
  assert.ok(dist(h,drum)>7 && dist(h,drum)<8)
  const walker=target('walker',drum.x,drum.z+1.4)
  const brute=target('brute',pair.x-1.2,pair.z)
  frames(27)
  shoot(drum)
  assert.equal(h.shotNumber,1)
  assert.equal(s.shots.length,1)
  assert.equal(s.streaks.length,1)
  near(s.streaks[0].reach,dist(h,drum)-.425,.019)
  assert.equal(drum.fuse,-1,'The immediate luminous tracer has no damage of its own')
  frames(7)
  assert.equal(s.shots.length,0)
  assert.ok(s.fx.some(f=>f.type==='strike'))
  assert.ok(drum.fuse>0 && drum.fuse<.084 && !drum.spent)
  assert.equal(pair.fuse,-1)
  g.command('pause')
  const snapshot=JSON.stringify(s)
  frames(20)
  assert.equal(JSON.stringify(s),snapshot,'Pause freezes both fuse and visible streak')
  g.command('resume')
  frames(6)
  assert.ok(drum.spent && !pair.spent && pair.fuse>0)
  assert.equal(drum.fuse,-1)
  assert.ok(s.shake>0)
  frames(20)
  assert.ok(drum.spent && pair.spent && drum.age>pair.age)
  assert.ok(walker.dead && brute.dead)
  assert.equal(s.kills,2)
  assert.equal(s.fx.filter(f=>f.type==='xp').length,2)
  assert.equal(h.hp,100)
  assert.equal(audio.filter(name=>name==='barrel').length,2)
  frames(84)
  assert.equal(s.streaks.length,0)
  shoot(cache)
  frames(25)
  assert.ok(cache.spent)
  assert.equal(s.packs.length,count+1)
  assert.equal(s.packs.at(-1).kind,1)
  assert.equal(s.packs.at(-1).used,false)
  go(h,cache);frames(5)
  assert.equal(h.weapon,'shotgun')
  assert.ok(h.weaponTime>29.8 && h.weaponTime<=30)
  assert.ok(s.packs.at(-1).used)
  go(h,{x:nearby.x-2,z:nearby.z})
  g.lightFuse(nearby,.084)
  frames(9)
  assert.ok(h.hp<99)
  const after=h.hp
  frames(18)
  assert.equal(h.hp,after,'Invulnerability must cover the immediate second blast')
  g.command('restart')
  assert.equal(s.packs.length,count)
  assert.equal(s.hero.weapon,'rifle')
  assert.ok(s.props.every(p=>!p.spent && p.fuse===-1 && p.age===0))
  assert.equal(s.streaks.length,0)
  console.log('Actual street:',s.props.length,'objects, finite travel, pause, linked explosions, kills, weapon and reset passed')
}

{
  // The first unbroken barrel blocks the round and the navigation grid.
  // Behind it the target is outside the lethal radius of the blast.
  const {g,s,h,frames,shoot,target}=fixture([[0,0,4.8,0]])
  const barrel=s.props[0]
  const actor=target('walker',0,12.14)
  assert.equal(g.nav.nearest(barrel.x,barrel.z,0),null)
  shoot(barrel)
  const cutoff=s.streaks[0].reach
  near(cutoff,4.8-.425,.006)
  frames(15)
  assert.equal(actor.hp,actor.maxHp)
  assert.ok(barrel.spent)
  assert.ok(g.nav.nearest(barrel.x,barrel.z,0))
  const firstHealth=h.hp
  shoot(actor)
  assert.ok(s.streaks.at(-1).reach>11)
  frames(17)
  assert.equal(actor.hp,actor.maxHp-30)
  assert.equal(h.hp,firstHealth)
  assert.equal(s.kills,0)
  g.command('restart')
  assert.equal(g.nav.nearest(barrel.x,barrel.z,0),null)
}
{
  const {s,frames,shoot,target}=fixture([[0,0,3.5,0]])
  const enemy=target('walker',0,1.2)
  shoot(s.props[0])
  near(s.streaks[0].reach,1.2-.413,.005)
  assert.equal(enemy.hp,22)
  frames(18)
  assert.equal(s.props[0].fuse,-1)
  assert.ok(!s.props[0].spent)
}
console.log('Front-most collision, charred barrel pass-through and restored navigation passed')

for(const kind of [1,2,3]){
  const {g,s,h,frames,shoot,audio}=fixture([[kind,0,4,0]])
  const p=s.props[0]
  g.equip('shotgun')
  shoot(p)
  assert.equal(s.streaks.length,8)
  frames(12)
  assert.ok(p.spent)
  assert.equal(s.packs.length,1,'A pellet fan must not duplicate its payload')
  assert.equal(s.packs[0].kind,kind-1)
  assert.equal(audio.filter(name=>name==='crates').length,1)
  assert.equal(h.hp,100)
  frames(15)
  shoot(p);frames(16)
  assert.equal(s.packs.length,1)
  g.equip('rifle')
  go(h,p);frames(1)
  assert.equal(s.packs[0].used,true)
  if(kind===1)assert.equal(h.kits,2)
  else assert.equal(h.weapon,kind===2?'shotgun':'gatling')
}
{
  // A destroyed crate must never reopen a cell held by another prop or wall.
  const {g,s,frames,shoot}=fixture([[2,0,4.8,0],[0,1.6,4.8,0]],[[-.8,4.8,.13,.13,0,3]])
  shoot(s.props[0]);frames(14)
  assert.ok(s.props[0].spent && !s.props[1].spent)
  assert.ok(g.nav.nearest(0,4.8,0))
  assert.equal(g.nav.nearest(.8,4.8,0),null)
  assert.equal(g.nav.nearest(-.8,4.8,0),null)
}
console.log('All crate payloads, single drop per volley and overlapping obstacles passed')


for(const angle of [0,.32]){
  const props=[[0,0,3,0],[0,-1.48,0,0],[2,1.2,.26,0]]
  const {g,s,h,frames,shoot,target}=fixture(props,[[0,1.5,10,.02,angle,3]])
  const [barrel,pair,cache]=s.props
  const ally=target('walker',-.74,.61)
  shoot(barrel)
  assert.ok(s.streaks[0].reach<1.53)
  assert.equal(s.shots.length,0)
  assert.ok(s.fx.some(v=>v.type==='strike' && v.z<1.53))
  frames(19)
  assert.equal(barrel.fuse,-1);assert.equal(barrel.spent,false)
  g.lightFuse(barrel,.084);frames(24)
  assert.ok(barrel.spent)
  assert.ok(!pair.spent && pair.fuse===-1)
  assert.ok(!cache.spent && cache.fuse===-1)
  assert.equal(h.hp,100)
  assert.equal(ally.hp,ally.maxHp)
  assert.equal(s.kills,0)
}
{
  const {s,frames,shoot}=fixture([[0,0,5,0]],[[0,2.5,6,.02,0,.72]])
  shoot(s.props[0]);frames(16)
  assert.ok(s.props[0].spent,'Rifle clears low cover at muzzle height')
}
console.log('Thin and angled walls block fire, blast injury and propagation, waist-high cover can be shot over')

for(const [kind,range] of [[0,4.38],[3,3.17]]){
  for(const delta of [-.001,.001]){
    const {g,s,frames}=fixture([[0,0,8,0],[kind,range+delta,8,0]])
    g.lightFuse(s.props[0],.084)
    frames(24)
    assert.equal(s.props[1].spent,delta<0)
    assert.equal(s.packs.length,kind && delta<0 ? 1 : 0)
  }
}
for(const d of [1.08,2.95,5.119,5.12,5.121,8]){
  const {g,s,h,frames}=fixture([[0,0,d,0]])
  g.lightFuse(s.props[0],.084)
  frames(7)
  const t=(d-.64)/(5.12-.64)
  near(h.hp,d<5.12 ? 100-(8+37*(1-t*t*(3-2*t))) : 100)
}
{
  const {g,s,h,frames}=fixture([[0,0,1.35,0]])
  h.hp=10
  g.lightFuse(s.props[0],.084)
  frames(7)
  assert.equal(s.page,'lost')
  assert.equal(h.hp,0)
}
console.log('Separate chain distances, continuous friendly-fire falloff, safety radius and lethal blast passed')

{
  const {s,h,frames,shoot}=fixture([[0,0,4.8,0]])
  const aim={...idle,moveX:-6.25/Math.hypot(6.25,15.4),moveY:15.4/Math.hypot(6.25,15.4)}
  frames(46,aim)
  near(h.z,4.8-.425-.414,1e-5)
  shoot(s.props[0]);frames(8)
  assert.ok(s.props[0].spent)
  frames(22,aim)
  assert.ok(h.z>5.7,'A spent drum no longer stops movement')
}
{
  // The heavy rock follows the same permanent-cover layer as the Godot
  // projectile. Passing over a drum in flight must not create a bullet hit.
  const {g,s}=fixture([[0,0,3,0]])
  const source={x:0,z:0,y:2.3},target={x:0,z:6}
  const rock={...source,source,target,age:0,travel:.60,extent:2.24,damage:23}
  let landed
  for(let i=0;i<42&&!landed;i++)landed=advanceRock(rock,dt,g.nav)
  assert.deepEqual(landed,{x:0,y:0,z:6})
  assert.ok(!s.props[0].spent && s.props[0].fuse<0)
}
{
  // Environmental kills use the normal boss death and gear-unlock path.
  const {s,g,frames}=fixture([[0,0,7,0]])
  s.gears[0].got=s.gears[1].got=true
  s.found=2
  s.pinned=s.lockedGear=2
  assert.ok(g.summon(0))
  const z=s.boss
  go(z,{x:0,z:8.54})
  z.hp=130
  g.lightFuse(s.props[0],.084);frames(8)
  assert.equal(s.kills,1)
  assert.equal(s.titansDown,1)
  assert.equal(s.boss,null)
  assert.equal(s.guardianSlain,true)
  assert.equal(s.lockedGear,2)
  assert.equal(s.fx.find(v=>v.type==='xp').amount,145)
}
console.log('Walk collision release, airborne rock and environmental boss kill passed')

