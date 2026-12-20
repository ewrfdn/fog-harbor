// Run against the local game server with node qa/item-hud.mjs.
import assert from 'node:assert/strict'
import {mkdir} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import {chromium} from 'playwright-core'
import {attach} from './session.mjs'

const out=new URL('../../dev/tmp/item-webqa/',import.meta.url)
await mkdir(out,{recursive:true})
const site=process.env.SITE||'http://127.0.0.1:8076/'
const browser=await chromium.launch({channel:process.env.BROWSER||'chrome',headless:true,args:['--mute-audio']})

async function trial(mode,width,height,touch){
  const page=await browser.newPage({viewport:{width,height},hasTouch:touch,isMobile:touch,deviceScaleFactor:touch?2:1})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  const snap=tag=>page.screenshot({path:fileURLToPath(new URL(mode+'-'+tag+'.jpg',out)),quality:94,scale:'css'})
  // Capture one real canvas draw. Keep notification text out of the assertions
  // so a temporary pickup or healing message can't substitute for a HUD label.
  const frame=(changes={})=>page.evaluate(({difficulty,hp,kits,weapon,help})=>{
    const {game,hud,scene,stats}=window.__harborQA
    const s=game.state
    if(difficulty!==undefined){
      Object.assign(s.settings,{difficulty,auto:false,help:true})
      game.command('restart')
      game.nextSpawn=Infinity
      s.zombies.length=0
      s.elapsed=5
    }
    if(hp!==undefined)s.hero.hp=hp
    if(kits!==undefined)s.hero.kits=kits
    if(help!==undefined)s.settings.help=help
    if(weapon){
      game.equip(weapon)
      s.hero.weaponTime=17.5
    }
    s.msgTime=0
    const labels=[],ctx=hud.ctx,fill=ctx.fillText
    ctx.fillText=function(value,x,y,...args){
      labels.push(value)
      fill.call(this,value,x,y,...args)
    }
    try{hud.draw(0,scene.project,stats)}finally{ctx.fillText=fill}
    return {text:labels.join(' ').replace(/\s/g,''),hp:s.hero.hp,kits:s.hero.kits,
      button:hud.controls.buttons.find(b=>b.action==='heal')}
  },changes)
  function slot(f,kits,status){
    assert.equal(f.kits,kits)
    assert.match(f.text,/急救包/)
    assert.ok(f.text.includes(kits+'/3'),mode+' '+f.text)
    assert.match(f.text,status)
    const b=f.button
    assert.ok(b&&b.x>=0&&b.y>=0&&b.x+b.w<=width&&b.y+b.h<=height,mode+' '+JSON.stringify(b))
    if(touch)assert.ok(b.w>=42&&b.h>=42)
  }
  const click=async b=>{
    const x=b.x+b.w/2,y=b.y+b.h/2
    if(touch)return page.touchscreen.tap(x,y)
    await page.mouse.click(x,y)
    await page.mouse.move(width*.65,height*.4)
  }
  try{
    await attach(page)
    await page.goto(site+'?renderer=gl')
    await page.waitForFunction(()=>window.__harborQA&&document.querySelector('#boot').hidden)
    const full=await frame({difficulty:0})
    slot(full,1,/已满|满血/)
    await snap('full')
    await click(full.button)
    slot(await frame(),1,/已满|满血/)
    slot(await frame({hp:99.6}),1,/已满|满血/)
    slot(await frame({hp:99.5}),1,/治疗/)

    const ready=await frame({hp:30,weapon:'shotgun',help:false})
    slot(ready,1,/治疗/)
    if(!touch)assert.match(ready.text,/F/)
    if(mode==='desktop')assert.match(ready.text,/治疗\+60%/)
    assert.match(ready.text,/霰弹枪.*17\.5秒/)
    await snap('ready')
    await click(ready.button)
    const empty=await frame()
    assert.equal(empty.hp,90)
    slot(empty,0,/用完|耗尽/)
    await snap('empty')

    const stocked=await frame({kits:3,weapon:'gatling',help:true})
    slot(stocked,3,/治疗/)
    assert.match(stocked.text,/转管机枪.*17\.5秒/)
    if(touch)await click(stocked.button)
    else await page.keyboard.press('f')
    const healed=await frame()
    assert.equal(healed.hp,100)
    slot(healed,2,/已满|满血/)

    // Approach the opening shotgun crate, break it and check the label changes
    // to its contents. Use the same visible spot for the other two drop types.
    await page.evaluate(()=>{
      const {game}=window.__harborQA,s=game.state
      const crate=s.props.find(p=>p.kind==='crate')
      s.hero.weaponTime=.01
      Object.assign(s.hero,{x:crate.x-2.5,z:crate.z-.6,hp:80,kits:3})
    })
    await page.waitForFunction(()=>window.__harborQA.game.state.hero.weapon==='rifle')
    const expired=await frame()
    assert.match(expired.text,/突击步枪/)
    assert.doesNotMatch(expired.text,/转管机枪|\d秒/)
    assert.match(expired.text,/射击开箱/)
    await page.evaluate(()=>{
      const {game}=window.__harborQA
      game.lightFuse(game.state.props.find(p=>p.kind==='crate'),.01)
      game.advanceItems(.05)
    })
    const drop=await frame()
    assert.doesNotMatch(drop.text,/射击开箱/)
    assert.match(drop.text,/霰弹枪/)
    await page.evaluate(()=>window.__harborQA.game.state.packs.at(-1).kind=2)
    assert.match((await frame()).text,/转管机枪/)
    await page.evaluate(()=>window.__harborQA.game.state.packs.at(-1).kind=0)
    assert.match((await frame()).text,/急救包·已满/)
    await snap('pickup')

    const nightmare=await frame({difficulty:3,weapon:'shotgun'})
    assert.equal(nightmare.button,undefined)
    assert.doesNotMatch(nightmare.text,/急救包|治疗/)
    assert.match(nightmare.text,/霰弹枪.*17\.5秒/)
    assert.deepEqual(errors,[])
    console.log(mode,'item HUD, healing, timed weapons, nearby drops and nightmare passed')
  }catch(e){
    await snap('failure').catch(()=>{})
    throw e
  }finally{await page.close()}
}
try{
  await trial('desktop',1440,810,false)
  await trial('window',768,480,false)
  await trial('landscape',844,390,true)
  await trial('portrait',390,844,true)
}finally{await browser.close()}
