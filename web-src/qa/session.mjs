// Serve an instrumented build only inside the test page. Public files remain untouched.
import {build} from 'esbuild'
import {mkdir} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
let code
export async function attach(page){
  if(!code){
    const root=fileURLToPath(new URL('../',import.meta.url))
    await mkdir(new URL('../../dev/tmp/',import.meta.url),{recursive:true})
    const result=await build({absWorkingDir:root,entryPoints:['src/main.ts'],bundle:true,format:'iife',target:'es2022',define:{__INSTRUMENT__:'true'},write:false})
    code=Buffer.from(result.outputFiles[0].contents)
  }
  await page.route('**/main.js',route=>route.fulfill({status:200,contentType:'text/javascript',body:code}))
}

// The release cannot expose the internal scene graph. Observe genuine indexed
// draws through the browser in a test-only page context, on either graphics API.
export async function observeDraws(page){
  await page.addInitScript(()=>{
    const totals=window.__passAudit={arrival:0,departure:0,fallout:0}
    for(const [type,key,parameter] of [[window.GPURenderPassEncoder,'drawIndexed',0],
        [window.WebGL2RenderingContext,'drawElements',1],[window.WebGL2RenderingContext,'drawElementsInstanced',1]]){
      const proto=type?.prototype,fn=proto?.[key]
      if(!fn)continue
      proto[key]=function(...args){
        if(args[parameter]>12){
          const id=document.getElementById('cinema')?.dataset.film
          if(id&&Object.hasOwn(totals,id))totals[id]++
        }
        return fn.apply(this,args)
      }
    }
  })
}

export async function watchFilm(page,name='arrival',seconds=.16){
  await page.waitForFunction(({name,seconds})=>{
    const layer=document.getElementById('cinema'),q=window.__harborQA
    return layer?.dataset.film===name&&!layer.hidden&&Number(layer.dataset.time)+.006>=seconds&&
      (!q||q.scene.stage?.name===name&&q.scene.filmFrame>0)&&
      (!window.__passAudit||window.__passAudit[name]>0)
  },{name,seconds},{timeout:18000+Math.ceil(seconds*1000)})
  const info=await page.evaluate(()=>{
    const canvas=document.getElementById('scene'),layer=document.getElementById('cinema')
    const q=window.__harborQA,s=q?.game.state,k=q?.scene.stage,view=q?.cinema
    const labels=document.getElementById('cinema-subtitle')
    return {width:canvas.width,height:canvas.height,duration:Number(layer.dataset.duration),
      time:view?.time??Number(layer.dataset.time),muted:document.getElementById('cinema-audio').dataset.muted==='true',
      audio:layer.dataset.audio,scoreTime:view?.sound.scoreTime,paused:layer.dataset.paused==='true',
      isolated:document.getElementById('hud').inert&&getComputedStyle(document.getElementById('hud')).visibility==='hidden',
      live:getComputedStyle(canvas).visibility==='visible'&&getComputedStyle(layer).backgroundColor==='rgba(0, 0, 0, 0)',
      media:document.querySelectorAll('video,#aftermath,#cinema-frame').length,
      requests:performance.getEntriesByType('resource').filter(r=>/\/films\/|\.(mp4|webm|ogv)([?#]|$)/i.test(r.name)).length,
      draws:window.__passAudit?.[layer.dataset.film],
      line:labels.hidden?'':labels.querySelector('span').textContent,
      speaker:labels.hidden?'':labels.querySelector('strong').textContent,
      game:s&&{elapsed:s.elapsed,seconds:s.time,page:s.page,shots:s.hero.shotNumber},
      stage:k&&{name:k.name,time:k.time,frame:q.scene.filmFrame,eye:Array.from(k.eye),target:Array.from(k.target),
        blast:k.blast,heli:Array.from(k.heli),calls:q.scene.calls,triangles:q.scene.triangles}}
  })
  assert.ok(info.width>0&&info.height>0&&info.live&&info.isolated,'3D canvas hidden or input leak '+name)
  assert.equal(info.media+info.requests,0,'Unexpected prerendered content')
  if(info.draws!==undefined)assert.ok(info.draws>0,'No indexed GPU draws')
  const expected={arrival:32.66,departure:26,fallout:10}
  assert.equal(info.duration,expected[name])
  if(info.game){
    const f=info.stage
    assert.equal(f.name,name)
    assert.ok(f.frame>0&&f.calls>0&&f.triangles>0,'Missing 3D draw submissions during '+name)
    assert.ok([...f.eye,...f.target,...f.heli,f.blast].every(Number.isFinite))
    assert.ok(Math.hypot(...f.eye.map((n,i)=>n-f.target[i]))>.01,'Invalid camera projection')
    // Low-power touch mode can reuse the previous frame for at most 50 ms.
    assert.ok(Math.abs(f.time-info.time)<(info.paused?.005:.051),'Camera clock drift')
    if(name==='arrival')assert.deepEqual(info.game,{elapsed:0,seconds:1080,page:'title',shots:0})
    else{assert.equal(info.game.page,name==='departure'?'won':'lost');assert.equal(info.game.seconds,0)}
  }
  return info
}

export async function filmExit(page,name='arrival',timeout=6400){
  await page.waitForFunction(name=>{
    const layer=document.getElementById('cinema'),q=window.__harborQA
    const page=name==='departure'?'won':name==='fallout'?'lost':'play'
    const result=name==='arrival'?undefined:name
    return layer.hidden&&layer.dataset.result===result&&!document.getElementById('hud').inert&&
      document.getElementById('retry').hidden&&document.getElementById('cinema-subtitle').hidden&&
      !document.querySelector('video,#aftermath')&&
      (!q||(q.game.state.page===page&&q.hud.controls.page===page&&q.cinema.result===result&&
        (!result||q.scene.stage.name===name&&q.scene.stage.time>=q.cinema.duration-.1&&
          q.scene.calls>0&&q.scene.triangles>0)))
  },name,{timeout})
}

// Only an in-memory instrumented bundle has this transport. Freeze a known
// pose for captures and require the renderer to submit a new frame for it.
export async function filmRate(page,value){
  await page.evaluate(value=>window.__harborQA.cinema.debug.rate(value),value)
}
export async function seekFilm(page,name,time){
  const previous=await page.evaluate(({name,time})=>{
    const {cinema,scene}=window.__harborQA
    if(!cinema.active||cinema.name!==name)throw Error('Not in '+name)
    cinema.debug.rate(0)
    cinema.debug.seek(time)
    return scene.filmFrame
  },{name,time})
  await page.waitForFunction(({name,time,previous})=>{
    const q=window.__harborQA,s=q.scene
    return s.filmFrame>previous&&s.stage.name===name&&Math.abs(s.stage.time-time)<.005
  },{name,time,previous},{timeout:9000})
  return watchFilm(page,name,time)
}

export async function skipFilm(page,name='arrival',touch=false,key='Space'){
  await watchFilm(page,name)
  if(touch)await page.locator('#cinema-skip').tap()
  else await page.keyboard.press(key)
  await filmExit(page,name)
}
