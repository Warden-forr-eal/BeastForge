"""Region-scoped sculpting, palette fields and directional surface attachments.
Artist-authored shape controls, not a physical anatomy simulator."""
from dataclasses import dataclass
import numpy as np
from detail import MeshSurface
from geometry import unit
from copy import deepcopy

@dataclass(frozen=True)
class Form:
    center:tuple
    radii:tuple
    amount:float
    direction:tuple|None=None
    def weight(self,p):
        r=np.asarray(self.radii,float);c=np.asarray(self.center,float)
        if r.shape!=(3,) or c.shape!=(3,) or not np.isfinite([*r,*c,self.amount]).all() or min(r)<=0:raise ValueError('Invalid regional form')
        q=((p-c)/r)**2;return np.maximum(0,1-q.sum(axis=-1))**2

def sculpt_regions(mesh,groups,forms,max_move=.12):
    """Bounded displacement of selected vertices, preserving untouched shells.
    Reject inverted or severely compressed faces. Does not check intersections."""
    if not groups or not np.isfinite(max_move) or max_move<=0:raise ValueError('Invalid sculpt bounds')
    v=np.asarray(mesh.vertices,float);f=np.asarray([x[:3] for x in mesh.faces])-1
    sel=np.array([g in groups for *_,g,m in mesh.faces]);active=np.zeros(len(v),bool);active[f[sel].ravel()]=True;active[f[~sel].ravel()]=False
    if not active.any():raise ValueError('No editable vertices')
    def raw(a):return np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]])
    base=raw(v);norm=np.zeros_like(v)
    for i in range(3):np.add.at(norm,f[:,i],base)
    norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-15)
    delta=np.zeros_like(v)
    for form in forms:
        d=norm if form.direction is None else np.array(unit(form.direction))
        delta+=form.amount*form.weight(v)[:,None]*d
    delta[~active]=0;delta*=np.minimum(1,max_move/np.maximum(np.linalg.norm(delta,axis=1),1e-15))[:,None]
    for strength in (1.,.75,.5,.25,.125):
        a=v+delta*strength;n=raw(a);ratio=np.linalg.norm(n,axis=1)/np.maximum(np.linalg.norm(base,axis=1),1e-15)
        if np.all(np.einsum('ij,ij->i',base,n)>0) and ratio.min()>=.2:
            mesh.vertices=[tuple(p) for p in a];return {'strength':strength,'max_move':float(np.linalg.norm(a-v,axis=1).max()),'min_area_ratio':float(ratio.min()),'changed_vertices':int(np.count_nonzero(np.linalg.norm(a-v,axis=1)>1e-10))}
    raise ValueError('Sculpt rejected: local geometry deteriorated')

@dataclass(frozen=True)
class ColorZone:
    name:str
    center:tuple
    radii:tuple
    strength:float=1.
    def weight(self,p):return self.strength*Form(self.center,self.radii,0).weight(p)

def palette_zones(mesh,groups,base,zones,threshold=.13):
    """Deterministic spatial palette, coherent regions instead of random faces."""
    if base not in mesh.materials or any(z.name not in mesh.materials for z in zones):raise ValueError('Unknown color')
    if not 0<=threshold<=1:raise ValueError('Invalid threshold')
    v=np.asarray(mesh.vertices);out=[];counts={}
    for a,b,c,g,m in mesh.faces:
        if g in groups:
            p=v[np.array([a,b,c])-1].mean(0);scores=[z.weight(p) for z in zones]
            m=zones[int(np.argmax(scores))].name if scores and max(scores)>=threshold else base
            counts[m]=counts.get(m,0)+1
        out.append((a,b,c,g,m))
    mesh.faces=out;return counts

@dataclass(frozen=True)
class Strand:
    origin:tuple
    ray:tuple
    reach:float
    flow:tuple
    length:float
    width:float
    thickness:float
    lift:float
    material:str

def grow_strands(mesh,source,sites,name,budget,sides=10,steps=2):
    """Ray-anchored tapered leaf/feather/fur lock. Flow is projected to tangent.
    Roots embedded into source, tips arc outward. Independent closed shells."""
    if type(budget)!=int or budget<0:raise ValueError('Invalid budget')
    stats={'placed':0,'missed':0,'budget_skipped':0,'triangles':0,'roots':[]}
    for i,s in enumerate(sites):
        if min(s.reach,s.length,s.width,s.thickness)<=0 or s.material not in mesh.materials:raise ValueError('Invalid strand')
        h=source.ray(s.origin,s.ray,s.reach)
        if h is None or np.dot(h.normal,-np.array(unit(s.ray)))<.18:stats['missed']+=1;continue
        n=h.normal;d=np.asarray(unit(s.flow));d=d-n*(d@n)
        if np.linalg.norm(d)<.05:stats['missed']+=1;continue
        d/=np.linalg.norm(d);p=h.point;rows=[]
        for t,w,k in [(0,.48,.65),(.22,1,1),(.55,.83,.65),(.82,.46,.32),(1,0,0)]:
            center=p+d*s.length*t+n*(-s.thickness*.65+s.lift*(.5*t+.5*t*t))
            rows.append((tuple(center),s.thickness*k,s.width*w))
        # curve_loft has deterministic triangle count for a final pole.
        estimate=2*sides*steps*(len(rows)-1)
        if stats['triangles']+estimate>budget:stats['budget_skipped']+=1;continue
        prev=len(mesh.faces);mesh.curve_loft(f'{name}_{i:03d}',rows,s.material,sides,steps,reference=tuple(n));added=len(mesh.faces)-prev
        if stats['triangles']+added>budget:raise RuntimeError('Unexpected strand triangle count')
        stats['placed']+=1;stats['triangles']+=added;stats['roots'].append(p.tolist())
    return stats
