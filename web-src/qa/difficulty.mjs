// Node 24: node qa/difficulty.mjs
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {HarborGame} from '../src/game.ts'
const layout=JSON.parse(readFileSync(new URL('../../godot/assets/models/Layout.json',import.meta.url)))
const settings={auto:false,muted:true,volume:.56,zoom:1,route:true,help:true,high:true}
const game=new HarborGame(layout,settings,()=>{},42)
const s=game.state
const near=(n,expected)=>assert.ok(Math.abs(n-expected)<1e-7,n+' != '+expected)
const stock=()=>[s.packs.length,s.props.filter(o=>o.kind==='crate').length,s.props.filter(o=>o.kind==='barrel').length]
const rounds=[
  // HP, opening, singles x10, hunt cap, wave 6 cap, loose items, crates, starting kits
  [1,   6,10,25,44,37,32,1],
  [1.5, 7,12,30,53,37,32,1],
  [2,   9,15,38,66,19,16,1],
  [2,   9,15,38,66, 0, 0,0],
]
function checkEnemies(mult,progress,cap){
  for(const [kind,hp] of Object.entries({walker:52,runner:39,brute:198})){
    game.spawn(kind,{x:s.hero.x+8,z:s.hero.z})
    const z=s.zombies.at(-1)
    near(z.hp,hp*(1+progress*.58)*mult)
    assert.equal(z.maxHp,z.hp)
    if(kind==='runner')near(z.speed,6.35*1.5)
  }
  for(let i=0;i<130;i++)game.spawnTick()
  assert.equal(s.zombies.length,cap)
}
for(const [tier,[mult,opening,singles,hunt,hold,packs,crates,kits]] of rounds.entries()){
  // Choose after construction, mirroring the title screen. Reuse one game
  // across all tiers to catch retained obstacles or fractional spawn credit.
  s.settings.difficulty=tier
  game.command('start')
  assert.equal(s.zombies.length,opening)
  assert.equal(new Set(s.zombies.map(z=>[z.x,z.z].join(','))).size,opening)
  assert.equal(s.gears.length,6)
  assert.deepEqual(stock(),[packs,crates,89])
  assert.equal(s.hero.kits,kits)
  const first={x:45.69,z:-6.61}
  assert.equal(!!game.nav.nearest(first.x,first.z,0),tier===3)
  assert.equal(Array.from({length:10},()=>game.scaledBatch(1)).reduce((a,b)=>a+b),singles)
  const h=s.hero
  h.hp=60
  for(let i=0;i<3;i++)for(const id of ['max_hp','damage','move_speed','fire_rate','hp_regen'])game.upgrade(id)
  assert.deepEqual([h.maxHp,h.hp],[130,90])
  near(h.speedBonus,.15)
  near(h.regen,.03)
  for(const [arm,dmg,rate] of [['rifle',30,5.6],['shotgun',39,2.65],['gatling',24.6,18.6]]){
    game.equip(arm)
    game.fire(0)
    near(s.shots.at(-1).damage,dmg*1.3)
    near(game.fireDelay,1/(rate*1.375))
  }
  checkEnemies(mult,0,hunt)
  for(const [i,hp] of [2980,4260,5740].entries()){
    if(i===2){
      h.hp=30
      h.kits=0
      game.board()
      assert.equal(h.hp,h.maxHp)
      assert.equal(h.kits,kits)
      s.time=54
      game.defend()
      assert.equal(s.wave,6)
    }else assert.ok(game.summon(i))
    assert.equal(s.boss.hp,hp*mult)
    assert.equal(s.boss.maxHp,hp*mult)
  }
  checkEnemies(mult,.52+.079*6,hold)
  game.command('restart')
  assert.equal(s.zombies.length,opening)
  assert.deepEqual(stock(),[packs,crates,89])
  assert.equal(s.hero.maxHp,100)
  assert.equal(s.hero.kits,kits)
  console.log('Tier',tier,'passed. Opening / hunt cap / wave 6 cap',opening,hunt,hold,'packs / crates',packs,crates)
  game.command('title')
}
settings.difficulty=0
game.command('start')
assert.deepEqual(stock(),[37,32,89])
assert.equal(s.hero.kits,1)

// On an open lane, compare actual travel in one second, including a late
// red runner chasing a hero who has already taken speed upgrades.
const lane=new HarborGame({...layout,start:[0,0],barriers:[],props:[],supplies:[]},settings,()=>{},7)
lane.command('start')
const {hero,zombies}=lane.state
zombies.length=0
const walk={moveX:1,moveY:0,aimX:0,aimZ:1,sprint:false,fire:false}
for(let i=0;i<60;i++)lane.moveHero(1/60,walk)
const walked=Math.hypot(hero.x,hero.z)
near(walked,6.35)
for(let i=0;i<60;i++)lane.moveHero(1/60,{...walk,sprint:true})
near(Math.hypot(hero.x,hero.z)-walked,walked*1.58)
lane.upgrade('move_speed')
lane.state.elapsed=1070
lane.spawn('runner',{x:hero.x,z:hero.z+16})
for(let i=0;i<60;i++)lane.advanceEnemies(1/60)
near(hero.z+16-zombies[0].z,walked*1.5)
console.log('Walk, sprint and late runner travel passed')
