"""Reusable art-direction, branching and layered-mantle construction for Z-up assets."""
from dataclasses import dataclass
from math import sin, cos, pi
import numpy as np
from anatomy import combine, segment, ellipsoid
from geometry import token

@dataclass(frozen=True)
class ArtBrief:
    identity: str
    focal_feature: str
    silhouette: str
    palette: dict
    budgets: dict
    def validate(self):
        if not all(isinstance(x,str) and x.strip() for x in (self.identity,self.focal_feature,self.silhouette)):raise ValueError('State an identity, focal feature and silhouette')
        if not {'base','shadow','light','accent'}.issubset(self.palette):raise ValueError('Missing material roles')
        for name,rgb in self.palette.items():
            token(name)
            if len(rgb)!=3 or not np.isfinite(rgb).all() or min(rgb)<0 or max(rgb)>1:raise ValueError('Invalid palette')
        if not self.budgets or any(type(v)!=int or v<=0 for v in self.budgets.values()):raise ValueError('Positive integer budgets required')
        return self
    def report(self,mesh,regions):
        counts={k:0 for k in self.budgets};unknown=[]
        for *_,g,mat in mesh.faces:
            region=regions(g)
            if region not in counts:unknown.append(g)
            else:counts[region]+=1
        return {'triangles':len(mesh.faces),'regions':counts,'budgets':self.budgets,'over_budget':[k for k in counts if counts[k]>self.budgets[k]],'unclassified':sorted(set(unknown))}

def branch_field(paths,blend=.06):
    """Paths of (XYZ,radius) nodes; branch roots should intersect their parents.
    The union produces continuous junctions instead of overlapping tines.
    """
    if not paths or any(len(p)<2 for p in paths):raise ValueError('Need branch paths')
    fields=[];lo=[];hi=[]
    for path in paths:
        for (a,ra),(b,rb) in zip(path,path[1:]):
            fields.append(segment(a,b,ra,rb))
        for p,r in path:
            p=np.asarray(p,float);lo.append(p-r);hi.append(p+r)
    pad=max(.08,blend*2)
    return combine(fields,blend),(np.min(lo,axis=0)-pad,np.max(hi,axis=0)+pad)

def tapered_chain(mesh,name,anchors,directions,lengths,widths,thickness,material,sides=12,steps=2,bend=(0,0,-.16),reference=(0,0,1)):
    """Generate a graded mantle/ruff/feather row from artist-authored root anchors.
    Each plate has a broad rooted shoulder, arched midline and tapered tip.
    Directions, lengths and widths are explicit per plate; roots should overlap skin.
    """
    n=len(anchors)
    if not n or not (n==len(directions)==len(lengths)==len(widths)) or min(*lengths,*widths,thickness)<=0:raise ValueError('Invalid row')
    for i,(p,d,l,w) in enumerate(zip(anchors,directions,lengths,widths)):
        p=np.array(p,float);d=np.array(d,float);norm=np.linalg.norm(d)
        if norm<1e-9:raise ValueError('Zero direction')
        d=d/norm;curve=np.array(bend)*l
        rows=[]
        for t,a,b in [(0,.75,.64),(.24,1,1),(.56,.72,.88),(.83,.38,.47),(1,0,0)]:
            rows.append((tuple(p+d*l*t+curve*t*t),thickness*a,w*b))
        mesh.curve_loft(f'{name}_{i}',rows,material,sides,steps,reference=reference,profile=lambda j,q:.88+.12*abs(cos(2*q)))

def blended_masses(specs,blend=.12):
    """Compile explicit ellipsoid/segment landmarks into a smooth anatomical field."""
    fields=[]
    for s in specs:
        if s[0]=='mass':fields.append(ellipsoid(*s[1:]))
        elif s[0]=='link':fields.append(segment(*s[1:]))
        else:raise ValueError('Unknown anatomical landmark')
    return combine(fields,blend)
