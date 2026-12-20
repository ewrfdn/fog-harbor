// Node 24: node qa/gameplay-run.mjs [seeds...]
// Uses commands and controls only: no position, health, XP, gear or timer injection.
// --keys follows just the HUD route with 8-way keyboard directions, sprint and manual fire.
// --unpin follows automatic targeting. --far pins the most distant remaining gear.
// --engage fights the return encounter before proceeding and requires all three kills.
// --difficulty=0..3 selects the title preset. Use --observe to also report losses.
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { HarborGame } from '../src/game.ts'
const layout = JSON.parse(readFileSync(new URL('../../godot/assets/models/Layout.json',import.meta.url)))
const hypot = Math.hypot
const right = 15.4/hypot(6.25,15.4), back = 6.25/hypot(6.25,15.4)
const d = (a,b) => hypot(a.x-b.x,a.z-b.z)
const choices = { damage:6, fire_rate:5, hp_regen:8, max_hp:4, move_speed:2, shotgun_30s:3, gatling_30s:4 }
const circuit = [[-7,-5],[7,-5],[7,5],[-7,5]]
const skipTest = process.argv.includes('--observe')
const verbose = process.argv.includes('--verbose')
const pin = !process.argv.includes('--unpin')
const keys = process.argv.includes('--keys')
const far = process.argv.includes('--far')
const engage = process.argv.includes('--engage')
const difficulty = Number(process.argv.find(v=>v.startsWith('--difficulty='))?.split('=')[1] ?? 0)
assert.ok(Number.isInteger(difficulty) && difficulty>=0 && difficulty<4)
// Each candidate is a real WASD direction. Evaluate it with the same public
// wall queries as the minimap. Only controls are sent back to the simulation.
function dodge(g,input) {
  const s=g.state,h=s.hero,z=s.boss,b=z?.boss
  const rock=s.rocks[0]
  if (!rock && !b?.assault) return false
  const centre=rock ? rock.target : b.warning
  const radius=rock ? rock.extent : b.radius
  const eta=rock ? rock.travel-rock.age : z.telegraph+(b.assault==='投掷'?.6:0)
  const meters=6.35*(1+h.speedBonus)*Math.min(.76,eta)
  const sx=h.x-centre.x,sz=h.z-centre.z
  const fx=input.moveX*right+input.moveY*back, fz=-input.moveX*back+input.moveY*right
  const current=d(centre,h)
  if (current>radius+meters+.15) return false
  const reach=Math.min(meters,Math.max(0,-(sx*fx+sz*fz)/(fx*fx+fz*fz||1)))
  if (hypot(sx+fx*reach,sz+fz*reach)>radius+.31) return false
  let score=-Infinity,bestX=0,bestY=0
  for (let i=0;i<8;i++) {
    const x=Math.round(Math.cos(i*Math.PI/4)), y=Math.round(Math.sin(i*Math.PI/4))
    const len=hypot(x,y), dx=(x*right+y*back)/len, dz=(-x*back+y*right)/len
    const probe={x:h.x,z:h.z}
    g.nav.move(probe,dx*meters,dz*meters,.414)
    const distance=d(centre,probe)
    let weight=Math.min(distance,radius+1.15)*3 + d(probe,h)*.29
    if (distance>radius+.28) weight+=3
    if (distance<current) weight-=5
    for (const enemy of s.zombies) if (!enemy.dead && d(h,enemy)<meters+2) {
      const px=enemy.x-h.x,pz=enemy.z-h.z
      const t=Math.max(0,Math.min(meters,px*dx+pz*dz))
      weight-=Math.max(0,1.56-hypot(px-t*dx,pz-t*dz))*1.9
    }
    if (weight>score) {score=weight;bestX=x;bestY=y}
  }
  input.moveX=bestX
  input.moveY=bestY
  return true
}
// The second encounter can be escaped. In the optional combat run the pilot
// circles within rifle range instead, still using the regular controls.
function strafe(g,input) {
  const {hero:h,boss,exit}=g.state
  if (d(h,boss)>13 || !g.nav.open(h,boss,1.22)) return
  let best=-Infinity
  for(let i=0;i<8;i++){
    const mx=Math.round(Math.cos(i*Math.PI/4)),my=Math.round(Math.sin(i*Math.PI/4))
    const n=hypot(mx,my)
    const probe={x:h.x,z:h.z}
    g.nav.move(probe,2.5*(mx*right+my*back)/n,2.5*(my*right-mx*back)/n,.414)
    const tangent=((h.x-boss.x)*(probe.z-h.z)-(h.z-boss.z)*(probe.x-h.x))/d(h,boss)
    let score=d(h,probe)+.36*tangent-Math.abs(d(probe,boss)-7)
    if (d(probe,exit)<6 || !g.nav.open(probe,boss,1.22)) score-=9
    if (score>best) {best=score;input.moveX=mx;input.moveY=my}
  }
}
function test(seed) {
  const sounds = new Set()
  const g = new HarborGame(layout,{difficulty,auto:!keys,zoom:1,muted:false,high:true,volume:.56,help:true,route:true},name => sounds.add(name),seed)
  const s = g.state
  const h = s.hero
  const input = { moveX:0, moveY:0, sprint:false, fire:false, aimX:0, aimZ:-1 }
  const tiers = new Set(), variants = new Set(), weapons = new Set()
  const stages = new Set(), summons = new Set()
  let guarded=-1, unlocked=false, dodgeTicks=0
  const start = performance.now()
  let target, step = 0, lane = -1, time = 0
  let path = [], marched=0, low=h.hp, lastFound=-1, still=0, blocked=0, lastPhase='title'
  let peakFx=0,peakEnemies=0,lastAim=0,lastGoal=null
  g.command('start')
  for (let tick=0;tick<90000;tick++) {
    if (s.page==='won' || s.page==='lost') break
    if (s.page==='upgrade') {
      const ratings = s.choices.map(k=>k==='hp_regen' && h.regen>=.02 ? 4 : choices[k])
      g.command('perk',ratings.indexOf(Math.max(...ratings)))
      continue
    }
    assert.equal(s.page,'play')
    if (s.boss) {
      const stage=s.boss.boss.stage
      if (!summons.has(s.boss)) {
        summons.add(s.boss)
        assert.ok(!stages.has(stage),'Duplicate encounter '+stage)
        stages.add(stage)
        if (verbose) console.log('boss',stage,'spawned',s.phase,'at',s.elapsed.toFixed(2))
      }
      if (stage===0) {
        assert.equal(s.found,2)
        if (guarded<0) guarded=s.lockedGear
        assert.ok(guarded>=0)
        assert.equal(s.target,guarded)
        assert.ok(!s.gears[guarded].got)
      } else if (stage===1) {
        assert.equal(s.phase,'return')
        assert.equal(s.found,6)
      } else {
        assert.equal(s.phase,'hold')
        assert.ok(s.wave>=5)
      }
    }
    if (s.guardianSlain) unlocked=true
    if (s.found>=3) {
      assert.ok(unlocked && guarded>=0 && s.gears[guarded].got,'Third pickup before guardian death')
      assert.equal(s.lockedGear,-1)
    }
    if (h.hp<h.maxHp*.47 && h.kits>0) g.command('heal')
    if (s.found!==lastFound || s.phase!==lastPhase) {
      if (pin && s.phase==='hunt') {
        const choose = far ? s.gears.filter(g=>!g.got).sort((a,b)=>d(h,b)-d(h,a))[0].id : s.target
        g.command('pin',choose)
      }
      if (verbose) console.log('t',s.elapsed.toFixed(2),s.phase,'gears',s.found,'kills',s.kills,'hp',h.hp.toFixed(1),'lv',s.level,'at',h.x.toFixed(2),h.z.toFixed(2))
      lastFound=s.found
      lastPhase=s.phase
    }
    const duel=engage && s.phase==='return' && s.boss
    if (s.phase==='hold') {
      if (lane<0 || d(h,target)<1.6) {
        lane=(lane+1)%4
        target={x:s.deck.x+circuit[lane][0],z:s.deck.z+circuit[lane][1]}
      }
      tiers.add(s.wave)
    } else target=duel || s.destination
    if (keys && s.phase!=='hold' && !duel) {
      // Follow the exact polyline exposed to the player, including automatic target changes.
      path=s.route
      assert.ok(path.length>0 && d(path.at(-1),target)<1.45)
      step=0
      while (step+1<path.length && d(h,path[step+1])<d(h,path[step])) step++
      // Once the previous waypoint is the closest, aim for its successor.
      if (d(h,path[step])<.63) step++
    } else if (lastGoal!==target || tick>=time) {
      path=g.nav.route(h,target)
      assert.ok(path.length>0)
      lastGoal=target
      time=tick+66
      step=0
    }
    while (step<path.length && d(h,path[step])<.47) step++
    const q = step<path.length ? path[step] : target
    const dx = q.x-h.x, dz=q.z-h.z, dl=hypot(dx,dz)||1
    input.moveX=(dx*right-dz*back)/dl
    input.moveY=(dx*back+dz*right)/dl
    if (keys) {
      const direction = Math.round(Math.atan2(input.moveY,input.moveX)*4/Math.PI)
      input.moveX=Math.round(Math.cos(direction*Math.PI/4))
      input.moveY=Math.round(Math.sin(direction*Math.PI/4))
    }
    if (tick>=lastAim) {
      lastAim=tick+4
      let best=Infinity
      for (const z of s.zombies) {
        variants.add(z.model)
        if (z.dead) continue
        const dd=d(h,z), score=dd*(z.kind==='runner'?.81:1)
        if (dd>17 || score>=best || !g.nav.open(h,z,1.22)) continue
        best=score
        input.aimX=z.x-h.x
        input.aimZ=z.z-h.z
      }
      if (best===Infinity) { input.aimX=dx;input.aimZ=dz }
      if (keys) {
        input.fire=best!==Infinity
        input.sprint=!input.fire && h.stamina>15 && s.phase!=='hold'
      }
    }
    if (duel) strafe(g,input)
    if (dodge(g,input)) dodgeTicks++
    weapons.add(h.weapon)
    const ox=h.x,oz=h.z
    g.step(1/60,input)
    const moved=hypot(h.x-ox,h.z-oz)
    marched+=Math.min(moved,.21)
    low=Math.min(low,h.hp)
    if (moved<.025) still++
    else still=0
    if (still>80) {
      blocked++
      still=0
      if (verbose) console.log("stuck",h.x,h.z,"goal",target.x,target.z,"next",q.x,q.z)
    }
    peakFx=Math.max(peakFx,s.fx.length)
    peakEnemies=Math.max(peakEnemies,s.zombies.length)
  }
  console.log({seed,page:s.page,time:+s.elapsed.toFixed(2),gears:s.found,hp:+h.hp.toFixed(1),minHp:+low.toFixed(1),level:s.level,kills:s.kills,metres:Math.round(marched),stuck:blocked,waves:tiers.size,models:variants.size,bosses:stages.size,titansDown:s.titansDown,dodgeTicks,weapons:weapons.size,sounds:sounds.size,peakFx,peakEnemies,ms:Math.round(performance.now()-start)})
  if (!skipTest) {
    assert.equal(s.page,'won')
    assert.equal(s.found,6)
    assert.equal(blocked,0,'Unable to advance for more than 80 frames')
    assert.equal(s.time,0)
    assert.equal(tiers.size,6)
    assert.equal(variants.size,8)
    assert.ok(variants.has('Colossus'))
    assert.deepEqual([...stages],[0,1,2])
    assert.deepEqual(s.encounters,[true,true,true])
    assert.equal(summons.size,3)
    assert.ok(s.titansDown>=1 && s.titansDown<=3)
    if (engage) assert.equal(s.titansDown,3,'All three encounters must end in combat')
    assert.ok(dodgeTicks>0,'Expected movement away from a committed attack')
    assert.ok(sounds.has('colossus') && sounds.has('fall'))
    assert.ok(s.kills>100 && s.level>4 && s.hero.hp>0)
    assert.ok(sounds.has('win'))
  }
  g.command('restart')
  assert.equal(g.state,s)
  assert.equal(s.page,'play')
  assert.equal(s.hero.hp,100)
  assert.equal(s.found,0)
  assert.equal(s.time,1080)
  assert.equal(s.boss,null)
  assert.equal(s.rocks.length,0)
  assert.equal(s.lockedGear,-1)
  assert.equal(s.guardianSlain,false)
  assert.deepEqual(s.encounters,[false,false,false])
  assert.equal(s.titansDown,0)
}
const seeds = process.argv.slice(2).filter(v=>!v.startsWith('--')).map(Number)
for (const seed of seeds.length?seeds:[42]) test(seed)

