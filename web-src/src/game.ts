import { canHeal, difficulties, kitCapacity, kitRecovery, perks, weaponDuration } from './contract.ts'
import type { Command, Controls, Drum, FrameState, Fx, Gear, Hero, Kind, Layout, P, P3, Page, Settings, Simulation, Sound, Tracer, Weapon, Zombie } from './contract.ts'
import { HarborNav, region } from './nav.ts'
import { advanceRock, encounters, gripPosition, heavySite } from './colossus.ts'
import type { DialogueID } from './dialogue.ts'

const SEARCH = 18 * 60, HOLD = 6 * 60
const PLAYER_RADIUS = .414
const BASE_MOVE_SPEED = 6.35, BASE_HP = 100
const TAU = Math.PI * 2
const FX_LIMIT = 128, POOL_LIMIT = 92
const RIGHT = 15.4 / Math.hypot(6.25,15.4)
const BACK = 6.25 / Math.hypot(6.25,15.4)
const SPAWN_OFFSETS = [[-10,2.9],[9.5,6.7],[12,.8],[1,11.6],[-6,15.2],[-12,8.6],[-3,10.1],[7,11.2],[-14,4]]
const LOCALS = ['Patient','Deputy','Rigger','Clerk','Clerk','Rigger']
const MODELS = ['Drifter','Clerk','Rigger','Patient','Deputy']
const FOUND_LINES = ['保险丝','启动继电器','稳压器','燃油泵','点火线圈','传动皮带']
const SITE_LINES = ['site0','site1','site2','site3','site4','site5'] as const
const NAMES: Record<string,string> = {
  shotgun_30s:'霰弹枪 · 30 秒', gatling_30s:'转管机枪 · 30 秒', fire_rate:'射速 +12.5%',
  damage:'子弹伤害 +10%', max_hp:'最大生命 +10%', hp_regen:'每秒恢复 +1%', move_speed:'移动速度 +5%',
}
const ZOMBIE = {
  walker: { hp:52, speed:2.17, damage:13, xp:14, radius:.413, scale:1, gait:6.22 },
  runner: { hp:39, speed:BASE_MOVE_SPEED*1.5, damage:10, xp:20, radius:.364, scale:.94, gait:17 },
  brute: { hp:198, speed:1.77, damage:24, xp:54, radius:.605, scale:1.48, gait:4.59 },
}
const ARMS = {
  rifle: { rate:5.6, pellets:1, damage:30, speed:54, range:32, push:3.8, shake:.057, flash:.038 },
  shotgun: { rate:2.65, pellets:8, damage:39, speed:42, range:16, push:7, shake:.19, flash:.055 },
  gatling: { rate:18.6, pellets:1, damage:24.6, speed:54, range:32, push:3.8, shake:.05, flash:.038 },
}
type Enemy = Zombie & {
  speed: number, damage: number, radius: number, gait: number, pushX: number, pushZ: number,
  cooldown: number, rushCD: number, rushLeft: number, stuck: number, turn: number,
  path: P[], cursor: number, repath: number
}
type Round = Tracer & {
  dx: number, dz: number, damage: number, distance: number, first: boolean
}
type Particle = Fx & {
  vx: number, vz: number, vy: number, amount: number, age: number
}

const length = (x: number,z: number) => Math.sqrt(x*x + z*z)
const distance = (a: P,b: P) => length(a.x-b.x,a.z-b.z)
const towards = (a: number,b: number,delta: number) => a < b ? Math.min(a+delta,b) : Math.max(a-delta,b)
const turn = (a: number,b: number,weight: number) => a + Math.atan2(Math.sin(b-a),Math.cos(b-a))*weight
const tick = (n: number,dt: number) => n > dt + 1e-9 ? n - dt : 0
const point = (coords: number[]): P => ({ x:coords[coords.length-2], z:coords[coords.length-1] })
const freshHero = (layout: Layout): Hero => ({
  ...point(layout.start), yaw: -.263, stride:0, model:'Ranger', motion:0, hit:0, scale:1,
  hp:BASE_HP, maxHp:BASE_HP, shotNumber:0, stamina:100, sprint:false, weapon:'rifle', weaponTime:0, flash:0,
  kits:1, fireBonus:0, damageBonus:0, speedBonus:0, regen:0,
})

// Match Godot: sample each payload in map order, carrying fractional stock
// across types. A zero in the prop table denotes a barrel, never a supply.
function stocked(rows: number[][], firstKind: number, fraction: number): number[][] {
  if (fraction === 1) return rows
  const keep = new Set<number>()
  let n = 0
  for (let kind = firstKind; kind < firstKind+3; kind++) {
    for (let i=0; i<rows.length; i++) {
      if (rows[i][0] !== kind) continue
      if (Math.round((n+1)*fraction) > Math.round(n*fraction)) keep.add(i)
      n++
    }
  }
  return rows.filter(([kind],i) => kind < firstKind || keep.has(i))
}

export class HarborGame implements Simulation {
  onDialogue?: (id: DialogueID) => void
  readonly state: FrameState
  readonly nav: HarborNav
  private readonly layout: Layout
  private readonly positions: number[][][]
  private readonly sound: Sound
  private seed: number
  private origin: Page = 'title'
  private aim: P = { x:0, z:-1 }
  private heading: P = { x:0, z:0 }
  private velocity: P = { x:0, z:0 }
  private exhausted = false
  private invulnerable = 0
  private fireDelay = 0
  private walkDelay = 0
  private shotSoundDelay = 0
  private howlDelay = 0
  private guarded = new Set<number>()
  private pending = 0
  private nextSpawn = 1.5
  private rules: typeof difficulties[number] = difficulties[0]
  private spawnRemainder = 0
  private nextHeavy = 0
  private pathDelay = 0
  private ambush = 0
  private extraWave = false
  private warned = false
  private lastCall = false
  private quaySeen = false
  private lastBang = -1

  constructor(layout: Layout, settings: Settings, sound: Sound, seed = Math.floor(Math.random()*4294967296)) {
    this.layout = layout
    this.nav = new HarborNav(layout)
    this.sound = sound
    this.seed = seed >>> 0
    this.positions = Array.from({length:6}, (_,i) => layout.gears.filter(row => row[0] === i))
    if (this.positions.some(list => !list.length) || !layout.exits.length) throw new Error('地图缺少分区零件或撤离点')
    this.state = this.newState(settings)
  }

  // All decisions use one per-session stream so a run can be reproduced
  // without replacing Math.random for the renderer, input or audio code.
  private random(): number {
    this.seed = (this.seed + 0x6D2B79F5) >>> 0
    let v = this.seed
    v = Math.imul(v ^ v >>> 15,v | 1)
    v ^= v + Math.imul(v ^ v >>> 7,v | 61)
    return ((v ^ v >>> 14) >>> 0) / 4294967296
  }

  private between(a: number,b: number): number { return a + (b-a)*this.random() }
  private pick<T>(list: T[]): T { return list[Math.floor(this.random()*list.length)] }

  private newState(settings: Settings): FrameState {
    const hero = freshHero(this.layout)
    this.lastBang=-1
    const exit = point(this.layout.exits[0])
    return {
      hero, settings, exit, lift:0, props:[], streaks:[], deck:point(this.layout.defence),
      timedOut:false, boss:null, lockedGear:-1, guardianSlain:false, titansDown:0, encounters:[false,false,false], rocks:[],
      gears:this.positions.map((list,id) => ({ ...point(this.pick(list)), id, got:false })),
      packs:[],
      zombies:[], shots:[], fx:[], phase:'title', page:'title', time:SEARCH, elapsed:0,
      found:0, kills:0, level:1, xp:0, xpNeeded:56, wave:0, pinned:-1, target:-1,
      destination:exit, route:[], interior:this.nav.interior(hero), region:region(hero),
      choices:[], msg:'', msgTime:0, hurt:0, hit:0, shake:0, lostReason:'',
    }
  }

  private reset(): void {
    Object.assign(this.state,this.newState(this.state.settings))
    this.origin = 'title'
    this.guarded.clear()
    this.aim.x = this.heading.x = this.heading.z = this.velocity.x = this.velocity.z = 0
    this.aim.z = -1
    this.invulnerable = this.fireDelay = this.walkDelay = this.shotSoundDelay = this.howlDelay = 0
    this.pending = this.nextHeavy = this.pathDelay = this.ambush = 0
    this.nextSpawn = 1.5
    this.extraWave = this.warned = this.lastCall = this.quaySeen = this.exhausted = false
  }

  private play(name: string, db = 0, pitch = 1): void {
    const settings = this.state.settings
    if (!settings.muted && settings.volume > .01) this.sound(name,db,pitch)
  }

  private say(msg: string, seconds = 2.5): void {
    this.state.msg = msg
    this.state.msgTime = seconds
  }

  // Prepare the exact street props while the crane rises past the shop.
  // Enemy spawning, contact tests and both clocks wait for player control.
  dressOpening(): void {
    const s = this.state
    this.rules = difficulties[s.settings.difficulty] ?? difficulties[0]
    this.spawnRemainder = 0
    if (!this.rules.supply) s.hero.kits = 0
    s.packs = stocked(this.layout.supplies,0,this.rules.supply).map(row => ({ ...point(row),kind:row[0],used:false }))
    s.props = stocked(this.layout.props ?? [],1,this.rules.supply).map(([kind,x,z,yaw]) => ({
      kind:kind===0?'barrel':'crate', x,z,yaw, payload:kind-1,fuse:-1,age:0,spent:false
    }))
  }

  private start(): void {
    const s=this.state
    this.dressOpening()
    this.nav.streetItems(s.props)
    s.phase = 'hunt'
    s.page = 'play'
    this.updateRoute()
    this.play('gear',-8,.71)
    this.say('集齐六件零件，赶到六码头闸机',4)
    this.onDialogue?.('start')
    for (const [x,z] of SPAWN_OFFSETS.slice(0,Math.round(6*this.rules.density))) {
      const pt = this.nav.nearest(s.hero.x+x,s.hero.z+z)
      if (pt) this.spawn('walker',pt)
    }
  }

  command(name: Command, value = -1): void {
    const s = this.state
    switch (name) {
      case 'start':
        if (s.page === 'title') this.start()
        return
      case 'restart':
        this.reset()
        this.start()
        return
      case 'title':
        this.reset()
        break
      case 'pause':
        if (s.page !== 'play' && s.page !== 'map') return
        s.page = 'pause'
        break
      case 'map':
        if (s.page === 'map') s.page = 'play'
        else if (s.page === 'play') s.page = 'map'
        else return
        break
      case 'resume':
        if (!['pause','map','confirm'].includes(s.page)) return
        s.page = 'play'
        break
      case 'controls': case 'options':
        if (s.page !== 'pause' && s.page !== 'title') return
        this.origin = s.page
        s.page = name
        break
      case 'confirm':
        if (s.page !== 'pause') return
        s.page = 'confirm'
        break
      case 'back':
        if (s.page === 'options' || s.page === 'controls') s.page = this.origin
        else if (s.page === 'confirm') s.page = 'pause'
        else if (s.page === 'pause' || s.page === 'map') s.page = 'play'
        else if (s.page === 'lost' || s.page === 'won') this.reset()
        else return
        break
      case 'pin':
        if (s.lockedGear >= 0) return
        if (s.phase !== 'hunt' || (s.page !== 'play' && s.page !== 'map')) return
        if (!Number.isInteger(value) || value < -1 || value >= 6 || (value >= 0 && s.gears[value].got)) return
        s.pinned = s.pinned === value ? -1 : value
        this.updateRoute()
        break
      case 'perk':
        if (s.page !== 'upgrade' || !Number.isInteger(value) || value < 0 || value >= s.choices.length) return
        this.upgrade(s.choices[value])
        break
      case 'heal':
        if (s.page === 'play') this.heal()
        return
    }
  }


  step(dt: number, input: Controls): void {
    const s = this.state
    if (s.page !== 'play' || !Number.isFinite(dt) || dt <= 0) return
    // The renderer normally supplies 1/60 s. Smaller collision/attack steps
    // still apply if a replay client or a slow frame supplies a longer slice.
    if (dt > 1/60 + 1e-9) {
      while (dt > 1e-9 && s.page === 'play') {
        const slice = Math.min(dt,1/60)
        this.step(slice,input)
        dt -= slice
      }
      return
    }
    s.elapsed += dt
    s.time = tick(s.time,dt)
    s.hit = tick(s.hit,dt)
    s.hurt = tick(s.hurt,dt)
    s.shake *= Math.exp(-18*dt)
    s.msgTime = tick(s.msgTime,dt)
    this.shotSoundDelay = tick(this.shotSoundDelay,dt)
    if (!s.time) {
      s.timedOut=s.phase==='hunt'&&s.found<6
      this.finish(s.phase==='hold',s.timedOut?'未能在 18 分钟内收齐零件，城区已毁':'闸机封闭，未能及时抵达直升机撤离点')
      return
    }
    if (s.phase !== 'hold' && !this.warned && s.time < 60) {
      this.warned = true
      this.say('最后一分钟，闸机即将封闭')
      this.play('alarm',-7)
      this.onDialogue?.('warning')
    }
    this.advanceItems(dt)
    if (s.hero.hp<=0) return
    this.moveHero(dt,input)
    s.region = region(s.hero)
    s.interior = this.nav.interior(s.hero)
    this.collect()
    const nearExit = distance(s.hero,s.exit)
    if (s.phase === 'return' && nearExit < 4.52) this.board()
    if (s.phase === 'hunt' && nearExit < 6.4 && !this.quaySeen) {
      this.quaySeen = true
      this.say('闸机仍锁定，还缺 '+(6-s.found)+' 件零件')
    }
    if (s.phase === 'hold') this.defend()
    else if ((this.pathDelay -= dt) <= 0) this.updateRoute()
    if ((this.nextSpawn -= dt) <= 0) this.spawnTick()
    if ((this.howlDelay -= dt) <= 0) {
      this.howlDelay = this.between(3.5,9.5)
      this.play('howl'+Math.floor(this.random()*3),-14,this.between(.69,1.07))
    }
    this.advanceRocks(dt)
    if (s.hero.hp <= 0) return
    this.advanceEnemies(dt)
    if (s.hero.hp <= 0) return
    this.advanceShots(dt)
    this.advanceEffects(dt)
    if (this.pending) this.offer()
  }

  private finish(won: boolean, reason: string): void {
    const s = this.state
    s.phase = won ? 'won' : 'lost'
    s.page = s.phase
    s.lostReason = won ? '' : reason
    s.hero.sprint = false
    s.hero.flash = s.shake = 0
    if(!s.timedOut)this.play(won ? 'win' : 'fail',-2)
  }

  private moveHero(dt: number, input: Controls): void {
    const s = this.state, h = s.hero
    const len = length(input.aimX,input.aimZ)
    if (len > .0001 && Number.isFinite(len)) {
      this.aim.x = input.aimX/len
      this.aim.z = input.aimZ/len
    }
    const yaw = Math.atan2(this.aim.x,this.aim.z)
    h.yaw = turn(h.yaw,yaw,1-Math.exp(-29*dt))
    const speedInput = length(input.moveX,input.moveY)
    const speed = Number.isFinite(speedInput) ? Math.min(1,speedInput) : 0
    if (speed > 0) {
      this.heading.x = (RIGHT*input.moveX + BACK*input.moveY)/speedInput
      this.heading.z = (-BACK*input.moveX + RIGHT*input.moveY)/speedInput
    } else this.heading.x = this.heading.z = 0
    h.sprint = input.sprint && speed*speed > .1 && !this.exhausted
    if (h.sprint) {
      h.stamina = Math.max(0,h.stamina - dt*29)
      if (!h.stamina) { h.sprint = false; this.exhausted = true }
    } else {
      h.stamina = Math.min(100,h.stamina + dt*22)
      if (h.stamina > 28) this.exhausted = false
    }
    const metres = speed * BASE_MOVE_SPEED * (1+h.speedBonus) * (h.sprint ? 1.58 : 1) * dt
    const x = h.x, z = h.z
    if (metres > 0) {
      this.nav.move(h,this.heading.x*metres,this.heading.z*metres,PLAYER_RADIUS)
      this.slipProps(h,PLAYER_RADIUS)
      for (const other of s.zombies as Enemy[]) {
        if (!other.dead) this.separate(h,PLAYER_RADIUS,other,other.radius)
      }
    }
    this.velocity.x = (h.x-x)/dt
    this.velocity.z = (h.z-z)/dt
    const moved = length(h.x-x,h.z-z)
    const walking = moved > .01
    if (moved < dt*Math.sqrt(3)) this.heading.x = this.heading.z = 0
    h.motion = towards(h.motion,walking ? h.sprint ? .84 : .56 : 0,dt*4.6)
    h.stride += walking ? dt*(h.sprint ? 17 : 12) : 0
    this.walkDelay = tick(this.walkDelay,dt)
    if (walking && !this.walkDelay) {
      this.walkDelay = h.sprint ? .19 : .27
      this.play('step',-16,this.between(.86,1.18))
    }
    h.flash = tick(h.flash,dt)
    h.hit = tick(h.hit,dt*1.83)
    this.invulnerable = tick(this.invulnerable,dt)
    h.hp = Math.min(h.maxHp,h.hp+h.maxHp*h.regen*dt)
    if (h.weapon !== 'rifle') {
      h.weaponTime = tick(h.weaponTime,dt)
      if (!h.weaponTime) this.equip('rifle')
    }
    const firing = !h.sprint && (s.settings.auto || input.fire)
    if (this.fireDelay > 0) this.fireDelay -= dt
    if (!firing) this.fireDelay = Math.max(0,this.fireDelay)
    while (firing && this.fireDelay <= 0) this.fire(yaw)
  }

  private hurt(amount: number): void {
    const s = this.state, h = s.hero
    if (this.invulnerable > 0 || h.hp <= 0) return
    this.invulnerable = .64
    h.hit = .34
    h.hp = Math.max(0,h.hp-amount)
    s.hurt = .48
    s.shake = Math.max(.32,s.shake)
    this.play('hurt',-4)
    if (!h.hp) this.finish(false,'感染者突破了防线')
  }

  private heal(): void {
    const h = this.state.hero
    if (!canHeal(h)) {
      this.say(!h.kits ? '没有急救包' : '生命值已满')
      return
    }
    h.kits--
    h.hp = Math.min(h.maxHp,h.hp+h.maxHp*kitRecovery)
    this.say('已使用急救包')
    this.play('pack',-5)
  }

  private equip(weapon: Weapon): void {
    const h = this.state.hero
    h.weapon = weapon
    h.weaponTime = weapon === 'rifle' ? 0 : weaponDuration
    this.fireDelay = h.flash = 0
  }

  private gain(amount: number): void {
    const s = this.state
    s.xp += amount
    if (amount !== 34) this.play('shard',-16,this.between(.92,1.18))
    while (s.xp >= s.xpNeeded) {
      s.xp -= s.xpNeeded
      s.level++
      s.xpNeeded = 52+s.level*25+Math.round(s.level**1.24*4)
      this.pending++
    }
  }

  private offer(): void {
    const s = this.state, h = s.hero
    this.pending--
    const pool = perks.filter(id => {
      if (id === 'hp_regen') return h.regen < .0299
      if (id === 'move_speed') return h.speedBonus < .29
      return true
    })
    s.choices.length = 0
    for (let i = 0; i < 3; i++) s.choices.push(pool.splice(Math.floor(this.random()*pool.length),1)[0])
    s.page = 'upgrade'
    this.play('rank',-5)
  }

  private upgrade(id: string): void {
    const s = this.state, h = s.hero
    switch (id) {
      case 'shotgun_30s': this.equip('shotgun'); break
      case 'gatling_30s': this.equip('gatling'); break
      case 'fire_rate': h.fireBonus += .125; break
      case 'damage': h.damageBonus += .10; break
      case 'max_hp': h.hp += BASE_HP*.1; h.maxHp += BASE_HP*.1; break
      case 'hp_regen': h.regen += .01; break
      case 'move_speed': h.speedBonus += .05; break
    }
    this.say(NAMES[id],2.1)
    if (this.pending) this.offer()
    else { s.choices.length = 0; s.page = 'play' }
  }

  private collect(): void {
    const s = this.state, h = s.hero
    for (const gear of s.gears) {
      if (gear.got) continue
      const d = distance(gear,h)
      if (d < 35 && d > 27 && !this.guarded.has(gear.id)) this.guard(gear)
      if (d > (s.found === 2 ? 4.75 : 1.64) || !this.nav.open(h,gear)) continue
      if (s.found === 2) {
        // The third stop is determined by arrival, not a hard-coded district.
        // Keep this objective pinned even if the player flees during the fight.
        if (s.lockedGear < 0) {
          if (!this.summon(0)) continue
          s.lockedGear = s.pinned = gear.id
          this.updateRoute()
          this.say('第三件零件已锁定，先击杀断链者',4.1)
          this.onDialogue?.('guard')
        }
        if (gear.id !== s.lockedGear || !s.guardianSlain || d > 1.64) continue
      }
      gear.got = true
      s.found++
      if (s.found === 3) s.lockedGear = -1
      this.ambush = 3
      if (s.pinned === gear.id) s.pinned = -1
      h.hp = Math.min(h.maxHp,h.hp+13)
      this.gain(34)
      this.play('gear',-2,1+s.found*.052)
      if (s.found === 6) {
        s.phase = 'return'
        this.summon(1)
        this.say('零件已集齐，赶到东南角的六码头闸机',4.4)
        this.onDialogue?.('return')
      } else {
        const report = FOUND_LINES[gear.id]
        this.say('零件 '+s.found+' / 6　'+report,3.7)
        this.onDialogue?.(SITE_LINES[gear.id])
      }
      this.updateRoute()
    }
    for (const pack of s.packs) {
      if (pack.used || distance(pack,h) > 1.29 || !this.nav.open(h,pack)) continue
      if (pack.kind === 0) {
        if (h.kits >= kitCapacity) continue
        h.kits++
        this.say('急救包 +1　可恢复 60% 生命')
      } else {
        this.equip(pack.kind === 1 ? 'shotgun' : 'gatling')
        this.say((pack.kind === 1 ? '霰弹枪' : '转管机枪')+'已装备，持续 30 秒')
      }
      this.play('pack',-5)
      pack.used = true
    }
  }


  private updateRoute(): void {
    const s = this.state
    const old = s.target
    s.target = -1
    s.destination = s.exit
    if (s.phase === 'hold') {
      s.route.length = 0
      return
    }
    let best = Infinity
    for (const gear of s.gears) {
      if (gear.got) continue
      const d = s.pinned === gear.id ? -1 : distance(s.hero,gear)
      if (d < best) {
        s.target = gear.id
        s.destination = gear
        best = d
      }
    }
    this.pathDelay = .47
    // If the old path contains the new start, its suffix is already optimal.
    if (old === s.target && s.route.length) {
      const start = this.nav.nearest(s.hero.x,s.hero.z)
      if (start) {
        const i = s.route.findIndex(v => v.x === start.x && v.z === start.z)
        if (i >= 0) {
          if (i) s.route.splice(0,i)
          return
        }
      }
    }
    this.nav.route(s.hero,s.destination,s.route)
  }

  private board(): void {
    const s = this.state, h = s.hero
    s.phase = 'hold'
    s.time = HOLD
    this.onDialogue?.('hold')
    s.shake = 0
    s.zombies.length = s.shots.length = s.fx.length = s.rocks.length = s.streaks.length = 0
    s.boss = null
    this.nextSpawn = .69
    this.spawnRemainder = 0
    this.nextHeavy = 0
    this.invulnerable = 2
    h.x = s.deck.x
    h.z = s.deck.z
    h.hp = h.maxHp
    h.stamina = 100
    if (this.rules.supply) h.kits = Math.max(1,h.kits)
    h.sprint = false
    this.exhausted = false
    s.interior = -1
    s.region = region(h)
    this.updateRoute()
  }

  private defend(): void {
    const s = this.state
    if (s.time < 15 && !this.lastCall) {
      this.lastCall = true
      this.say('直升机已到上空，坚持到着陆',4)
      this.play('gear',-6,.55)
      this.onDialogue?.('final')
    }
    const wave = Math.min(6,1+Math.floor((HOLD-s.time+1e-8)/60))
    if (wave >= 5 && !s.encounters[2]) this.summon(2)
    if (s.wave === wave) return
    s.wave = wave
    this.play('alarm',-8,.83+wave*.05)
    if (wave === 3 || wave === 5 || wave === 6) this.onDialogue?.(`wave${wave}`)
    this.say(wave === 1 ? '已乘升降机抵达楼顶，守住停机坪六分钟' :
      wave === 6 ? '最后一分钟，直升机正在接近' : '第 '+wave+' 波感染者正从四面逼近',4)
    if (wave > 1) {
      s.hero.hp = Math.min(s.hero.maxHp,s.hero.hp+15)
      this.extraWave = true
    }
  }

  private guard(gear: Gear): void {
    const s = this.state
    this.guarded.add(gear.id)
    const count = this.scaledBatch(5)
    for (let i = 0; i < count; i++) {
      const yaw = i*TAU/count, r = this.between(2.77,6.4)
      const pos = this.nav.nearest(gear.x-Math.sin(yaw)*r,gear.z-Math.cos(yaw)*r)
      if (pos && distance(s.hero,pos) >= 21) {
        this.spawn(i === 0 && s.found >= 2 ? 'brute' : i === 2 ? 'runner' : 'walker',pos)
      }
    }
  }

  private spawnSite(hold: boolean): P | null {
    const s = this.state, h = s.hero
    let x: number, z: number
    for (let i = 0; i < 52; i++) {
      if (hold) {
        x = s.deck.x
        z = s.deck.z
        switch (Math.floor(this.random()*4)) {
          case 0: x += this.between(-3,3); z -= 22.45; break
          case 1: x += this.between(-3,3); z += 22.45; break
          case 2: x -= 26.33; z += this.between(-2.65,2.65); break
          case 3: x += 26.33; z += this.between(-2.65,2.65); break
        }
        const d = length(x-h.x,z-h.z)
        if (d < 16 || d > 42) continue
      } else {
        const ahead = i<8 && this.random()<.38 && (this.heading.x || this.heading.z)
        const a = ahead ? Math.atan2(this.heading.x,this.heading.z)+this.between(-.93,.93) : this.random()*TAU
        const d = this.between(20,30)
        x = h.x + Math.sin(a)*d
        z = h.z + Math.cos(a)*d
        if (Math.abs(x) >= 199.5 || Math.abs(z) >= 151.5) continue
      }
      const p = this.nav.nearest(x,z,0)
      if (!p) continue
      if (!hold && distance(p,h)<24) {
        // Avoid spawning inside the Godot camera's normal visible footprint.
        const dx = p.x-h.x, dz = p.z-h.z
        const lateral = dx*RIGHT-dz*BACK, toward = dx*BACK+dz*RIGHT
        const half = (23.42-.703*toward)*Math.tan(.370882*s.settings.zoom)
        if (Math.abs(toward*.712-.267)<half && Math.abs(lateral)<half*16/9) return null
      }
      return p
    }
    return null
  }

  // Keep fractional enemies across batches so five singles yield six on normal.
  private scaledBatch(base: number): number {
    const exact = base*this.rules.density + this.spawnRemainder
    const count = Math.round(exact)
    this.spawnRemainder = exact-count
    return count
  }

  private spawnTick(): void {
    const s = this.state, hold = s.phase === 'hold'
    const intensity = Math.min(1,.076*s.found+s.elapsed/920)
    const cap = Math.round((hold ? 26+3*s.wave : Math.floor(25+22*intensity))*this.rules.density)
    this.nextSpawn = hold ? .93-.057*s.wave : 1.27-.54*intensity
    if (hold && (HOLD-s.time)%60 > 53 && s.wave<6) this.nextSpawn = 2.4
    if (s.zombies.length >= cap) return
    let count = 1
    if (hold) {
      if (this.random()<.12+s.wave*.091) count++
      if (this.extraWave) { count += 2; this.extraWave = false }
    } else {
      if (this.random()<.21+.35*intensity) count++
      if (this.ambush) { count += 2; this.ambush-- }
    }
    count = this.scaledBatch(count)
    for (let j = 0; j<count && s.zombies.length<cap; j++) {
      const p = this.spawnSite(hold)
      if (!p) continue
      const roll = this.random()
      const bruteChance = hold ? .058+.008*s.wave : .065*intensity
      const heavy = roll<bruteChance || (hold && s.wave>=3 && !j && this.nextHeavy+9 < s.elapsed)
      if (heavy && s.elapsed>21 && this.nextHeavy<=s.elapsed) {
        this.spawn('brute',p)
        this.nextHeavy = s.elapsed+(hold ? 7 : 14)
      } else {
        const runnerRate = hold ? .165+.021*s.wave : .14+.12*intensity
        this.spawn(roll < bruteChance+runnerRate ? 'runner' : 'walker',p)
      }
    }
  }

  private spawn(kind: Exclude<Kind,'colossus'>, p: P): void {
    const s = this.state, traits = ZOMBIE[kind]
    const progress = s.phase === 'hold' ? .52+.079*s.wave : Math.min(1,s.elapsed/1070+s.found*.067)
    const gait = this.between(.918,1.065)
    const model = kind === 'walker' ? (this.random()<.47 ? LOCALS[region(p)] : this.pick(MODELS))
                                    : kind === 'brute' ? 'Brute' : 'Runner'
    const hp = traits.hp*(1+progress*.58)*this.rules.hp
    const mob: Enemy = {
      model, kind, x:p.x, z:p.z, gait, hp, maxHp:hp, scale:traits.scale, radius:traits.radius,
      yaw:Math.atan2(s.hero.x-p.x,s.hero.z-p.z), stride:this.random()*TAU, motion:0,
      damage:traits.damage*(1+progress*.19), speed:kind==='runner' ? traits.speed : traits.speed*gait*(1+progress*.23),
      hit:0, dead:0, windup:0, cooldown:0, telegraph:0, rush:{ x:0,z:-1 }, rushLeft:0,
      rushCD:this.between(.4,1.9), pushX:0, pushZ:0, stuck:0, turn:this.random()<.5 ? -1 : 1,
      path:[], cursor:0, repath:this.random()*.12,
    }
    s.zombies.push(mob)
  }

  private separate(a: P, ra: number, b: P, rb: number): void {
    const x = a.x-b.x, z = a.z-b.z, r = ra+rb
    if (Math.abs(x)>=r || Math.abs(z)>=r) return
    const d2 = x*x + z*z
    if (d2>=r*r) return
    if (d2<1e-10) {
      this.nav.move(a,r,0,ra)
    } else {
      const factor = r / Math.sqrt(d2) - 1
      this.nav.move(a,x*factor,z*factor,ra)
    }
  }


  private summon(index: number): boolean {
    const s = this.state
    if (s.encounters[index]) return true
    const heading = this.heading.x || this.heading.z ? this.heading : this.aim
    const p = heavySite(s,this.nav,heading) ?? this.spawnSite(s.phase === 'hold')
    if (!p) return false
    if (s.boss) {
      const old = s.zombies.indexOf(s.boss)
      if (old >= 0) s.zombies.splice(old,1)
    }
    const spec = encounters[index]
    const hp = spec.health*this.rules.hp
    const z: Enemy = {
      kind:'colossus', model:'Colossus', x:p.x, z:p.z,
      scale:1, radius:.66, hp, maxHp:hp, speed:spec.speed, damage:spec.slam,
      yaw:Math.atan2(s.hero.x-p.x,s.hero.z-p.z), stride:0, motion:0, gait:1,
      hit:0, dead:0, windup:0, cooldown:0, telegraph:0, rush:{x:0,z:0}, rushLeft:0,
      rushCD:1.38, pushX:0, pushZ:0, stuck:0, turn:this.random()<.5 ? -1 : 1,
      path:[], cursor:0, repath:0,
      boss:{stage:index,title:spec.title,roar:.87,rage:false,assault:'',warning:{x:p.x,z:p.z},
            radius:0,duration:0,recover:0,footCool:0,stepPhase:0,missing:0},
    }
    s.boss = z
    s.encounters[index] = true
    s.zombies.push(z)
    s.shake = Math.max(s.shake,.25)
    this.play('colossus',-2,1-.07*index)
    return true
  }

  private commitAttack(z: Enemy, throwing: boolean, dx: number, dz: number): void {
    const b = z.boss!, h = this.state.hero
    b.assault = throwing ? '投掷' : '重砸'
    b.duration = (throwing ? .87-.067*b.stage : .84-.081*b.stage)*(b.rage ? .90 : 1)
    z.telegraph = b.duration
    b.radius = (throwing ? 2.24 : 2.68)+b.stage*.15
    if (throwing) {
      const v = this.velocity
      const lead = (.34+.06*b.stage)*Math.min(1,6.5/(length(v.x,v.z)||1))
      const aim = {x:h.x+v.x*lead, z:h.z+v.z*lead}
      b.warning = this.nav.nearest(aim.x,aim.z,0) && this.nav.open(z,aim,1.08) ? aim : {x:h.x,z:h.z}
    } else b.warning = {x:z.x+dx*1.75,z:z.z+dz*1.75}
    this.play('howl2',-10.5,throwing ? .64 : .78)
  }

  private releaseAttack(z: Enemy): void {
    const s = this.state, b = z.boss!
    const throwing = b.assault === '投掷'
    // Compute the grip before the actor enters recovery. The detached
    // projectile must survive movement, death and a subsequent attack.
    if (throwing) {
      const source = gripPosition(z), target = b.warning
      const path = Math.hypot(target.x-source.x,source.y,target.z-source.z)
      s.rocks.push({...source,source,target,age:0,travel:Math.max(.60,Math.min(.95,path*.045)),
                    extent:b.radius,damage:encounters[b.stage].cast})
      z.rushCD = 4.82-b.stage*.49-(b.rage ? .52 : 0)
      this.play('cast',-3,.96+.05*b.stage)
    } else this.smash({...b.warning,y:0},b.radius,z.damage,false)
    b.assault = ''
    b.recover = .53
    z.telegraph = 0
    z.cooldown = b.rage ? 1.19 : 1.42
  }

  private advanceRocks(dt: number): void {
    const s = this.state
    for (let i=s.rocks.length-1;i>=0;i--) {
      const rock = s.rocks[i], impact = advanceRock(rock,dt,this.nav)
      if (impact) {
        this.smash(impact,rock.extent,rock.damage,true)
        s.rocks.splice(i,1)
        if (s.hero.hp <= 0) return
      }
    }
  }

  private smash(p: P3, radius: number, damage: number, thrown: boolean): void {
    const s = this.state, h = s.hero
    const d = Math.hypot(h.x-p.x,p.y,h.z-p.z)
    if (d < radius && this.nav.open(p,h,.73)) this.hurt(damage)
    this.effect('smash',p.x,p.z,p.y+.12,0,radius,.44)
    for (let j=0;j<3;j++) this.spray('spark',p.x,p.z,p.y+.24,j*TAU/3,5,true)
    this.play('crush',Math.max(-18,-1.7-d*.79),thrown ? .94 : .82)
    s.shake = Math.max(s.shake,.37*Math.max(0,1-d/15))
  }

  private advanceBoss(z: Enemy, dt: number): void {
    const s = this.state, h = s.hero, b = z.boss!
    z.cooldown = tick(z.cooldown,dt)
    z.rushCD = tick(z.rushCD,dt)
    z.hit = tick(z.hit,dt)
    b.recover = tick(b.recover,dt)
    b.footCool = tick(b.footCool,dt)
    const dx = h.x-z.x, dz = h.z-z.z, dist = length(dx,dz)
    if (!b.rage && z.hp < .37*z.maxHp) {
      b.rage = true
      z.rushCD = Math.min(z.rushCD,.41)
      this.play('colossus',-7,1.12)
    }
    let speed = z.speed*(b.rage ? 1.20 : 1)
    let vx = dx/(dist || 1), vz = dz/(dist || 1)
    if (b.roar > 0 || b.recover > 0) {
      b.roar = tick(b.roar,dt)
      speed = 0
    } else {
      if (!b.assault && !z.cooldown && this.nav.open(z,h,1.1)) {
        if (dist < 3.45) this.commitAttack(z,false,vx,vz)
        else if (!z.rushCD && dist < 18.6) this.commitAttack(z,true,vx,vz)
      }
      if (b.assault) {
        speed = 0
        vx = b.warning.x-z.x
        vz = b.warning.z-z.z
        if (z.telegraph <= dt+1e-9) this.releaseAttack(z)
        else z.telegraph -= dt
      } else {
        const steering = this.steer(z,h,dt,dx,dz,dist)
        vx = steering.x
        vz = steering.z
        if (z.stuck>.31) {
          const a = z.turn*.88, prev = vx
          vx = prev*Math.cos(a)+vz*Math.sin(a)
          vz = vz*Math.cos(a)-prev*Math.sin(a)
        }
        if (z.stuck>.91) { z.turn *= -1; z.stuck = 0 }
        if (dist<1.52) speed = 0
        b.missing = dist>36 ? b.missing+dt : 0
        if (b.missing>2.4) {
          const heading = this.heading.x || this.heading.z ? this.heading : this.aim
          const rejoin = heavySite(s,this.nav,heading,true)
          if (rejoin) {
            z.x = rejoin.x
            z.z = rejoin.z
            z.repath = 0
            z.rushCD = 1.16
            this.play('colossus',-10,1.11)
          }
          b.missing = 0
        }
      }
    }
    const x = z.x, oldZ = z.z
    this.nav.move(z,(vx*speed+z.pushX)*dt,(vz*speed+z.pushZ)*dt,z.radius)
    for (const other of s.zombies as Enemy[]) if (other !== z && !other.dead) this.separate(z,z.radius,other,other.radius)
    this.separate(z,z.radius,h,PLAYER_RADIUS)
    this.slipProps(z,z.radius)
    if (z.pushX || z.pushZ) {
      const factor = Math.max(0,1-22*dt/length(z.pushX,z.pushZ))
      z.pushX *= factor
      z.pushZ *= factor
    }
    const moved = length(z.x-x,z.z-oldZ)/dt
    z.stuck = moved < speed*.21 ? z.stuck+dt : 0
    z.yaw = turn(z.yaw,Math.atan2(vx,vz),1-Math.exp(-dt*8.8))
    z.motion = towards(z.motion,Math.min(1,moved/z.speed),dt*6)
    z.stride += dt*(b.rage ? 6.84 : 5.65)*z.motion
    const step = Math.floor((z.stride+.66)/Math.PI)
    if (step !== b.stepPhase && moved>1.4 && !b.footCool) {
      b.stepPhase = step
      b.footCool = .32
      if (dist<15) {
        this.play('deck',-7-dist*.53,.58+.059*(step%2))
        s.shake = Math.max(s.shake,.063*(1-dist/15))
      }
    }
  }

  private steer(z: Enemy, h: Hero, dt: number, dx: number, dz: number, dist: number): P {
    let vx = dx/(dist || 1), vz = dz/(dist || 1)
    if ((z.repath -= dt) <= 0) {
      z.repath = this.between(.29,.51)
      const ax = -vz*z.radius*.91, az = vx*z.radius*.91
      if (z.stuck<.29 &&
          this.nav.ray(z.x+ax,z.z+az,dx,dz,.55) === Infinity &&
          this.nav.ray(z.x-ax,z.z-az,dx,dz,.55) === Infinity) {
        z.path.length = 0
      } else this.nav.route(z,h,z.path,12)
      z.cursor = z.path.length>1 ? 1 : 0
    }
    while (z.cursor < z.path.length) {
      const next = z.path[z.cursor], u = next.x-z.x, v = next.z-z.z
      const d = length(u,v)
      if (d*d>.18) { vx=u/d; vz=v/d; break }
      z.cursor++
    }
    return {x:vx,z:vz}
  }

  private advanceEnemies(dt: number): void {
    const s = this.state, h = s.hero, mob = s.zombies as Enemy[]
    for (let i = mob.length-1; i >= 0; i--) {
      const z = mob[i]
      if (z.dead > 0) {
        z.dead += dt
        if (z.dead > 4.25) mob.splice(i,1)
        continue
      }
      if (z.kind === 'colossus') {
        this.advanceBoss(z,dt)
        if (h.hp <= 0) return
        continue
      }
      const dx = h.x-z.x, dz = h.z-z.z
      const dist = length(dx,dz)
      if (dist>51) { mob.splice(i,1); continue }
      z.hit = tick(z.hit,dt)
      z.cooldown = tick(z.cooldown,dt)
      const steering = this.steer(z,h,dt,dx,dz,dist)
      let vx = steering.x, vz = steering.z
      const attacks = dist < .87+z.radius && this.nav.open(z,h,.57)
      z.rushCD = tick(z.rushCD,dt)
      if (z.kind === 'brute' && !z.rushCD && !z.windup && dist > 4.1 && dist < 11.8 && this.nav.open(z,h)) {
        z.telegraph = .81
        z.rush.x = dx/dist
        z.rush.z = dz/dist
        z.rushCD = 6.3
        this.play('howl1',-9,.692)
      }
      if (z.telegraph > 0) {
        z.telegraph = tick(z.telegraph,dt)
        vx = z.rush.x
        vz = z.rush.z
        if (!z.telegraph) z.rushLeft = .78
      }
      if (z.rushLeft > 0) {
        z.rushLeft = tick(z.rushLeft,dt)
        vx = z.rush.x
        vz = z.rush.z
        if (attacks && dx*vx+dz*vz>0 && Math.abs(dx*vz-dz*vx)<=1.06) {
          this.hurt(z.damage*1.19)
          z.rushLeft = 0
          z.cooldown = 1.6
        }
      }
      if (attacks && !z.cooldown && !z.windup && !z.telegraph && !z.rushLeft) {
        z.windup = z.kind === 'brute' ? .45 : .228
      }
      if (z.windup > 0) {
        z.windup = tick(z.windup,dt)
        if (!z.windup) {
          if (dist<1.16+z.radius && this.nav.open(z,h,.63)) this.hurt(z.damage)
          z.cooldown = z.kind === 'brute' ? 1.28 : .81
        }
      }
      if (h.hp<=0) return
      if (z.stuck>.31 && !z.rushLeft) {
        const angle = z.turn*.91, c = Math.cos(angle), d = Math.sin(angle)
        const old = vx
        vx = old*c + vz*d
        vz = vz*c - old*d
      }
      if (z.stuck>.97) { z.turn *= -1; z.stuck = 0 }
      let speed = z.speed*(z.windup ? .24 : z.hit>.07 ? .37 : 1)
      if (z.rushLeft) speed = 12.6
      if (z.telegraph || (!z.rushLeft && attacks && dist < .58+z.radius)) speed = 0
      const x = z.x, oldZ = z.z
      if (this.nav.move(z,(vx*speed+z.pushX)*dt,(vz*speed+z.pushZ)*dt,z.radius,z.rushLeft ? z.rush : undefined)) {
        z.rushLeft = 0
        z.cooldown = .72
        this.play('impact',-9,.6)
      }
      // Keep a fixed centre for the player. Moving enemies slide around each
      // other and then re-project against the walls, including at door jambs.
      for (const other of mob) if (other !== z && !other.dead) this.separate(z,z.radius,other,other.radius)
      this.separate(z,z.radius,h,PLAYER_RADIUS)
    this.slipProps(z,z.radius)
      if (z.pushX || z.pushZ) {
        const factor = Math.max(0,1-26*dt/length(z.pushX,z.pushZ))
        z.pushX *= factor
        z.pushZ *= factor
      }
      const moved = length(z.x-x,z.z-oldZ)
      z.stuck = !attacks && moved < dt*speed*.23 ? z.stuck+dt : 0
      z.yaw = turn(z.yaw,Math.atan2(vx,vz),1-Math.exp(-11*dt))
      z.motion = towards(z.motion,Math.min(1,moved/(dt*z.speed)),dt*8)
      z.stride += dt*(z.rushLeft ? 16 : z.gait*ZOMBIE[z.kind].gait*z.motion)
    }
  }

  private clip(ray:Round,p:P,r:number):number {
    const x=p.x-ray.x,z=p.z-ray.z
    const t=ray.dx*x+ray.dz*z
    if(t< -r)return Infinity
    const disc=r*r-(x*ray.dz-z*ray.dx)**2
    if(disc<0)return Infinity
    const u=Math.sqrt(disc)
    return t+u>=0?Math.max(0,t-u):Infinity
  }

  private slipProps(a:P,r:number):void {
    for(const p of this.state.props) {
      if(!p.spent && Math.abs(a.x-p.x)<1.3 && Math.abs(a.z-p.z)<1.3)
        this.separate(a,r,p,p.kind==='barrel'?.425:.551)
    }
  }

  private lightFuse(p:Drum,time:number):void {
    const wait=p.kind==='barrel'?time:.025
    p.fuse=p.fuse<0?wait:Math.min(p.fuse,wait)
  }

  private advanceItems(dt:number):void {
    const s=this.state
    for(let i=s.streaks.length-1;i>=0;i--)if((s.streaks[i].age+=dt)>.165)s.streaks.splice(i,1)
    for(const p of s.props) {
      if (p.spent){p.age+=dt;continue}
      if (p.fuse<0 || (p.fuse-=dt)>0)continue
      p.spent=true
      p.age=0
      p.fuse=-1
      this.nav.streetItems(s.props)
      if(p.kind==='crate'){
        this.play('crates',-6)
        s.packs.push({kind:p.payload,x:p.x,z:p.z,used:false})
        this.spray('spark',p.x,p.z,.72,p.yaw,7,false)
        continue
      }
      const here=distance(p,s.hero)
      if (s.elapsed-this.lastBang>.075 && here<26) {
        this.play('barrel',-4-Math.max(0,here-7)*.78,.94+Math.abs(p.x)%.12)
        this.lastBang=s.elapsed
      }
      s.shake=Math.max(s.shake,.47*Math.max(0,1-here/21))
      const falloff=(d:number,lo:number,hi:number)=>{
        const u=Math.min(1,Math.max(0,(d-lo)/(hi-lo)))
        return 1-u*u*(3-2*u)
      }
      for(const z of s.zombies as Enemy[]) {
        const d=distance(p,z)
        if(z.dead||d>5.82||!this.nav.open(p,z,.93))continue
        const yaw=Math.atan2(z.x-p.x,z.z-p.z)
        this.damage(z,{x:p.x,z:p.z,yaw,style:'rifle',dx:Math.sin(yaw)*3.68,dz:Math.cos(yaw)*3.68,
          damage:86+436*falloff(d,.65,5.82),distance:0,first:false})
      }
      if(here<5.12&&this.nav.open(p,s.hero,.81))this.hurt(8+37*falloff(here,.64,5.12))
      for(const o of s.props) {
        if(o.spent)continue
        const d=distance(p,o)
        if(d<=(o.kind==='barrel'?4.38:3.17)&&this.nav.open(p,o,.71))this.lightFuse(o,.079+d*.018)
      }
      for(let j=0;j<4;j++)this.spray('spark',p.x,p.z,1.3,j*TAU/4,6,true)
      if(s.hero.hp<=0)return
    }
  }

  private fire(yaw: number): void {
    const s = this.state, h = s.hero
    const arm = ARMS[h.weapon]
    this.fireDelay += 1/(arm.rate*(1+h.fireBonus))
    h.yaw = yaw
    h.flash = arm.flash
    h.shotNumber++
    s.shake = Math.max(s.shake,arm.shake)
    for (let i = 0; i < arm.pellets; i++) {
      const spread = this.between(-.014,.014)
      const angle = yaw + (h.weapon === 'shotgun' ? (i/7-.5)*.53+spread : h.weapon === 'gatling' ? spread*5 : spread)
      const shot: Round = {
        x:h.x, z:h.z, yaw:angle, style:h.weapon, dx:Math.sin(angle), dz:Math.cos(angle),
        damage:arm.damage*(1+h.damageBonus), distance:arm.range, first:true,
      }
      s.shots.push(shot)
      // The luminous trace is clipped immediately. Only the travelled Round can hit.
      const seed=(h.shotNumber*.754877666+i*.56984029)%1
      const span=h.weapon==='shotgun'?5.9+seed*5.9:19.6
      let reach=Math.min(span,this.nav.ray(h.x,h.z,shot.dx*span,shot.dz*span,1.22)*span)
      for (const z of s.zombies as Enemy[])if(!z.dead)reach=Math.min(reach,this.clip(shot,z,z.radius))
      for (const prop of s.props)if(!prop.spent)reach=Math.min(reach,this.clip(shot,prop,prop.kind==='barrel'?.425:.551))
      s.streaks.push({x:h.x,z:h.z,style:h.weapon,yaw:angle,aim:yaw,reach,seed,age:0})
    }
    this.play(h.weapon,h.weapon === 'gatling' ? -8.5 : -6,this.between(.943,1.045))
  }

  private advanceShots(dt: number): void {
    const s = this.state, shots = s.shots as Round[]
    for (let i = shots.length-1; i >= 0; i--) {
      const shot = shots[i]
      const arm = ARMS[shot.style]
      const dx = shot.dx, dz = shot.dz
      const step = arm.speed*dt + (shot.first ? 1.33 : 0)
      shot.first = false
      shot.age=(shot.age??0)+dt
      // All impacts are sorted along the travelled segment, not by spawn or
      // update order. A point-blank enemy is tested before the muzzle offset.
      let hit = this.nav.ray(shot.x,shot.z,dx*step,dz*step,1.22) * step
      let target: Enemy | null = null
      for (const enemy of s.zombies as Enemy[]) {
        if (enemy.dead) continue
        const x = enemy.x-shot.x, z = enemy.z-shot.z
        const r = enemy.radius, along = x*dx + z*dz
        if (along < -r || along > step+r) continue
        const side = x*dz - z*dx
        const d2 = r*r-side*side
        if (d2<0) continue
        const depth = Math.sqrt(d2)
        const t = Math.max(0,along-depth)
        if (along+depth >= 0 && t <= step && t < hit) {
          hit = t
          target = enemy
        }
      }
      let drum:Drum|undefined
      for (const p of s.props) {
        if(p.spent || Math.abs(p.x-shot.x)>step+.56 || Math.abs(p.z-shot.z)>step+.56)continue
        const d=this.clip(shot,p,p.kind==='barrel'?.425:.551)
        if(d<=step && d<hit){hit=d;drum=p;target=null}
      }
      if (hit !== Infinity) {
        if (target) this.damage(target,shot)
        else {
          if(drum)this.lightFuse(drum,.084)
          this.spray('spark',shot.x+dx*hit,shot.z+dz*hit,1.22,shot.yaw+Math.PI,3,false)
          this.effect('strike',shot.x+dx*hit,shot.z+dz*hit,1.22,shot.yaw+Math.PI,1,.085)
        }
        shots.splice(i,1)
      } else {
        shot.x += dx*step
        shot.z += dz*step
        shot.distance -= arm.speed*dt
        if (shot.distance<=0) shots.splice(i,1)
      }
    }
  }

  private damage(z: Enemy, shot: Round): void {
    const s = this.state
    const big = z.kind === 'brute' || z.kind === 'colossus'
    const force = ARMS[shot.style].push*(z.boss ? .031 : big ? .19 : 1)
    z.hp = Math.max(0,z.hp-shot.damage)
    z.pushX = shot.dx*force
    z.pushZ = shot.dz*force
    z.hit = .14
    s.hit = .11
    this.spray('blood',z.x,z.z,1.16,shot.yaw,5,big)
    if (!this.shotSoundDelay) {
      this.shotSoundDelay = .075
      this.play('impact',-7,this.between(.82,1.13))
    }
    if (z.hp > 0) return
    z.dead = 1e-6
    z.motion = z.hit = z.windup = z.telegraph = z.rushLeft = 0
    s.kills++
    this.spray('blood',z.x,z.z,1.13,shot.yaw,big ? 13 : 7,big)
    if (z.boss) {
      s.boss = null
      s.titansDown++
      z.boss.assault = ''
      z.boss.recover = z.boss.roar = 0
      this.play('fall',-2,.97+.026*z.boss.stage)
      s.shake = Math.max(s.shake,.31)
      if (z.boss.stage === 0 && s.lockedGear >= 0) {
        s.guardianSlain = true
        this.say('封锁解除，拾取第三件零件',4)
      } else this.say('断链者倒下   ·   获得经验晶体',2.3)
    } else if (big) this.play('howl2',-11,.59)
    let pools = 0
    for (let j = s.fx.length-1; j >= 0; j--) {
      if (s.fx[j].type === 'pool' && ++pools >= POOL_LIMIT) {
        s.fx.splice(j,1)
        break
      }
    }
    this.effect('pool',z.x,z.z,.102+this.random()*.008,shot.yaw+this.between(-.3,.3),big ? 1.33 : this.between(.63,.95),1)
    const shard = this.effect('xp',z.x,z.z,.39,0,big ? 1.67 : 1,50)
    shard.amount = z.kind === 'colossus' ? 145 + 45*z.boss!.stage : ZOMBIE[z.kind].xp
    shard.vy = this.random()*TAU
  }


  private effect(type: Fx['type'], x: number, z: number, y: number, yaw: number, scale: number, life: number): Particle {
    const p: Particle = { type, x, z, y, yaw, scale, life, age:0, vx:0, vz:0, vy:0, amount:0 }
    this.state.fx.push(p)
    return p
  }

  private spray(type:'blood'|'spark',x: number,z: number,y: number,angle: number,count: number,big: boolean): void {
    const sparks = type === 'spark'
    let particles = 0
    for (const p of this.state.fx) if (p.type === 'blood' || p.type === 'spark') particles++
    for (let i = 0; i<count && particles+i<FX_LIMIT; i++) {
      const yaw = angle+this.between(-1.3,1.3)
      const speed = this.between(1.1,5.15)
      const p = this.effect(type,x,z,y,yaw,this.between(.49,1.03)*(big?1.21:1),sparks ? .093 : this.between(.21,.43))
      p.vx = Math.sin(yaw)*speed
      p.vz = Math.cos(yaw)*speed
      p.vy = this.between(.5,2.91)
    }
  }

  private advanceEffects(dt: number): void {
    const s = this.state, h = s.hero, effects = s.fx as Particle[]
    for (let i = effects.length-1; i>=0; i--) {
      const p = effects[i]
      if (p.type === 'pool') continue
      p.life -= dt
      p.age += dt
      if (p.type === 'smash' || p.type === 'strike') {
        if (p.life<=0) effects.splice(i,1)
      } else if (p.type === 'xp') {
        p.yaw += 3*dt
        const d = distance(p,h)
        // vx holds the homing speed and vy the initial bobbing phase.
        if (d<.91) {
          this.gain(p.amount)
          effects.splice(i,1)
        } else if (d<6.7 || p.vx>0) {
          p.vx = Math.min(23,p.vx+36*dt)
          const weight = Math.min(1,p.vx*dt/d)
          p.x += (h.x-p.x)*weight
          p.z += (h.z-p.z)*weight
          p.y += (.61-p.y)*weight
        } else if (p.life<=0 || d>58) effects.splice(i,1)
        else p.y = .39 + Math.sin(p.age*4.5+p.vy)*.124
      } else {
        p.vy -= 17*dt
        p.x += p.vx*dt
        p.z += p.vz*dt
        p.y += p.vy*dt
        if (p.life<=0 || p.y<.09) effects.splice(i,1)
      }
    }
  }
}

