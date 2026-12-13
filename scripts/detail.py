"""Mesh-projected, region-controlled overlapping scale panels. No UVs required.
Projected spacing is not geodesic spacing; use local patches on visible surfaces.
"""
from dataclasses import dataclass
import numpy as np
from anatomy import normalized, vec
from geometry import token

@dataclass(frozen=True)
class Hit:
    point: np.ndarray
    normal: np.ndarray
    face: int

class MeshSurface:
    def __init__(self, mesh, groups=None):
        faces=[f for f in mesh.faces if groups is None or f[3] in groups]
        if not faces: raise ValueError('No source triangles')
        self.t=np.asarray(mesh.vertices,float)[np.asarray([f[:3] for f in faces])-1]
        self.e1=self.t[:,1]-self.t[:,0]; self.e2=self.t[:,2]-self.t[:,0]
        n=np.cross(self.e1,self.e2); lengths=np.linalg.norm(n,axis=1)
        if (lengths<1e-12).any():raise ValueError('Degenerate source triangle')
        self.n=n/lengths[:,None]
    def ray(self, origin, direction, length):
        o=vec(origin);d=normalized(direction)
        if not np.isfinite(length) or length<=0:raise ValueError('Positive ray length required')
        h=np.cross(d,self.e2);a=np.einsum('ij,ij->i',self.e1,h);valid=np.abs(a)>1e-10
        inv=np.divide(1.,a,out=np.zeros_like(a),where=valid);s=o-self.t[:,0]
        u=inv*np.einsum('ij,ij->i',s,h);q=np.cross(s,self.e1)
        v=inv*(q@d);t=inv*np.einsum('ij,ij->i',self.e2,q)
        valid &= (u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>=0)&(t<=length)
        if not valid.any():return None
        k=int(np.argmin(np.where(valid,t,np.inf)))
        return Hit(o+d*t[k],self.n[k],k)

@dataclass(frozen=True)
class Patch:
    origin: tuple
    direction: tuple
    across: tuple
    extent: tuple # min/max u, min/max v
    depth: float
    def frame(self):
        d=normalized(self.direction);u=vec(self.across);u=normalized(u-d*np.dot(u,d));v=np.cross(-d,u)
        if len(self.extent)!=4 or not np.isfinite(self.extent).all() or self.extent[0]>=self.extent[1] or self.extent[2]>=self.extent[3] or not np.isfinite(self.depth) or self.depth<=0:raise ValueError('Invalid patch bounds')
        return vec(self.origin),d,u,v

# Ordered CCW in patch plane; broad root toward +v, tapered tip toward -v.
OUTLINE=np.array([(0,-1),(.43,-.56),(1,.16),(.77,.82),(0,1),(-.77,.82),(-1,.16),(-.43,-.56)])
SCUTE=np.array([(0,-1),(.74,-.7),(1,0),(.80,.72),(0,1),(-.80,.72),(-1,0),(-.74,-.7)])
TRIS_PER_SCALE=48

def scale_patch(mesh, source, patch, name, spacing, size, relief, embed, materials, budget, region=None, style=None, min_facing=.40,profile="scale"):
    """Staggered projected rows; size is half-width/half-length. style(u,v,hit) may
    return (halfwidth,halflength,relief,top_material) or None to exclude a site.
    Every outline and inner-ring vertex is ray-projected onto source triangles.
    Closed shells deliberately overlap the skin and may overlap neighbors.
    Returns measured placement/rejection/budget statistics. Does not test collisions.
    """
    token(name);o,d,a,b=patch.frame();su,sv=spacing;w,l=size
    outline={"scale":OUTLINE,"scute":SCUTE}.get(profile)
    if outline is None:raise ValueError("Unknown profile")
    if not np.isfinite([su,sv,w,l,relief,embed,min_facing]).all() or min(su,sv,w,l,relief,embed)<=0 or not 0<min_facing<=1 or not isinstance(budget,int) or budget<0:raise ValueError('Invalid detail parameters')
    edge,crest,default=materials
    if any(k not in mesh.materials for k in materials):raise ValueError('Unknown material')
    u0,u1,v0,v1=patch.extent
    if (u1-u0)/su*(v1-v0)/sv>10000:raise ValueError('Patch too dense')
    counts={'placed':0,'missed':0,'masked':0,'steep_or_discontinuous':0,'budget_skipped':0,'triangles':0,'sites':[]}
    def hit(u,v):return source.ray(o+a*u+b*v,d,patch.depth)
    def good(h):return h is not None and np.dot(h.normal,-d)>=min_facing
    for row,v in enumerate(np.arange(v0,v1+1e-9,sv)):
      for u in np.arange(u0+(row%2)*su/2,u1+1e-9,su):
        if region and not region(u,v):counts['masked']+=1;continue
        h=hit(u,v)
        if h is None:counts['missed']+=1;continue
        if not good(h):counts['steep_or_discontinuous']+=1;continue
        params=style(u,v,h) if style else (w,l,relief,default)
        if params is None:counts['masked']+=1;continue
        ww,ll,rr,mat=params
        if not np.isfinite([ww,ll,rr]).all() or min(ww,ll,rr)<=0 or mat not in mesh.materials:raise ValueError('Invalid detail style')
        if counts['triangles']+TRIS_PER_SCALE>budget:counts['budget_skipped']+=1;continue
        rings=[];failed=False
        for shrink in (1.,.51):
            pts=[hit(u+x*ww*shrink,v+y*ll*shrink) for x,y in outline]
            if any(not good(p) or np.dot(p.normal,h.normal)<.45 or np.linalg.norm(p.point-h.point)>3*max(ww,ll) for p in pts):failed=True;break
            rings.append(pts)
        if failed:counts['steep_or_discontinuous']+=1;continue
        outer,inner=rings
        # Use normal offsets, with a buried bottom and a raised crown; shell winding outward.
        bot=[mesh.vertex(p.point-p.normal*embed) for p in outer]
        rim=[mesh.vertex(p.point+p.normal*rr*.12) for p in outer]
        mid=[mesh.vertex(p.point+p.normal*rr*(.58+.28*outline[i,1])) for i,p in enumerate(inner)]
        top=mesh.vertex(h.point+h.normal*rr);base=mesh.vertex(h.point-h.normal*embed)
        g=f'{name}_{counts["placed"]:04d}'
        for i in range(8):
            j=(i+1)%8
            mesh.tri(base,bot[j],bot[i],g,edge)
            mesh.tri(bot[i],bot[j],rim[j],g,edge);mesh.tri(bot[i],rim[j],rim[i],g,edge)
            mesh.tri(rim[i],rim[j],mid[j],g,mat);mesh.tri(rim[i],mid[j],mid[i],g,mat)
            mesh.tri(mid[i],mid[j],top,g,crest)
        counts['placed']+=1;counts['triangles']+=TRIS_PER_SCALE
        counts['sites'].append({'uv':[float(u),float(v)],'point':h.point.tolist(),'normal':h.normal.tolist(),'size':[float(ww),float(ll)],'material':mat})
    return counts
