"""Anisotropic muscle forms, connected paw fields and anatomical color fields."""
import numpy as np
from anatomy import ellipsoid,segment,combine,vec

def muscle(a,b,width,depth,fullness=1.0,reference=(1,0,0)):
    a,b=vec(a),vec(b);l=np.linalg.norm(b-a)
    if not np.isfinite([width,depth,fullness]).all() or min(width,depth,fullness,l)<=0:raise ValueError('Invalid muscle')
    return ellipsoid((a+b)/2,(width*fullness,depth*fullness,l*.65),b-a,reference)
def chain(points,radii,blend=.08):
    if len(points)!=len(radii) or len(points)<2:raise ValueError('Mismatched chain')
    return combine([segment(a,b,r,s) for a,b,r,s in zip(points,points[1:],radii,radii[1:])],blend)
def paw(center,width,length,height,digits=4,blend=.035):
    c=vec(center)
    if not np.isfinite([width,length,height,blend]).all() or min(width,length,height)<=0 or not 2<=digits<=5:raise ValueError('Invalid paw')
    f=[ellipsoid(c,(width*.5,length*.39,height*.5))]
    for i in range(digits):
        t=(i-(digits-1)/2)/((digits-1)/2);p=c+np.array([t*width*.36,length*(.26-.07*abs(t)),-height*.12]);f.append(ellipsoid(p,(width/(digits*1.65),length*.22*(1-.12*abs(t)),height*.39)))
    return combine(f,blend)
def plane_marking(point,normal,base,dorsal,ventral,zlow,zhigh):
    if not zlow<zhigh:raise ValueError('Invalid palette bounds')
    if point[2]<zlow and normal[2]<.25:return ventral
    if point[2]>zhigh and normal[2]>.15:return dorsal
    return base

def smoothstep(lo,hi,x):
    if not np.isfinite([lo,hi]).all() or hi<=lo:raise ValueError('Invalid transition')
    t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)

def coat_palette(mesh,name,colors,steps=9):
    """Install a discretized color ramp for OBJ materials. Return ordered material names."""
    c=np.asarray(colors,float)
    if c.ndim!=2 or c.shape[1]!=3 or len(c)<2 or not np.isfinite(c).all() or min(c.ravel())<0 or max(c.ravel())>1 or not 3<=steps<=32:raise ValueError('Invalid ramp')
    names=[]
    for i,t in enumerate(np.linspace(0,len(c)-1,steps)):
        k=min(len(c)-2,int(t));v=c[k]*(1-(t-k))+c[k+1]*(t-k);n=f'{name}_{i:02d}';mesh.material(n,tuple(v));names.append(n)
    return names

def coat_sample(names,value):
    if len(names)<2 or not np.isfinite(value):raise ValueError('Invalid coat sample')
    return names[int(round(np.clip(value,0,1)*(len(names)-1)))]
