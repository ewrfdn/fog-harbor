"""Bake an XY data field for the harbour materials.
R = contact occlusion from collision volumes, G = water basins, B = wear and debris.
World coordinates are expressed in metres, data is linear and contains no photographs.
"""
import numpy as np, json, pathlib, zlib,struct
ROOT=pathlib.Path(__file__).resolve().parents[1]/'godot'/'assets'
anchors=json.loads((ROOT/'models'/'Layout.json').read_bytes())
size=3072
width=416.
dx=width/size
xx=np.arange(size,dtype=np.float32)*dx+dx*.5-208.
yy=np.arange(size,dtype=np.float32)*dx+dx*.5-165.
shape=(size,size)
occlusion=np.ones(shape,np.float32)
dirt=np.zeros(shape,np.float32)
rng=np.random.default_rng(45171)

def region(px,py,w):
    u,v=np.searchsorted(xx,(px-w,px+w))
    j,k=np.searchsorted(yy,(py-w,py+w))
    return np.s_[j:k,u:v],xx[None,u:v]-px,yy[j:k,None]-py

def noise(size_m):
    n=round(width/size_m)
    A=rng.standard_normal((n+2,n+2),dtype='f')
    pos=np.arange(size,dtype=np.float32)*n/size
    ind=pos.astype('i')
    p=pos-ind.astype('f')
    w=p*p*(3.-2.*p)
    rows=(1-w)*A[:,ind]+w*A[:,ind+1]
    return (1-w[:,None])*rows[ind,:]+w[:,None]*rows[ind+1,:]

for x,y,w,d,r,h in anchors['barriers']:
    idx,u,v=region(x,y,np.hypot(w,d)*.5+4.8)
    sx=np.maximum(0,np.abs(u*np.cos(r)-v*np.sin(r))-w*.5)
    sy=np.maximum(0,np.abs(u*np.sin(r)+v*np.cos(r))-d*.5)
    dist=np.hypot(sx,sy)
    occlusion[idx]=np.minimum(occlusion[idx],1.-.44*np.exp(-dist*3.8)-.43*np.exp(-dist/max(.32,min(1.45,h*.29))))
    dirt[idx]=np.maximum(dirt[idx],np.exp(-dist*.87)*rng.uniform(.14,.59))
for x,y,z,kind in anchors['steam']:
    if not kind:continue
    idx,u,v=region(x,y,6)
    dist=np.hypot(u,v)
    dirt[idx]+=np.maximum(0,1.-dist/5.)*.86
    occlusion[idx]*=np.minimum(1,.28+dist*.2)
# Erosion follows the curb instead of a repetitive tiling pattern.
rx=np.abs(np.remainder(xx[None,:]+32,64)-32)
ry=np.abs(np.remainder(yy[:,None]+36,72)-36)
d=np.minimum(rx,ry)
n1=noise(6.)
n2=noise(2.1)
n3=noise(.51)
n4=noise(.19)
gutter=np.exp(-np.abs(d-5.84)*1.15)
dirt+=gutter*.78+np.maximum(0,n1*.22+n2*.134+n3*.097+n4*.07)
dirt+=.11*n2+.095*n3+.13*n4
depth=.45+.119*noise(13.)+.123*n1+.147*n2+.061*n3+.039*n4+.16*gutter
depth-=.2*np.exp(-d*.79)
depth[yy>161,:]-=.15
# Weathering on the asphalt has different scales, from a few cm to a whole block.
packed=np.rint(np.stack([occlusion,depth,dirt],axis=2).clip(0.,1.)*255.).astype('uint8')
def chunk(t,raw):
    return struct.pack('>I',len(raw))+t+raw+struct.pack('>I',zlib.crc32(t+raw))
data=b''.join(b'\0'+row.tobytes() for row in packed)
raw=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',size,size,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(data,5))+chunk(b'IEND',b'')
(ROOT/'surfaces'/'Basin.png').write_bytes(raw)
print('Baked %d barriers, %d m, %.2f cm per sample.'%(len(anchors['barriers']),width,100*dx))

