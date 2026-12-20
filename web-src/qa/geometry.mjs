// Decode with the browser's own TypeScript routine and verify the exact packed
// vertex/index bytes emitted from Blender. Also exercise the pure JS fallback.
import {readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {gunzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
import {Gunzip} from 'fflate'
import {restore} from '../src/planes.ts'
const source=new URL('../../web/assets/',import.meta.url)
const g=JSON.parse(readFileSync(new URL('geometry.json',source)))
for(const name of ['harbour','cast']){
 const bundle=g[name],data=readFileSync(new URL(name+'.bin',source))
 assert.equal(bundle.packing,'FH02')
 for(const mode of ['zlib','fflate']){
  let buffer
  if(mode==='zlib')buffer=gunzipSync(data)
  else{
   buffer=new Uint8Array(8+bundle.vertexCount*24+bundle.indexCount*4)
   let cursor=0
   const f=new Gunzip(chunk=>{buffer.set(chunk,cursor);cursor+=chunk.length})
   for(let pos=0;pos<data.length;pos+=64247)f.push(data.subarray(pos,pos+64247))
   f.push(new Uint8Array(),true)
   assert.equal(cursor,buffer.length)
  }
  const start=performance.now()
  const raw=restore(buffer,bundle.vertexCount,bundle.indexCount)
  const ms=Math.round(performance.now()-start)
  const digest=createHash('sha256').update(raw).digest('hex')
  assert.equal(digest,bundle.decodedSha256)
  console.log(name,mode,'exact bytes',raw.byteLength,'compressed',data.byteLength,'reorder_ms',ms,digest)
 }
}
