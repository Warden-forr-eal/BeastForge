"""Reusable anisotropic anatomy and facial surface tools."""
import numpy as np
from anatomy import Field,ellipsoid,combine,vec,normalized
from anatomical_fields import chain,smoothstep
from face import Eye,socket,eye_mesh

def fusiform(points,widths,depths,blend=.045):
    """Union of directional elliptic masses sampled along a curved anatomical axis."""
    p=np.asarray(points,float);w=np.asarray(widths,float);d=np.asarray(depths,float)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or len(w)!=len(p) or len(d)!=len(p) or not np.isfinite(np.r_[p.ravel(),w,d]).all() or min(w)<=0 or min(d)<=0:raise ValueError('Invalid profile')
    fields=[]
    for i,(a,b) in enumerate(zip(p,p[1:])):
        l=np.linalg.norm(b-a)
        if l<1e-6:raise ValueError('Coincident landmarks')
        for t in (0,.5,1):
            fields.append(ellipsoid(a*(1-t)+b*t,(w[i]*(1-t)+w[i+1]*t,d[i]*(1-t)+d[i+1]*t,max(l*.65,.065)),b-a))
    return combine(fields,blend)

def creased_muzzle(field,points,radii,blend=.012):
    """Shallow crease using a tapered path; keep it at the exterior."""
    return field.cut(chain(points,radii,blend),blend)

def almond_eye(field,side,origin,normal,width,height,depth):
    n=normalized(normal);p,_=field.anchor(origin,-n,1.5);center=p-n*depth*.30;e=Eye(tuple(center),tuple(n),width,height,depth)
    return socket(field,e,clearance=1.15,blend=.012),e

def ear(mesh,name,side,base,tip,width,material,inner):
    """Tapered pinna, with a distinct inner face using circumferential material bands."""
    b,t=vec(base),vec(tip);mid=b*.43+t*.57+np.array([side*.035,0,0]);mesh.curve_loft(name,[(tuple(b),width*.55,width*.88),(tuple(mid),width*.39,width*.70),(tuple(t),0,0)],lambda i,angle:inner if np.cos(angle)>.38 else material,24,4,reference=(0,1,0))
