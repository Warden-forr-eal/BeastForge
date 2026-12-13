"""Coherent bounded regional proportion editing, including attached geometry."""
from dataclasses import dataclass
import numpy as np
from gesture import strain_report
@dataclass(frozen=True)
class Morph:
    center: tuple
    radii: tuple
    scale: tuple=(1.,1.,1.)
    offset: tuple=(0.,0.,0.)
    def delta(self,points):
        p=np.asarray(points,float);c,r,s,o=map(lambda a:np.asarray(a,float),(self.center,self.radii,self.scale,self.offset))
        if any(a.shape!=(3,) for a in (c,r,s,o)) or not np.isfinite(np.concatenate([c,r,s,o])).all() or min(r)<=0 or min(s)<=0:raise ValueError('Invalid morph')
        q=p-c;w=np.maximum(0.,1.-np.sum((q/r)**2,axis=1))**2
        return w[:,None]*(q*(s-1)+o)
def edit(mesh,morphs,*,strengths=(1.,.75,.5,.25),min_area=.28,min_edge=.45,max_edge=2.,ground=None):
    v=np.asarray(mesh.vertices,float);f=np.asarray([x[:3] for x in mesh.faces])-1
    if not morphs or not (0<min_area<=1 and 0<min_edge<=1<=max_edge):raise ValueError('Invalid morph settings')
    d=sum((m.delta(v) for m in morphs),np.zeros_like(v))
    if ground is not None:
        if not np.isfinite(ground):raise ValueError('Invalid ground')
        t=np.clip((v[:,2]-ground)/.35,0,1);d[:,2]*=t*t*(3-2*t)
    def raw(p):return np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
    n=raw(v);area=np.linalg.norm(n,axis=1)
    if min(area)<=1e-12:raise ValueError('Degenerate source')
    for s in strengths:
        if not 0<s<=1:raise ValueError('Invalid strength')
        p=v+d*s;nn=raw(p);a=np.linalg.norm(nn,axis=1)/area
        if min(a)<min_area or np.any(np.einsum('ij,ij->i',n,nn)<=0):continue
        r=strain_report(v,p,f)
        if r['min_edge_ratio']<min_edge or r['max_edge_ratio']>max_edge:continue
        mesh.vertices=list(map(tuple,p));return dict(r,strength=s,min_area_ratio=float(min(a)),max_displacement=float(np.linalg.norm(p-v,axis=1).max()))
    raise ValueError('Morph rejected; original mesh unchanged')
