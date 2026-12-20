// A manual preset fixes the short edge of the 3D buffer, never the UI or
// pointer coordinates. Rotate a phone and the same pixel budget follows it.
const levels=[360,450,540,648,720,810,900,1080,1200,1440,1600,1800,2160]
export function storedHeight(n:unknown):number{
  return typeof n==='number' && (n===-1||levels.includes(n))?n:0
}
function ceiling(w:number,h:number){
  // Keep the full framebuffer plus postprocessing targets bounded on mobile.
  const pixels=navigator.maxTouchPoints>0&&Math.min(w,h)<1000?3600000:8294400
  const scale=Math.min(devicePixelRatio||1,4096/Math.max(w,h),Math.sqrt(pixels/(w*h)))
  return Math.max(1,Math.round(Math.min(w,h)*scale))
}
export function fixedDensity(w:number,h:number,target:number){
  const limit=ceiling(w,h)
  return (target<0?limit:Math.min(limit,target))/Math.min(w,h)
}
export function nextHeight(w:number,h:number,current:number,direction:number){
  const maximum=ceiling(w,h)
  const list=[0,...levels.filter(n=>n<maximum-2),-1]
  // If resizing clipped a fixed preset, its current output is the largest item.
  const pos=current>=maximum-2?list.length-1:Math.max(0,list.indexOf(current))
  return list[(pos+direction+list.length)%list.length]
}
export function sizeLabel(w:number,h:number,key:number){
  if(!key)return '自动'
  const ratio=fixedDensity(w,h,key)
  return Math.round(w*ratio)+' × '+Math.round(h*ratio)
}
