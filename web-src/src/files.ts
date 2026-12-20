// The packaged HTML carries binary payloads in non-executable script elements.
// The static-site build fetches ordinary same-origin paths instead.
const base64=Uint8Array as typeof Uint8Array & {fromBase64?:(v:string)=>Uint8Array<ArrayBuffer>}
const cache=new Map<string,string>()
export const standalone=document.documentElement.dataset.package==='standalone'
function decode(value:string){
  if(base64.fromBase64)return base64.fromBase64(value)
  const s=atob(value), bytes=new Uint8Array(s.length)
  for(let i=0;i<s.length;i++)bytes[i]=s.charCodeAt(i)
  return bytes
}
export function urlFor(path:string){
  if(!standalone)return 'assets/'+path
  const existing=cache.get(path)
  if(existing)return existing
  const record=document.getElementById('asset-'+path)
  if(!record)throw new Error('缺少 '+path)
  const data=record.textContent!, chunks:BlobPart[]=[]
  const size=1024*256
  for(let index=0;index<data.length;index+=size)chunks.push(decode(data.slice(index,index+size)))
  const blob=new Blob(chunks,{type:record.dataset.mime})
  const value=URL.createObjectURL(blob)
  cache.set(path,value);record.remove()
  return value
}
export function releaseURL(path:string){
  // A single-file client has no server to fetch from after a mobile GPU reset.
  // Keep just the compressed map, meshes and material images for a fresh render.
  if(standalone && (path.endsWith('.bin')||path.startsWith('pbr/')))return
  const url=cache.get(path)
  if(url){cache.delete(path);URL.revokeObjectURL(url)}
}
