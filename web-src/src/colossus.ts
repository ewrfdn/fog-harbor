import type { FrameState, P, P3, Rock, Zombie } from './contract.ts'
import type { HarborNav } from './nav.ts'

// Match the three encounters in the native game. The attack target is fixed
// when the warning appears. Releasing a rock transfers it to the world.
export const encounters = [
  {title:'断链者  ·  追猎',health:2980,speed:3.48,slam:29,cast:23},
  {title:'断链者  ·  封港',health:4260,speed:3.83,slam:34,cast:27},
  {title:'断链者  ·  狂潮',health:5740,speed:4.08,slam:37,cast:32},
] as const

function smooth(low:number,high:number,value:number){
  const t=Math.min(1,Math.max(0,(value-low)/(high-low)))
  return t*t*(3-2*t)
}

/** Joint rotations in Godot's YXZ convention. Use the same angles to draw
 * the body and compute the rock's actual point of release in world space. */
export function bossPose(z:Zombie){
  const b=z.boss!
  const t=z.stride,swing=Math.sin(t)*z.motion
  const intensity=Math.sin(b.roar/.87*Math.PI)
  const prep=b.assault && b.duration ? 1-z.telegraph/b.duration : 0
  const lift=smooth(0,.53,prep)*(1-smooth(.82,1.11,prep))
  const left=b.assault==='重砸'?lift:0,right=b.assault==='投掷'?lift:0
  const heave=(1-smooth(.11,.53,b.recover))*smooth(0,.24,b.recover)
  const down=smooth(0,.2,b.recover)
  return {
    spine:{x:.17+.058*Math.cos(t*2)-.28*intensity-.36*lift+.64*down-z.hit*.95,
           y:.19*swing-.47*right+.22*heave,z:.10*swing-.19*right},
    height:1.35+Math.abs(swing)*.095-.12*down,
    thighL:swing*.72,thighR:-swing*.72,
    shinL:.59*z.motion*Math.max(0,-Math.cos(t)),
    shinR:.59*z.motion*Math.max(0,Math.cos(t)),
    armL:{x:-.55-.52*swing-1.93*left-.68*right-.43*intensity-.55*down,y:0,z:-.12-.71*intensity},
    armR:{x:-.29+.40*swing-2.51*lift-.38*intensity-.88*down,y:0,z:.10+.58*intensity+.26*right},
    forearmL:-.31-.32*left,forearmR:-.18-.59*right-.18*intensity-.26*left,
    head:{x:-.19-.35*intensity+.38*lift,y:0,z:.061*Math.sin(t)},
    wound:z.dead ? 0 : (b.rage?2.58:1.09)+intensity*1.48+lift*2.13,
  }
}

function joint(p:P3,r:P3,x:number,y:number,z:number):P3{
  const a=p.x*Math.cos(r.z)-p.y*Math.sin(r.z)
  const b=p.x*Math.sin(r.z)+p.y*Math.cos(r.z)
  const d=b*Math.sin(r.x)+p.z*Math.cos(r.x)
  return {x:x+a*Math.cos(r.y)+d*Math.sin(r.y),
          y:y+b*Math.cos(r.x)-p.z*Math.sin(r.x),
          z:z+d*Math.cos(r.y)-a*Math.sin(r.y)}
}

export function gripPosition(z:Zombie):P3{
  const p=bossPose(z)
  const elbow=joint({x:.016,y:-.94,z:.19},{x:p.forearmR,y:0,z:0},.293,-.976,.061)
  const shoulder=joint(elbow,p.armR,.747,1.048,.031)
  const torso=joint(shoulder,p.spine,0,p.height,0)
  return joint(torso,{x:0,y:z.yaw,z:0},z.x,.079,z.z)
}

/** Search the same connected component as the player. Do not teleport a
 * pursuer into the camera's normal play area after a long sprint. */
export function heavySite(s:FrameState,nav:HarborNav,heading:P,offscreen=false):P|null{
  let best=-Infinity,where:P|null=null
  const hero=s.hero
  for(const radius of offscreen ? [21,25] : [10.5,14,8.5,18]){
    for(let i=0;i<24;i++){
      const a=(i+.5)*Math.PI/12
      const dx=heading.x*Math.cos(a)+heading.z*Math.sin(a)
      const dz=heading.z*Math.cos(a)-heading.x*Math.sin(a)
      const p=nav.nearest(hero.x+dx*radius,hero.z+dz*radius,0)
      if(!p || (p.z>167.2)!==(s.phase==='hold'))continue
      const x=p.x-hero.x,z=p.z-hero.z
      const toward=x*.376+z*.9266,lateral=x*.9266-z*.376
      const half=(23.42-.703*toward)*Math.tan(.370882*s.settings.zoom)
      const visible=Math.abs(toward*.712+.56)<half&&Math.abs(lateral)<half*16/9
      if(offscreen&&visible)continue
      let score=(dx*heading.x+dz*heading.z)*1.36-.18*Math.abs(radius-10.5)
      if(nav.open(p,hero,1.1))score+=6
      if(visible)score+=1.44
      for(const v of [-.8,.8]){
        if(!nav.nearest(p.x+v,p.z,0))score-=1.35
        if(!nav.nearest(p.x,p.z+v,0))score-=1.35
      }
      if(s.zombies.some(z=>!z.dead && Math.hypot(z.x-p.x,z.z-p.z)<1.3))score-=3
      if(score>best){best=score;where=p}
    }
  }
  return where
}

/** Swept contact with cover of varying height. A low ray first eliminates
 * clear segments cheaply. Subdivide only if the rock actually crosses a
 * roof height, so it can pass above a low wall without tunnelling through it. */
function contact(nav:HarborNav,a:P3,b:P3,depth=0):P3|null{
  const dx=b.x-a.x, dz=b.z-a.z, dy=b.y-a.y
  const low=nav.ray(a.x,a.z,dx,dz,Math.min(a.y,b.y))
  if(!Number.isFinite(low))return null
  if(depth<7 && Math.abs(dy)>.002 && nav.ray(a.x,a.z,dx,dz,Math.max(a.y,b.y))!==low){
    const mid={x:a.x+dx*.5,y:a.y+dy*.5,z:a.z+dz*.5}
    return contact(nav,a,mid,depth+1) || contact(nav,mid,b,depth+1)
  }
  // Pull the blast just outside the struck face so the same wall blocks
  // damage on its far side, including on rotated walls.
  const back=.13/(Math.hypot(dx,dz)||1)
  return {x:a.x+dx*(low-back),y:a.y+dy*low,z:a.z+dz*(low-back)}
}

export function advanceRock(rock:Rock,dt:number,nav:HarborNav):P3|null{
  rock.age=Math.min(rock.age+dt,rock.travel)
  const f=rock.age/rock.travel,a=rock.source,b=rock.target
  const next={x:a.x+(b.x-a.x)*f,y:a.y+(.27-a.y)*f+4*f*(1-f)*2.35,z:a.z+(b.z-a.z)*f}
  const obstruction=contact(nav,rock,next)
  if(obstruction)return obstruction
  rock.x=next.x;rock.y=next.y;rock.z=next.z
  return f>=1 ? {x:b.x,y:0,z:b.z} : null
}

