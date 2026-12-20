// In-place lossless inverse of pack_geometry.plane_gzip. Extra memory is limited
// to one 384 KiB page independently of the overall size of the Blender city.
export function restore(bytes:Uint8Array,vertices:number,indices:number){
  if(bytes.length!==8+vertices*24+indices*4||bytes[0]!==70||bytes[1]!==72||bytes[2]!==48||bytes[3]!==50)
    throw Error('模型与网页的版本不一致，请刷新页面')
  const block=new DataView(bytes.buffer,bytes.byteOffset,8).getUint32(4,true)
  if(block!==16384)throw Error('不支持的模型格式')
  const temp=new Uint8Array(24*block)
  let pos=8
  for(const [count,width] of [[vertices,24],[indices,4]]){
    for(let base=0;base<count;base+=block){
      const n=Math.min(block,count-base),length=n*width
      temp.set(bytes.subarray(pos,pos+length))
      let src=0
      for(let channel=0;channel<width;channel++){
        let value=0,target=pos+channel
        const end=src+n
        while(src<end){
          value+=temp[src++]
          bytes[target]=value
          target+=width
        }
      }
      pos+=length
    }
  }
  return bytes.subarray(8)
}
