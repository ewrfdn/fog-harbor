import {lensGPU,lensGL} from './lens'
import { FRAME_SIZE,sources } from './shader'
import type {Hardware,Resources} from './assets'

export type Draw={first:number,count:number,offset:number,instances:number,kit:boolean}
export interface Commands {
  opaque:Draw[]
  blend:Draw[]
  bursts:Draw[]
  frame:Float32Array
  transforms:Float32Array
  used:number
}
export type Backend={kind:'WebGPU'|'WebGL 2',render:(list:Commands)=>void}
const INSTANCE_SIZE=80
const MAX_INSTANCE_COUNT=8192
const SHADOW=1536

export async function makeBackend(hw:Hardware,res:Resources,lost:(reason:string)=>void):Promise<Backend>{
  const shader=sources(res.geometry.materials)
  if(hw.device)return gpuBackend(hw.device,hw.canvas,res,shader.wg,lost)
  return glBackend(hw.gl!,res,shader,lost)
}
function slices(resource:Resources,fn:(buffer:Uint8Array,vbLength:number)=>void){
  for(const tag of ['harbour','cast'] as const){
    fn(resource[tag],resource.geometry[tag].vertexCount*24)
  }
}

async function gpuBackend(dev:GPUDevice,canvas:HTMLCanvasElement,res:Resources,code:string,lost:(message:string)=>void):Promise<Backend>{
  const format=navigator.gpu.getPreferredCanvasFormat()
  const ctx=canvas.getContext('webgpu')!
  ctx.configure({device:dev,format,alphaMode:'opaque'})
  dev.lost.then(reason=>{if(reason.reason!=='destroyed')lost(reason.message||'GPU 被重置')})
  dev.onuncapturederror=ev=>{console.error(ev.error.message);lost(ev.error.message)}
  dev.pushErrorScope('validation')
  const module=dev.createShaderModule({code})
  const diag=await module.getCompilationInfo()
  const failures=diag.messages.filter(x=>x.type==='error')
  if(failures.length)throw Error(failures.map(x=>x.lineNum+': '+x.message).join('\n'))
  const vertex:GPUVertexBufferLayout={arrayStride:24,attributes:[
    {format:'float32x3',offset:0,shaderLocation:0},
    {format:'snorm8x4',offset:12,shaderLocation:1},
    {format:'unorm8x4',offset:16,shaderLocation:2},
    {format:'float16x2',offset:20,shaderLocation:3}
  ]}
  const instance:GPUVertexBufferLayout={arrayStride:INSTANCE_SIZE,stepMode:'instance',attributes:
    Array.from({length:5},(_,i)=>({format:'float32x4' as const,offset:i*16,shaderLocation:i+4}))}
  const layout=dev.createBindGroupLayout({entries:[
    {binding:0,visibility:GPUShaderStage.VERTEX|GPUShaderStage.FRAGMENT,buffer:{type:'uniform'}},
    {binding:1,visibility:GPUShaderStage.FRAGMENT,sampler:{type:'filtering'}},
    {binding:2,visibility:GPUShaderStage.FRAGMENT,texture:{viewDimension:'2d-array'}},
    {binding:3,visibility:GPUShaderStage.FRAGMENT,texture:{}},
    {binding:4,visibility:GPUShaderStage.FRAGMENT,sampler:{type:'comparison'}},
    {binding:5,visibility:GPUShaderStage.FRAGMENT,texture:{sampleType:'depth'}},
    {binding:6,visibility:GPUShaderStage.FRAGMENT,texture:{}}
  ]})
  const shared=dev.createPipelineLayout({bindGroupLayouts:[layout]})
  const desc=(blend:boolean):GPURenderPipelineDescriptor=>({
    layout:shared, vertex:{module,entryPoint:'vertex',buffers:[vertex,instance]},
    primitive:{topology:'triangle-list',cullMode:'none'},
    fragment:{module,entryPoint:'fragment',targets:[{format,blend:blend?{
      color:{srcFactor:'src-alpha',dstFactor:'one-minus-src-alpha',operation:'add'},
      alpha:{srcFactor:'one',dstFactor:'one-minus-src-alpha',operation:'add'}
    }:undefined}]},
    depthStencil:{format:'depth24plus',depthWriteEnabled:!blend,depthCompare:'less-equal'}
  })
  const pipeline=Promise.all([dev.createRenderPipelineAsync(desc(false)),dev.createRenderPipelineAsync(desc(true)),
    dev.createRenderPipelineAsync({layout:'auto',vertex:{module,entryPoint:'depth',buffers:[vertex,instance]},
      primitive:{topology:'triangle-list',cullMode:'none'},depthStencil:{format:'depth24plus',depthWriteEnabled:true,depthCompare:'less',depthBias:1,depthBiasSlopeScale:1.25}}),
    dev.createRenderPipelineAsync({layout:'auto',vertex:{module,entryPoint:'mirrorVertex',buffers:[vertex,instance]},
      fragment:{module,entryPoint:'mirrorFragment',targets:[{format}]},
      primitive:{topology:'triangle-list',cullMode:'none'},depthStencil:{format:'depth24plus',depthWriteEnabled:true,depthCompare:'less'}}),
    dev.createRenderPipelineAsync({layout:shared,vertex:{module,entryPoint:'fireVertex',buffers:[vertex,instance]},
      primitive:{topology:'triangle-list',cullMode:'none'},
      fragment:{module,entryPoint:'fireFragment',targets:[{format,blend:{
        color:{srcFactor:'one',dstFactor:'one',operation:'add'},
        alpha:{srcFactor:'zero',dstFactor:'one',operation:'add'}
      }}]},depthStencil:{format:'depth24plus',depthWriteEnabled:false,depthCompare:'less-equal'}})])
  const global=dev.createBuffer({size:FRAME_SIZE*4,usage:GPUBufferUsage.UNIFORM|GPUBufferUsage.COPY_DST})
  const dynamic=dev.createBuffer({size:MAX_INSTANCE_COUNT*INSTANCE_SIZE,usage:GPUBufferUsage.VERTEX|GPUBufferUsage.COPY_DST})
  const shadow=dev.createTexture({size:[SHADOW,SHADOW],format:'depth24plus',usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.TEXTURE_BINDING})
  const shadowView=shadow.createView()
  const geometry:{vb:GPUBuffer,ib:GPUBuffer}[]=[]
  slices(res,(data,n)=>{
    const upload=(from:number,len:number,kind:number)=>{
      const buffer=dev.createBuffer({size:len,usage:kind|GPUBufferUsage.COPY_DST})
      for(let off=0;off<len;off+=4194304){
        dev.queue.writeBuffer(buffer,off,data.buffer as ArrayBuffer,data.byteOffset+from+off,Math.min(4194304,len-off))
      }
      return buffer
    }
    geometry.push({vb:upload(0,n,GPUBufferUsage.VERTEX),ib:upload(n,data.byteLength-n,GPUBufferUsage.INDEX)})
  })
  function textures(images:ImageBitmap[]){
    const dim=images[0].width
    const levels=Math.floor(Math.log2(dim))+1
    const tex=dev.createTexture({size:[dim,dim,images.length],format:'rgba8unorm',mipLevelCount:levels,
      usage:GPUTextureUsage.COPY_DST|GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.TEXTURE_BINDING})
    const scratch=document.createElement('canvas')
    const paint=scratch.getContext('2d',{alpha:false})!
    for(let k=0;k<levels;k++){
      const size=Math.max(1,dim>>k)
      scratch.width=size;scratch.height=size
      paint.imageSmoothingEnabled=true
      paint.imageSmoothingQuality='high'
      images.forEach((img,i)=>{
        if(k>0)paint.drawImage(img,0,0,size,size)
        dev.queue.copyExternalImageToTexture({source:k?scratch:img},{texture:tex,mipLevel:k,origin:[0,0,i]},[size,size])
      })
    }
    return tex
  }
  const maps=textures(res.atlas)
  const basin=textures([res.field])
  const sampler=dev.createSampler({minFilter:'linear',magFilter:'linear',mipmapFilter:'linear',addressModeU:'repeat',addressModeV:'repeat'})
  const comparison=dev.createSampler({compare:'less-equal',minFilter:'linear',magFilter:'linear'})
  const frameBinding={binding:0,resource:{buffer:global}}
  let mirror:GPUTexture,mirrorZ:GPUTexture,mirrorView:GPUTextureView,mirrorDepth:GPUTextureView,bind:GPUBindGroup
  function mirrorSize(w:number,h:number){
    const width=Math.max(1,w>>1),height=Math.max(1,h>>1)
    if(mirror && mirror.width===width && mirror.height===height)return
    mirror?.destroy();mirrorZ?.destroy()
    mirror=dev.createTexture({size:[width,height],format,usage:GPUTextureUsage.RENDER_ATTACHMENT|GPUTextureUsage.TEXTURE_BINDING})
    mirrorZ=dev.createTexture({size:[width,height],format:'depth24plus',usage:GPUTextureUsage.RENDER_ATTACHMENT})
    mirrorView=mirror.createView();mirrorDepth=mirrorZ.createView()
    bind=dev.createBindGroup({layout,entries:[frameBinding,{binding:1,resource:sampler},
      {binding:2,resource:maps.createView({dimension:'2d-array'})},{binding:3,resource:basin.createView()},
      {binding:4,resource:comparison},{binding:5,resource:shadowView},{binding:6,resource:mirrorView}]})
  }
  const [solid,blend,shadowPass,mirrorPass,burstPass]=await pipeline
  const mirrorBind=dev.createBindGroup({layout:mirrorPass.getBindGroupLayout(0),entries:[frameBinding]})
  const depthBind=dev.createBindGroup({layout:shadowPass.getBindGroupLayout(0),entries:[frameBinding]})
  const lens=lensGPU(dev,format)
  let target:GPUTextureView
  const problem=await dev.popErrorScope()
  if(problem)throw Error(problem.message)
  let depth:GPUTexture
  function execute(pass:GPURenderPassEncoder,draws:Draw[]){
    let last=-1
    for(let j=0;j<draws.length;j++){
      const cmd=draws[j]
      const id=cmd.kit?1:0
      if(last!==id){
        pass.setVertexBuffer(0,geometry[id].vb)
        pass.setIndexBuffer(geometry[id].ib,'uint32')
        last=id
      }
      pass.drawIndexed(cmd.count,cmd.instances,cmd.first,0,cmd.offset)
    }
  }
  return {kind:'WebGPU',render:(list:Commands)=>{
    const texture=ctx.getCurrentTexture()
    if(!depth || depth.width!==texture.width || depth.height!==texture.height){
      depth?.destroy()
      target=lens.resize(texture.width,texture.height)
      depth=dev.createTexture({size:[texture.width,texture.height],format:'depth24plus',usage:GPUTextureUsage.RENDER_ATTACHMENT})
    }
    dev.queue.writeBuffer(global,0,list.frame.buffer as ArrayBuffer,0,FRAME_SIZE*4)
    dev.queue.writeBuffer(dynamic,0,list.transforms.buffer as ArrayBuffer,0,list.used*INSTANCE_SIZE)
    const cmd=dev.createCommandEncoder()
    if(list.frame[30]>.5)mirrorSize(texture.width,texture.height)
    else mirrorSize(1,1)
    if(list.frame[30]>.5){
      const s=cmd.beginRenderPass({colorAttachments:[],depthStencilAttachment:{view:shadowView,depthClearValue:1.,depthLoadOp:'clear',depthStoreOp:'store'}})
      s.setPipeline(shadowPass);s.setBindGroup(0,depthBind);s.setVertexBuffer(1,dynamic)
      execute(s,list.opaque)
      s.end()
      const m=cmd.beginRenderPass({
        colorAttachments:[{view:mirrorView,loadOp:'clear',clearValue:[.059,.098,.153,1],storeOp:'store'}],
        depthStencilAttachment:{view:mirrorDepth,depthClearValue:1.,depthLoadOp:'clear',depthStoreOp:'discard'}
      })
      m.setPipeline(mirrorPass);m.setBindGroup(0,mirrorBind);m.setVertexBuffer(1,dynamic)
      execute(m,list.opaque);execute(m,list.blend);m.end()
    }
    const pass=cmd.beginRenderPass({colorAttachments:[{view:target,loadOp:'clear',clearValue:[.053,.082,.121,1],storeOp:'store'}],
      depthStencilAttachment:{view:depth.createView(),depthClearValue:1.,depthLoadOp:'clear',depthStoreOp:'discard'}})
    pass.setVertexBuffer(1,dynamic)
    pass.setPipeline(solid)
    pass.setBindGroup(0,bind)
    execute(pass,list.opaque)
    pass.setPipeline(blend)
    execute(pass,list.blend)
    if(list.bursts.length){pass.setPipeline(burstPass);execute(pass,list.bursts)}
    pass.end()
    lens.resolve(cmd,texture.createView())
    dev.queue.submit([cmd.finish()])
  }}
}


function glBackend(gl:WebGL2RenderingContext,res:Resources,src:ReturnType<typeof sources>,lost:(reason:string)=>void):Backend{
  gl.canvas.addEventListener('webglcontextlost',event=>{event.preventDefault();lost('图形上下文中断')})
  function program(vs:string,fs:string){
    const prog=gl.createProgram()!
    for(const [type,code] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]] as const){
      const s=gl.createShader(type)!
      gl.shaderSource(s,code);gl.compileShader(s)
      if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s)||'着色器编译失败')
      gl.attachShader(prog,s);gl.deleteShader(s)
    }
    gl.linkProgram(prog)
    if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog)||'着色器链接失败')
    return {prog,location:gl.getUniformLocation(prog,'u[0]')}
  }
  const lens=lensGL(gl,program)
  const main=program(src.vertex,src.fragment)
  const fire=program(src.fire.vert,src.fire.frag)
  const reflect=program(src.water.vert,src.water.frag)
  const depth=program(src.depth,'#version 300 es\nprecision highp float;\nvoid main(){}')
  const dynamic=gl.createBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER,dynamic)
  gl.bufferData(gl.ARRAY_BUFFER,MAX_INSTANCE_COUNT*INSTANCE_SIZE,gl.DYNAMIC_DRAW)
  const geometry:WebGLVertexArrayObject[]=[]
  slices(res,(data,n)=>{
    const vao=gl.createVertexArray()!
    gl.bindVertexArray(vao)
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER,data.subarray(0,n),gl.STATIC_DRAW)
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer())
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,data.subarray(n),gl.STATIC_DRAW)
    gl.vertexAttribPointer(0,3,gl.FLOAT,false,24,0)
    gl.vertexAttribPointer(1,4,gl.BYTE,true,24,12)
    gl.vertexAttribPointer(2,4,gl.UNSIGNED_BYTE,true,24,16)
    gl.vertexAttribPointer(3,2,gl.HALF_FLOAT,false,24,20)
    for(let i=0;i<9;i++){
      gl.enableVertexAttribArray(i)
      if(i>=4)gl.vertexAttribDivisor(i,1)
    }
    geometry.push(vao)
  })
  gl.bindVertexArray(null)
  gl.activeTexture(gl.TEXTURE0)
  gl.bindTexture(gl.TEXTURE_2D_ARRAY,gl.createTexture())
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY,10,gl.RGBA8,512,512,res.atlas.length)
  res.atlas.forEach((img,i)=>gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,i,512,512,1,gl.RGBA,gl.UNSIGNED_BYTE,img))
  gl.generateMipmap(gl.TEXTURE_2D_ARRAY)
  gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)
  gl.activeTexture(gl.TEXTURE1)
  gl.bindTexture(gl.TEXTURE_2D,gl.createTexture())
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,res.field)
  gl.generateMipmap(gl.TEXTURE_2D)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)
  gl.activeTexture(gl.TEXTURE2)
  const shadows=gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D,shadows)
  gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,SHADOW,SHADOW)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
  const fbo=gl.createFramebuffer()!
  gl.bindFramebuffer(gl.FRAMEBUFFER,fbo)
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,shadows,0)
  gl.drawBuffers([gl.NONE])
  gl.readBuffer(gl.NONE)
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('深度缓冲区初始化失败')
  gl.bindFramebuffer(gl.FRAMEBUFFER,null)
  const mirrorFbo=gl.createFramebuffer()!
  const mirrorImage=gl.createTexture()!
  const mirrorDepth=gl.createRenderbuffer()!
  gl.activeTexture(gl.TEXTURE5)
  gl.bindTexture(gl.TEXTURE_2D,mirrorImage)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
  let echoW=0,echoH=0
  function mirrorSize(w:number,h:number){
    const width=Math.max(1,w>>1),height=Math.max(1,h>>1)
    if(echoW===width&&echoH===height)return
    echoW=width;echoH=height
    gl.activeTexture(gl.TEXTURE5)
    gl.bindTexture(gl.TEXTURE_2D,mirrorImage)
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,width,height,0,gl.RGBA,gl.UNSIGNED_BYTE,null)
    gl.bindFramebuffer(gl.FRAMEBUFFER,mirrorFbo)
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,mirrorImage,0)
    gl.bindRenderbuffer(gl.RENDERBUFFER,mirrorDepth)
    gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,width,height)
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,mirrorDepth)
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('水面缓冲区初始化失败')
  }
  gl.useProgram(main.prog)
  gl.uniform1i(gl.getUniformLocation(main.prog,'mirrorMap'),5)
  gl.uniform1i(gl.getUniformLocation(main.prog,'maps'),0)
  gl.uniform1i(gl.getUniformLocation(main.prog,'basin'),1)
  gl.uniform1i(gl.getUniformLocation(main.prog,'shadows'),2)
  gl.enable(gl.DEPTH_TEST)
  gl.depthFunc(gl.LEQUAL)
  gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
  gl.bindBuffer(gl.ARRAY_BUFFER,dynamic)
  function execute(draws:Draw[]){
    let last=-1
    for(let j=0;j<draws.length;j++){
      const cmd=draws[j]
      const id=cmd.kit?1:0
      if(id!==last){gl.bindVertexArray(geometry[id]);last=id}
      const offset=cmd.offset*INSTANCE_SIZE
      for(let i=0;i<5;i++)gl.vertexAttribPointer(4+i,4,gl.FLOAT,false,INSTANCE_SIZE,offset+16*i)
      gl.drawElementsInstanced(gl.TRIANGLES,cmd.count,gl.UNSIGNED_INT,cmd.first*4,cmd.instances)
    }
  }
  return {kind:'WebGL 2',render:(list:Commands)=>{
    gl.bufferSubData(gl.ARRAY_BUFFER,0,list.transforms,0,list.used*20)
    gl.depthMask(true)
    gl.disable(gl.BLEND)
    if(list.frame[30]>.5){
      gl.viewport(0,0,SHADOW,SHADOW)
      gl.bindFramebuffer(gl.FRAMEBUFFER,fbo)
      gl.enable(gl.POLYGON_OFFSET_FILL)
      gl.polygonOffset(1.25,1.0)
      gl.clear(gl.DEPTH_BUFFER_BIT)
      gl.useProgram(depth.prog)
      gl.uniform4fv(depth.location,list.frame)
      execute(list.opaque)
      gl.disable(gl.POLYGON_OFFSET_FILL)
      mirrorSize(gl.drawingBufferWidth,gl.drawingBufferHeight)
      gl.viewport(0,0,echoW,echoH)
      gl.bindFramebuffer(gl.FRAMEBUFFER,mirrorFbo)
      gl.clearColor(.059,.098,.153,1.)
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
      gl.useProgram(reflect.prog)
      gl.uniform4fv(reflect.location,list.frame)
      execute(list.opaque);execute(list.blend)
      gl.bindFramebuffer(gl.FRAMEBUFFER,null)
    }else mirrorSize(1,1)
    lens.bind()
    gl.clearColor(.053,.082,.121,1.)
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
    gl.useProgram(main.prog)
    gl.uniform4fv(main.location,list.frame)
    execute(list.opaque)
    gl.depthMask(false)
    gl.enable(gl.BLEND)
    execute(list.blend)
    if(list.bursts.length){
      gl.useProgram(fire.prog)
      gl.uniform4fv(fire.location,list.frame)
      gl.blendFuncSeparate(gl.ONE,gl.ONE,gl.ZERO,gl.ONE)
      execute(list.bursts)
      gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
    }
    lens.resolve()
  }}
}

