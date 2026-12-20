// Deterministic isolated branch checks. For a complete uninterrupted walk,
// use gameplay-run.mjs alongside these fixture-based regression tests.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { HarborGame } from '../src/game.ts'
import { HarborNav, region } from '../src/nav.ts'
import { perks, scorecard } from '../src/contract.ts'
const layout = JSON.parse(readFileSync(new URL('../../godot/assets/models/Layout.json',import.meta.url)))
const xy = a => ({x:a.at(-2), z:a.at(-1)})
const make = (seed=42,sound=()=>{},auto=false) =>
  new HarborGame(layout,{auto,muted:false,volume:.65,high:true,route:true,help:true,zoom:1},sound,seed)
const dt = 1/60
const still = { moveX:0, moveY:0, sprint:false, fire:false, aimX:0, aimZ:0 }
const tick = (g,n,input=still) => { for (let i=0;i<n;i++) g.step(dt,input) }
const near = (x,y,tol=1e-7) => assert.ok(Math.abs(x-y)<tol,x+' not near '+y)
const d = (a,b) => Math.hypot(a.x-b.x,a.z-b.z)
const step = (g,input={}) => g.step(dt,{...still,...input})
const go = (h,p) => {h.x=p.x;h.z=p.z}
const config = make(393)
const nav = config.nav
const points = [xy(layout.start),...layout.gears.map(xy),xy(layout.exits[0])]
const seen = new Set()
for (const [id,x,z] of layout.gears) assert.equal(region({x,z}),id)
for (const [id,x,z] of layout.rooms) assert.equal(nav.interior({x,z}),id)
assert.equal(nav.interior(points[0]),-1)
assert.equal(nav.route(points[0],xy(layout.defence)).length,0)
let routes=0,edges=0
for (const from of points) {
  for (const to of points) {
    const path = nav.route(from,to)
    assert.ok(path.length>0)
    assert.ok(d(path[0],from)<1.45)
    assert.ok(d(path.at(-1),to)<1.45)
    routes++
    for (let i=1;i<path.length;i++) {
      const a=path[i-1],b=path[i]
      const key=(((a.x*10+2000)*5000+(a.z*10+1600))*5000+(b.x*10+2000))*5000+(b.z*10+1600)
      if (seen.has(key)) continue
      seen.add(key)
      assert.ok(d(a,b)<1.132)
      const probe={...a}
      nav.move(probe,b.x-a.x,b.z-a.z,.605)
      assert.ok(d(probe,b)<1e-7,'Blocked map edge '+JSON.stringify([a,b,probe]))
      assert.ok(nav.open(a,b,.52))
      edges++
    }
  }
}
for (const item of layout.supplies) {
  const p=xy(item)
  const start=p.z>170?xy(layout.defence):points[0]
  assert.ok(nav.route(start,p).length)
}
const coverage=make(9)
for(let i=0;i<150;i++) {
  const s=coverage.state
  assert.equal(s.gears.length,6)
  assert.deepEqual(s.gears.map(g=>g.id),[0,1,2,3,4,5])
  assert.ok(s.gears.every(g=>!g.got))
  coverage.command('restart')
}
console.log('navigation',routes,'ordered routes,',edges,'unique edges, all caches, all rooms')

const scene = {
  ...layout,barriers:[[1,0,.2,5,0,.99],[3,0,.3,6,Math.PI/4,2.2],[0,5,8,.2,0,3]],
}
const lane = new HarborNav(scene)
assert.equal(lane.open({x:0,z:0},{x:2,z:0},.3),false)
assert.equal(lane.open({x:0,z:0},{x:2,z:0},1.22),true)
assert.equal(lane.open({x:0,z:0},{x:7,z:0},1.22),false)
near(lane.ray(0,0,8,0,.3),.9/8)
near(lane.ray(0,0,8,0,1.22),(3-.15*Math.SQRT2)/8)
const probe={x:0,z:0}
assert.equal(lane.move(probe,9,0,.414,{x:1,z:0}),true)
near(probe.x,.9-.414,2e-5)
lane.move(probe,.3,1,.414)
near(probe.z,1)
const probe2={x:0,z:0}
lane.move(probe2,0,12,.414)
near(probe2.z,4.9-.414,2e-5)
console.log('oriented collider movement, height-aware line of sight, swept rays')

const menu=make(83), u=menu.state, settings=u.settings
const action = (name,page,value) => { menu.command(name,value);assert.equal(u.page,page) }
tick(menu,240);assert.equal(u.elapsed,0)
action('controls','controls');action('back','title')
action('options','options');action('back','title');action('start','play')
assert.equal(u.zombies.length,6)
assert.equal(u.time,1080)
action('map','map')
const manual=(u.target+3)%6
action('pin','map',manual);assert.equal(u.target,manual)
action('pin','map',-1);assert.equal(u.pinned,-1)
action('pin','map',99);assert.equal(u.pinned,-1)
const snapshot=JSON.stringify(u)
tick(menu,1234,{...still,moveX:1,sprint:true,fire:true})
assert.equal(JSON.stringify(u),snapshot)
action('map','play');action('pause','pause');action('controls','controls');action('back','pause')
action('options','options');action('back','pause');action('confirm','confirm');action('back','pause')
action('resume','play')
action('heal','play');assert.equal(u.hero.kits,1)
u.hero.hp=8
action('heal','play');assert.equal(u.hero.hp,68);assert.equal(u.hero.kits,0)
action('pause','pause');action('confirm','confirm');action('title','title')
assert.equal(u,menu.state);assert.equal(u.settings,settings)
action('start','play')
const spawn = xy(layout.start)
near(d(u.hero,spawn),0)
step(menu,{moveX:1,sprint:true,fire:true,aimX:1})
near(d(u.hero,spawn),6.35*1.58*dt)
assert.ok(u.hero.x>spawn.x && u.hero.z<spawn.z)
near(u.hero.stamina,100-29*dt)
assert.equal(u.shots.length,0)
step(menu,{fire:true,aimX:1})
assert.ok(u.hero.flash>0);assert.equal(u.shots.length,1)
near(u.hero.yaw,Math.PI/2)
step(menu);near(u.hero.yaw,Math.PI/2)
console.log('commands, pause, preservation on restart, controls, medicine, sprint interlock')

const fail=make(12), f=fail.state
fail.command('start')
tick(fail,60*70)
assert.equal(f.page,'lost')
assert.equal(f.hero.hp,0)
assert.match(f.lostReason,/感染者/)
const elapsed=f.elapsed
tick(fail,8);near(f.elapsed,elapsed)
fail.command('restart')
assert.equal(f.page,'play')
assert.equal(f.hero.hp,100)
assert.equal(f.time,1080)
go(f.hero,f.exit)
step(fail);assert.equal(f.phase,'hunt')
assert.match(f.msg,/闸机仍锁定/)
f.time=.5
tick(fail,29)
assert.equal(f.page,'play')
step(fail)
assert.equal(f.page,'lost')
assert.equal(f.time,0)
assert.equal(f.timedOut,true)
assert.match(f.lostReason,/未能在 18 分钟内收齐零件/)
fail.command("restart")
assert.equal(f.timedOut,false)
f.found=6;f.phase="return";f.time=dt
step(fail)
assert.equal(f.page,"lost")
assert.equal(f.timedOut,false)
assert.match(f.lostReason,/未能及时抵达直升机撤离点/)
fail.command('back')
assert.equal(f.page,'title')
assert.equal(f,fail.state)
console.log('both failure conditions, locked exit, exact expiry, return to menu')

const all=make(3), s=all.state
all.command('start')
for (const perk of perks) {
  all.gain(s.xpNeeded)
  step(all)
  assert.equal(s.page,'upgrade')
  assert.equal(new Set(s.choices).size,3)
  assert.ok(s.choices.every(id=>perks.includes(id)))
  const t=s.time
  tick(all,120)
  assert.equal(s.time,t)
  all.command('pause')
  all.command('perk',8)
  assert.equal(s.page,'upgrade')
  s.choices[0]=perk
  all.command('perk',0)
  assert.equal(s.page,'play')
  if (perk==='shotgun_30s' || perk==='gatling_30s') {
    assert.equal(s.hero.weaponTime,30)
    step(all,{fire:true,aimX:-1})
    assert.equal(s.shots.length,perk==='shotgun_30s' ? 8 : 1)
    s.shots.length=0
  }
}
near(s.hero.damageBonus,.10);near(s.hero.fireBonus,.125);near(s.hero.maxHp,110)
near(s.hero.regen,.01);near(s.hero.speedBonus,.05)
s.hero.weaponTime=.01
step(all)
assert.equal(s.hero.weapon,'rifle')
all.gain(s.xpNeeded*3)
step(all)
assert.equal(s.page,'upgrade')
all.command('perk',0)
assert.equal(s.page,'upgrade')
while (s.page==='upgrade') all.command('perk',0)
console.log('all seven perks, chained upgrades, time freeze, volley count, weapon timeout')

const aimGame=make(303)
aimGame.command('start')
const a=aimGame.state
go(a.hero,{x:0,z:0})
a.zombies.length=0
aimGame.spawn('walker',{x:0,z:4.2})
aimGame.spawn('runner',{x:0,z:.81})
const [rear,front]=a.zombies
step(aimGame,{aimZ:1,fire:true})
assert.equal(front.hp,9)
assert.equal(rear.hp,52)
tick(aimGame,9)
assert.equal(rear.hp,52)
const testWall = new HarborGame({...layout,barriers:[[0,1.5,4,.023,0,3]]},a.settings,()=>{},55)
testWall.command('start')
go(testWall.state.hero,{x:0,z:0})
testWall.state.zombies.length=0
testWall.spawn('brute',{x:0,z:2.37})
const brute=testWall.state.zombies[0]
step(testWall,{aimZ:1,fire:true})
assert.equal(testWall.state.shots.length,0)
assert.equal(brute.hp,brute.maxHp)
assert.equal(testWall.state.fx[0].type,'spark')
console.log('point-blank hit sorting, no tunnelling through thin cover')


const sample = Object.create(null)
const rates = make(121,name=>{sample[name]=(sample[name]||0)+1},true)
rates.command('start')
rates.state.zombies.length=0
// The shutter start lies within a guard trigger for some seeds.
// Use the isolated four-way junction for sustained-fire and clock fixtures.
go(rates.state.hero,{x:0,z:0})
rates.nextSpawn=Infinity
for (const [weapon,count] of [['rifle',112],['shotgun',53],['gatling',372]]) {
  rates.equip(weapon)
  tick(rates,60*20)
  assert.equal(sample[weapon],count)
}
rates.state.settings.muted=true
tick(rates,60)
assert.equal(sample.gatling,372)
rates.state.settings.muted=false
tick(rates,60*9)
assert.equal(rates.state.hero.weapon,'rifle')
console.log('weapon cadence, audio mute, automatic fallback')

const clock = make(223)
clock.command('start')
clock.state.zombies.length=0
go(clock.state.hero,{x:0,z:0})
clock.nextSpawn=Infinity
tick(clock,60*1080-1)
assert.equal(clock.state.page,'play')
near(clock.state.time,1/60)
step(clock)
assert.equal(clock.state.time,0)
assert.equal(clock.state.page,'lost')
const boarding = make(13)
boarding.command('start')
const bs=boarding.state
bs.gears.forEach(v=>{v.got=true})
bs.found=6
bs.phase='return'
go(bs.hero,bs.exit)
step(boarding)
assert.equal(bs.phase,'hold')
assert.equal(bs.time,360)
assert.equal(bs.wave,1)
assert.equal(bs.zombies.length,0)
near(d(bs.hero,bs.deck),0)
boarding.nextSpawn=Infinity
for (let i=2;i<=6;i++) {
  tick(boarding,60*60)
  assert.equal(bs.wave,i)
  near(bs.time,60*(7-i))
  if (i===5) {
    assert.equal(bs.boss.boss.stage,2)
    assert.equal(bs.boss.hp,5740)
    assert.deepEqual(bs.encounters,[false,false,true])
    // Keep this fixture isolated to the timer and to one summon per wave.
    // The full encounter and normal combat are checked separately.
    boarding.damage(bs.boss,{damage:1e4,dx:1,dz:0,style:'rifle',yaw:Math.PI/2})
    assert.equal(bs.titansDown,1)
  } else assert.equal(bs.boss,null)
}
tick(boarding,60*60-1)
assert.equal(bs.page,'play')
step(boarding)
assert.equal(bs.page,'won')
assert.equal(scorecard(bs).total,14000+bs.kills*100+bs.titansDown*2500)
assert.equal(scorecard({...bs,phase:'lost',wave:4,found:5,titansDown:1,kills:100}).total,19000)
assert.equal(bs.time,0)
console.log('full 64,800-tick search and 21,600-tick defence clocks')

const boss = make(812)
boss.command('start')
go(boss.state.hero,{x:0,z:0})
boss.state.zombies.length=0
boss.nextSpawn=Infinity
boss.spawn('brute',{x:0,z:-6})
const b=boss.state.zombies[0]
b.rushCD=0
step(boss)
assert.ok(b.telegraph>.75 && b.telegraph<.81)
near(b.rush.x,0)
near(b.rush.z,1)
go(boss.state.hero,{x:2.27,z:0})
tick(boss,90)
assert.equal(boss.state.hero.hp,100)
assert.ok(b.z>2 && b.rushLeft>0,'charge direction must stay locked')
const behind=make(131)
behind.command('start')
go(behind.state.hero,{x:0,z:0})
behind.state.zombies.length=0
behind.spawn('brute',{x:0,z:1.09})
behind.state.zombies[0].rushLeft=.31
behind.state.zombies[0].rush={x:0,z:1}
step(behind)
assert.equal(behind.state.hero.hp,100)
const shove=make(553)
shove.command('start')
go(shove.state.hero,{x:0,z:0})
shove.state.zombies.length=0
shove.spawn('brute',{x:0,z:-1.12})
shove.state.zombies[0].rushLeft=.31
shove.state.zombies[0].rush={x:0,z:1}
step(shove)
near(shove.state.hero.hp,100-24*1.19)
console.log('locked charge, dodge, facing and rush damage')

const melee = new HarborGame({...layout,barriers:[[0,.5,2,.023,0,1.31]]},a.settings,()=>{},55)
melee.command('start')
go(melee.state.hero,{x:0,z:0})
melee.state.zombies.length=0
melee.spawn('walker',{x:0,z:.991})
tick(melee,16)
near(melee.state.hero.hp,100)
assert.equal(melee.state.zombies[0].windup,0)
const bag=make(17)
bag.command('start')
bag.state.zombies.length=0
const pack=bag.state.packs.find(p=>!p.kind)
bag.state.hero.kits=3
go(bag.state.hero,pack)
step(bag)
assert.equal(pack.used,false)
assert.equal(bag.state.hero.kits,3)
bag.state.hero.hp=10
bag.command('heal')
step(bag)
assert.equal(bag.state.hero.kits,3)
assert.equal(pack.used,true)
console.log('melee occlusion and medical kit capacity')

