// node qa/barrel-frames.mjs [gl] [gpu] [touch]
// Use the real starting pair, rifle and gameplay camera. Hold each sampled
// tick until its image has been presented, independent of the GPU frame rate.
import { chromium } from 'playwright-core'
import { mkdir } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
import { attach } from './session.mjs'

const site=fileURLToPath(new URL('../../web/',import.meta.url))
const out=fileURLToPath(new URL('../../dev/tmp/web-barrel/',import.meta.url))
const modes=process.argv.length>2?process.argv.slice(2):['gl','gpu','touch']
const frames=[[-1,'ready'],[8,'fuse'],[12,'flash'],[17,'first'],[20,'chain'],
  [28,'peak'],[42,'fall'],[70,'smoke'],[112,'embers'],[205,'clear']]
await mkdir(out,{recursive:true})
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',args:['--mute-audio']})

async function check(mode){
  assert(['gl','gpu','touch'].includes(mode))
  const touch=mode==='touch',gpu=mode==='gpu'
  const page=await browser.newPage({hasTouch:touch,isMobile:touch,deviceScaleFactor:1,
    viewport:touch?{width:915,height:412}:{width:1440,height:810}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(['error','warning'].includes(m.type()))errors.push(m.text())})
  // Intercept loopback requests. No separate server or public build needed.
  const url='http://127.0.0.1/'
  await page.route(url+'**',route=>{
    const name=new URL(route.request().url()).pathname.slice(1)||'index.html'
    const file=path.resolve(site,name)
    assert(file.startsWith(site))
    return route.fulfill({path:file})
  })
  await attach(page)
  await page.goto(url+(gpu?'':'?renderer=gl'))
  await page.waitForFunction(()=>document.getElementById('boot').hidden||!document.getElementById('retry').hidden)
  assert.deepEqual(errors,[])
  assert.equal(await page.evaluate(()=>document.body.dataset.backend),gpu?'WebGPU':'WebGL 2')
  await page.evaluate(()=>{
    const {game,scene,hud}=window.__harborQA
    const s=game.state
    Object.assign(s.settings,{auto:false,muted:true,help:false,route:false})
    game.seed=71
    game.command('restart')
    game.nextSpawn=Infinity
    s.zombies.length=0
    s.msgTime=0
    const [a,b]=s.props
    const input={aimX:a.x-s.hero.x,aimZ:a.z-s.hero.z,moveX:0,moveY:0,sprint:false,fire:false}
    const step=game.step.bind(game),draw=scene.draw.bind(scene)
    game.step=scene.draw=()=>{}
    scene.clock=0
    // Match the visual-only seed table across backends and before/after runs.
    let seed=71
    for(let i=0;i<scene.seed.length;i++){
      seed=(Math.imul(1664525,seed)+1013904223)>>>0
      scene.seed[i]=seed/4294967296
    }
    let tick=-28
    window.sample=target=>{
      const gap=target-tick
      while(tick<target){
        input.fire=++tick===0
        step(1/60,input)
      }
      draw(s,gap/60,hud.touch,60)
      const aim=scene.project(a.x,1.2,a.z)
      hud.input.pointerX=aim.x
      hud.input.pointerY=aim.y
      const {transforms,used}=scene.commands
      if(20*used>transforms.length||!transforms.subarray(0,20*used).every(Number.isFinite))
        throw Error('Invalid render data at tick '+tick)
      return {spent:[a.spent,b.spent],hp:s.hero.hp,shots:s.hero.shotNumber,
        centers:[a,b].map(p=>scene.project(p.x,1,p.z))}
    }
  })
  const heat={}
  for(const [tick,name] of frames){
    const result=await page.evaluate(tick=>window.sample(tick),tick)
    assert.deepEqual(result.spent,[tick>=12,tick>=19])
    assert.equal(result.hp,100)
    assert.equal(result.shots,tick<0?0:1)
    const file=[process.env.TAG||'run',mode,String(tick+1).padStart(3,'0'),name].join('-')+'.png'
    const image=await page.screenshot({path:path.join(out,file)})
    // Count bright warm pixels around both projected centres in the actual
    // browser composite. Compiling a shader alone cannot catch missing draws.
    heat[name]=await page.evaluate(async({png,centers})=>{
      const img=new Image()
      img.src='data:image/png;base64,'+png
      await img.decode()
      const side=Math.round(img.height*.25)
      const ctx=new OffscreenCanvas(side,side).getContext('2d',{willReadFrequently:true})
      let sum=0
      for(const p of centers){
        if(!p.visible||p.x<0||p.y<0||p.x>=img.width||p.y>=img.height)throw Error('Barrel outside view')
        ctx.drawImage(img,side/2-p.x,side/2-p.y)
        const data=ctx.getImageData(0,0,side,side).data
        for(let i=0;i<data.length;i+=4)if(data[i]>204&&data[i+1]>64&&data[i]>data[i+2]+22)sum++
      }
      return Math.round(1000*sum/(2*side*side))
    },{png:image.toString('base64'),centers:result.centers})
    assert.deepEqual(errors,[])
  }
  console.log(mode,'warm pixels per thousand',heat)
  assert(heat.first>heat.ready+20&&heat.chain>heat.ready+20,'Expected visible linked blasts')
  assert(heat.clear<heat.chain-20,'Explosion must clear')
  await page.close()
}
try{for(const mode of modes)await check(mode)}finally{await browser.close()}
