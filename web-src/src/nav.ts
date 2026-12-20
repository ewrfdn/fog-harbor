import type { Layout, P, Drum } from './contract.ts'

// Grid coordinates match Godot's AStarGrid2D. Only the two seeded components
// (the city and the ferry lock) are eligible for directions and enemy spawns.
const CELL = 0.8, MARGIN = 0.67
const W = 501, H = 485, N = W * H, OX = 250, OZ = 190
const BUCKET = 8, SIDE = 64, BASE = 32
const DIR = [-1, 1, -W, W, -W - 1, -W + 1, W - 1, W + 1]
const DIAGONAL = Math.SQRT2
const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v))
const round = (v: number) => v < 0 ? -Math.round(-v) : Math.round(v)
const bin = (n: number) => clamp(Math.floor(n / BUCKET) + BASE, 0, SIDE - 1)
const index = (x: number, z: number) => (z + OZ) * W + x + OX
const getX = (k: number) => (k % W - OX) * CELL
const getZ = (k: number) => (Math.floor(k / W) - OZ) * CELL

type Wall = { x: number, z: number, rx: number, rz: number, h: number, c: number, s: number, seen: number }

export function region(p: P): number {
  return (p.x < -64 ? 0 : p.x < 64 ? 1 : 2) + (p.z > 0 ? 3 : 0)
}

export class HarborNav {
  private readonly grid = new Uint8Array(N)
  private readonly bins: Wall[][] = Array.from({ length: SIDE * SIDE }, () => [])
  private readonly rooms: number[][]
  private rayId = 0

  // Persist the open set and predecessor arrays instead of clearing the
  // entire map for each local pursuit. A negative mark means already closed.
  private readonly mark = new Int32Array(N)
  private readonly previous = new Int32Array(N)
  private readonly cost = new Float64Array(N)
  private readonly score = new Float64Array(N)
  private readonly heap = new Int32Array(N)
  private readonly order = new Int32Array(N)
  private run = 0
  private count = 0

  constructor(layout: Layout) {
    this.rooms = layout.rooms
    for (let z = -188; z <= 188; z++) this.grid.fill(1, index(-248, z), index(249, z))
    for (let z = 235; z <= 292; z++) this.grid.fill(2, index(127, z), index(195, z))
    for (const [x,z,w,d,angle,h] of layout.barriers) {
      const c = Math.cos(angle), s = Math.sin(angle)
      const rx = w * .5, rz = d * .5
      const box = { x, z, rx, rz, c, s, h, seen: 0 }
      const ax = rx + MARGIN, az = rz + MARGIN
      const ex = Math.abs(c) * ax + Math.abs(s) * az
      const ez = Math.abs(c) * az + Math.abs(s) * ax
      // The expanded AABB also covers the largest actor radius, so a moving
      // circle only needs to visit the bucket that contains its centre.
      for (let v = bin(z-ez); v <= bin(z+ez); v++) {
        for (let u = bin(x-ex); u <= bin(x+ex); u++) this.bins[v * SIDE + u].push(box)
      }
      const x1 = Math.max(-OX, Math.ceil((x-ex) / CELL)), x2 = Math.min(W-1-OX, Math.floor((x+ex) / CELL))
      const z1 = Math.max(-OZ, Math.ceil((z-ez) / CELL)), z2 = Math.min(H-1-OZ, Math.floor((z+ez) / CELL))
      for (let v = z1; v <= z2; v++) {
        const dz = v * CELL - z
        for (let u = x1; u <= x2; u++) {
          const dx = u * CELL - x
          if (Math.abs(dx*c - dz*s) <= ax && Math.abs(dx*s + dz*c) <= az) this.grid[index(u,v)] = 0
        }
      }
    }
    let n = 0
    for (const [x,z] of [layout.start, layout.defence]) {
      const k = this.nearestKey(x,z)
      if (k >= 0) {
        this.heap[n++] = k
        this.grid[k] |= 4
      }
    }
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < 4; j++) {
        const k = this.heap[i] + DIR[j]
        if (!this.grid[k] || (this.grid[k] & 4)) continue
        this.grid[k] |= 4
        this.heap[n++] = k
      }
    }
    for (let k = 0; k < N; k++) this.grid[k] = (this.grid[k] & 4) ? this.grid[k] & 3 : 0
  }

  // Keep dynamic obstacles out of static cover rays. Restoring the original
  // occupancy bits, instead of guessing, prevents opening narrow walls.
  private baked?:Uint8Array
  streetItems(props:Drum[]): void {
    this.baked ??= this.grid.slice()
    this.grid.set(this.baked)
    for (const o of props) {
      if (o.spent) continue
      const x=round(o.x/CELL), z=round(o.z/CELL)
      const r=(o.kind==='barrel'?.425:.551)+.693
      for(let u=x-2;u<=x+2;u++) for(let v=z-2;v<=z+2;v++) {
        if((u*CELL-o.x)**2+(v*CELL-o.z)**2<r*r)this.grid[index(u,v)]=0
      }
    }
  }

  interior(at: P): number {
    for (const room of this.rooms) {
      if (Math.abs(at.x-room[1]) < room[3]*.5 && Math.abs(at.z-room[2]) < room[4]*.5) return room[0]
    }
    return -1
  }

  private nearestKey(x: number, z: number, limit = 6): number {
    const cx = round(x / CELL), cz = round(z / CELL)
    for (let r = 0; r <= limit; r++) {
      let nearest = -1, best = Infinity
      for (let v = cz-r; v <= cz+r; v++) {
        if (v < -OZ || v >= H-OZ) continue
        for (let u = cx-r; u <= cx+r; u++) {
          if (u < -OX || u >= W-OX) continue
          if (Math.abs(u-cx) < r && Math.abs(v-cz) < r) continue
          const k = index(u,v)
          if (!this.grid[k]) continue
          const dx = x-u*CELL, dz = z-v*CELL
          const d = dx*dx + dz*dz
          if (d < best) { nearest = k; best = d }
        }
      }
      if (nearest >= 0) return nearest
    }
    return -1
  }

  nearest(x: number, z: number, limit = 6): P | null {
    const k = this.nearestKey(x,z,limit)
    return k < 0 ? null : { x:getX(k), z:getZ(k) }
  }

  /** Earliest solid contact along this segment, or Infinity for a clear ray.
   * Height is measured above the ground so rounds can pass over low cover. */
  ray(x: number, z: number, dx: number, dz: number, height: number): number {
    const x1 = bin(Math.min(x,x+dx)), x2 = bin(Math.max(x,x+dx))
    const z1 = bin(Math.min(z,z+dz)), z2 = bin(Math.max(z,z+dz))
    const id = ++this.rayId
    let nearest = Infinity
    for (let v = z1; v <= z2; v++) {
      for (let u = x1; u <= x2; u++) {
        for (const wall of this.bins[v*SIDE+u]) {
          if (wall.h < height || wall.seen === id) continue
          wall.seen = id
          const px = (x-wall.x)*wall.c - (z-wall.z)*wall.s
          const pz = (x-wall.x)*wall.s + (z-wall.z)*wall.c
          const vx = dx*wall.c - dz*wall.s
          const vz = dx*wall.s + dz*wall.c
          let t0 = 0, t1 = Math.min(1, nearest)
          if (Math.abs(vx) < 1e-10) {
            if (Math.abs(px) > wall.rx) continue
          } else {
            const a = (-wall.rx-px)/vx, b = (wall.rx-px)/vx
            t0 = Math.max(t0, Math.min(a,b))
            t1 = Math.min(t1, Math.max(a,b))
            if (t0 > t1) continue
          }
          if (Math.abs(vz) < 1e-10) {
            if (Math.abs(pz) > wall.rz) continue
          } else {
            const a = (-wall.rz-pz)/vz, b = (wall.rz-pz)/vz
            t0 = Math.max(t0, Math.min(a,b))
            t1 = Math.min(t1, Math.max(a,b))
            if (t0 > t1) continue
          }
          nearest = t0
        }
      }
    }
    return nearest
  }

  open(a: P, b: P, height = .55): boolean {
    return this.ray(a.x,a.z,b.x-a.x,b.z-a.z,height) === Infinity
  }

  // Project a circle onto the nearest face/rounded corner of an oriented box.
  // The return value is used by charging brutes to distinguish a direct wall
  // impact from a grazing hit while sliding around an obstruction.
  move(p: P, dx: number, dz: number, radius: number, rush?: P): boolean {
    const steps = Math.max(1, Math.ceil(Math.max(Math.abs(dx),Math.abs(dz)) / .236))
    let stop = false
    for (let step = 0; step < steps; step++) {
      p.x += dx / steps
      p.z += dz / steps
      for (let pass = 0; pass < 5; pass++) {
        let touched = false
        const walls = this.bins[bin(p.z)*SIDE+bin(p.x)]
        for (const wall of walls) {
          const x = (p.x-wall.x)*wall.c - (p.z-wall.z)*wall.s
          const z = (p.x-wall.x)*wall.s + (p.z-wall.z)*wall.c
          if (Math.abs(x) >= wall.rx+radius || Math.abs(z) >= wall.rz+radius) continue
          let nx = x - clamp(x,-wall.rx,wall.rx)
          let nz = z - clamp(z,-wall.rz,wall.rz)
          const d2 = nx*nx + nz*nz
          if (d2 >= radius*radius) continue
          let depth: number
          if (d2 > 1e-12) {
            const d = Math.sqrt(d2)
            nx /= d
            nz /= d
            depth = radius-d
          } else if (wall.rx-Math.abs(x) < wall.rz-Math.abs(z)) {
            nx = x < 0 ? -1 : 1
            nz = 0
            depth = radius + wall.rx-Math.abs(x)
          } else {
            nx = 0
            nz = z < 0 ? -1 : 1
            depth = radius + wall.rz-Math.abs(z)
          }
          const ux = wall.c*nx + wall.s*nz
          const uz = wall.c*nz - wall.s*nx
          if (rush && ux*rush.x + uz*rush.z < -.28) stop = true
          p.x += ux*(depth+1e-6)
          p.z += uz*(depth+1e-6)
          touched = true
        }
        if (!touched) break
      }
      if (stop) break
    }
    return stop
  }


  private before(a: number, b: number): boolean {
    const diff = this.score[a] - this.score[b]
    return diff < -1e-8 || (Math.abs(diff) < 1e-8 && this.cost[a] > this.cost[b])
  }

  private queue(k: number, at: number): void {
    while (at) {
      const parent = (at-1) >> 1
      const other = this.heap[parent]
      if (!this.before(k,other)) break
      this.order[other] = at
      this.heap[at] = other
      at = parent
    }
    this.heap[at] = k
    this.order[k] = at
  }

  private pop(): number {
    const first = this.heap[0], last = this.heap[--this.count]
    if (this.count) {
      let i = 0
      while (true) {
        let child = i*2+1
        if (child >= this.count) break
        if (child+1 < this.count && this.before(this.heap[child+1],this.heap[child])) child++
        const key = this.heap[child]
        if (!this.before(key,last)) break
        this.heap[i] = key
        this.order[key] = i
        i = child
      }
      this.heap[i] = last
      this.order[last] = i
    }
    return first
  }

  /** Octile shortest path. Both flanking cells must be clear for a diagonal.
   * Enemies can request a short prefix and reuse an existing waypoint buffer. */
  route(from: P, to: P, out: P[] = [], limit = Infinity): P[] {
    const a = this.nearestKey(from.x,from.z), b = this.nearestKey(to.x,to.z)
    if (a < 0 || b < 0 || this.grid[a] !== this.grid[b]) {
      out.length = 0
      return out
    }
    if (++this.run === 0x7fffffff) { this.mark.fill(0); this.run = 1 }
    const id = this.run
    const bx = b % W, bz = Math.floor(b / W)
    this.mark[a] = id
    this.cost[a] = this.score[a] = this.order[a] = 0
    this.heap[0] = a
    this.count = 1
    while (this.count) {
      const k = this.pop()
      if (k === b) {
        // The open set is no longer needed. Use its storage for the reverse chain.
        let length = 0
        for (let j = b; j !== a; j = this.previous[j]) this.heap[length++] = j
        this.heap[length++] = a
        const n = Math.min(length, limit)
        for (let j = 0; j < n; j++) {
          const key = this.heap[length-1-j]
          const v = out[j] ?? (out[j] = { x:0, z:0 })
          v.x = getX(key)
          v.z = getZ(key)
        }
        out.length = n
        return out
      }
      this.mark[k] = -id
      for (let j = 0; j < 8; j++) {
        const next = k + DIR[j]
        if (!this.grid[next] || this.mark[next] === -id) continue
        if (j >= 4 && (!this.grid[k+DIR[j&1]] || !this.grid[k+DIR[j<6 ? 2 : 3]])) continue
        const cost = this.cost[k] + (j < 4 ? 1 : DIAGONAL)
        const queued = this.mark[next] === id
        if (queued && cost >= this.cost[next]-1e-9) continue
        this.mark[next] = id
        this.previous[next] = k
        this.cost[next] = cost
        const dx = Math.abs(next % W - bx), dz = Math.abs(Math.floor(next / W) - bz)
        this.score[next] = cost + Math.max(dx,dz) + (DIAGONAL-1)*Math.min(dx,dz)
        this.queue(next, queued ? this.order[next] : this.count++)
      }
    }
    out.length = 0
    return out
  }
}

