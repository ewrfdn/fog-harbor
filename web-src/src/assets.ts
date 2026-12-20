import { urlFor,releaseURL } from './files'
import { Gunzip } from 'fflate'
import {restore} from './planes'
import type {Layout} from './contract'

export type Vec3=[number,number,number]
export type Section={first:number,count:number,mid?:number,far?:number,center:Vec3,radius:number}
export type ModelNode={name:string,mesh?:number,children?:number[],translation?:Vec3,rotation?:[number,number,number,number],scale?:Vec3}
export type Bundle={packing?:string,mobileSea:{first:number,count:number},vertexCount:number,indexCount:number,meshes:Section[][],nodes:ModelNode[]}
export type Geometry={materials:string[],harbour:Bundle,cast:Bundle}
export type Hardware={canvas:HTMLCanvasElement,device?:GPUDevice,gl?:WebGL2RenderingContext}
export type Resources={geometry:Geometry,layout:Layout,harbour:Uint8Array,cast:Uint8Array,atlas:ImageBitmap[],field:ImageBitmap,storm:Uint8Array}
export type Progress=(done:number,total:number,name:string)=>void

async function read(path:string){
  const result=await fetch(urlFor(path))
  if(!result.ok)throw new Error('无法读取 '+path+'  ('+result.status+')')
  return result
}
async function data(path:string,bundle:Bundle,onRead:(pct:number)=>void){
  const response=await read(path)
  const planes=bundle.packing==='FH02'
  const expected=bundle.vertexCount*24+bundle.indexCount*4+(planes?8:0)
  const output=new Uint8Array(expected)
  const input=response.body||new Blob([await response.arrayBuffer()]).stream()
  const source=input.getReader()
  // Some static hosts attach Content-Encoding automatically. Detect decoded bodies.
  let head=(await source.read()).value
  if(!head)throw new Error('空场景文件 '+path)
  if(head.length<2){
    const next=(await source.read()).value!
    const both=new Uint8Array(head.length+next.length)
    both.set(head);both.set(next,head.length)
    head=both
  }
  const compressed=head[0]===31&&head[1]===139
  let used=0
  function consume(chunk:Uint8Array){
    output.set(chunk,used);used+=chunk.byteLength
    onRead(used/expected)
  }
  if(compressed&&typeof DecompressionStream!=='undefined'){
    const stream=new ReadableStream<Uint8Array<ArrayBuffer>>({
      start(ctrl){ctrl.enqueue(head! as Uint8Array<ArrayBuffer>)},
      async pull(ctrl){
        const packet=await source.read()
        if(packet.done)ctrl.close()
        else ctrl.enqueue(packet.value as Uint8Array<ArrayBuffer>)
      }
    }).pipeThrough(new DecompressionStream('gzip'))
    const reader=stream.getReader()
    while(true){const packet=await reader.read();if(packet.done)break;consume(packet.value)}
  }else{
    const inflate=compressed?new Gunzip(consume):null
    if(inflate)inflate.push(head);else consume(head)
    while(true){
      const packet=await source.read()
      if(packet.done)break
      if(inflate)inflate.push(packet.value);else consume(packet.value)
    }
    if(inflate)inflate.push(new Uint8Array(),true)
  }
  releaseURL(path)
  if(used!==expected)throw new Error('网格大小异常 '+path)
  return planes?restore(output,bundle.vertexCount,bundle.indexCount):output
}
export async function loadAssets(progress:Progress):Promise<Resources>{
  let maps=0,city=0,cast=0
  const notify=(label:string)=>progress(3+maps+city*61+cast*7,100,label)
  const picture=async(name:string)=>{
    const source=await (await read('pbr/'+name+'.webp')).blob()
    const bitmap=await createImageBitmap(source,{colorSpaceConversion:'none',premultiplyAlpha:'none'})
    maps++
    notify('铺设街区材质')
    return bitmap
  }
  const geometry:Geometry=await (await read('geometry.json')).json()
  const [layout,field,atlas,actor,block,storm]=await Promise.all([
    read('layout.json').then(r=>r.json()),
    picture('basin'),Promise.all(Array.from({length:26},(_,i)=>picture(String(i).padStart(2,'0')))),
    data('cast.bin',geometry.cast,v=>{cast=v;notify('装配装备')}),
    data('harbour.bin',geometry.harbour,v=>{city=v;notify('载入六个街区')}),
    read('storm.bin').then(r=>r.arrayBuffer()).then(b=>new Uint8Array(b))
  ])
  for(const [key,buffer] of [['harbour',block],['cast',actor]] as const){
    const src:Bundle=geometry[key]
    if(buffer.length!==src.vertexCount*24+src.indexCount*4)throw new Error(key+' 数据不完整，请刷新重试')
  }
  if(storm.length!==64**3)throw Error('烟场纹理不完整')
  return {geometry,layout,field,atlas,harbour:block,cast:actor,storm}
}
export async function hardware(canvas:HTMLCanvasElement,legacy:boolean):Promise<Hardware>{
  if(!legacy && navigator.gpu && window.isSecureContext){
    try {
      const adapter=await navigator.gpu.requestAdapter()
      if(adapter && adapter.limits.maxTextureArrayLayers>=26){
        const device=await adapter.requestDevice()
        return {canvas,device}
      }
    }catch(error){console.warn('WebGPU unavailable, trying WebGL 2',error)}
  }
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,powerPreference:'high-performance',stencil:false,depth:true,desynchronized:false})
  if(!gl)throw new Error('浏览器未提供 WebGPU 或 WebGL 2。请启用硬件加速，再打开此页。')
  return {canvas,gl}
}

