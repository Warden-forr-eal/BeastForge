"""Comparative body-plan graph, with explicit support architecture and appendage roles.
Coordinates Z up, +Y forward. Authored design landmarks, not measured specimens.
"""
from dataclasses import dataclass
from math import isfinite,dist
from surface import Surface
from geometry import add, mul, sub, unit

@dataclass(frozen=True)
class Joint:
    name:str
    pos:tuple
    parent:str|None=None

@dataclass(frozen=True)
class Region:
    name:str
    joints:tuple
    radii:tuple
    role:str
    material:str
    style:str='soft'

@dataclass(frozen=True)
class Foil:
    name:str
    root:str
    rows:tuple
    material:str

@dataclass(frozen=True)
class BodyPlan:
    name:str
    support:str
    joints:tuple
    regions:tuple
    foils:tuple=()
    def validate(self):
        if self.support not in ('endoskeleton','exoskeleton','hydrostatic'):
            raise ValueError('Unknown support architecture')
        by={j.name:j for j in self.joints}
        if len(by)!=len(self.joints) or sum(j.parent is None for j in self.joints)!=1:raise ValueError('Duplicate joints or incorrect root count')
        for j in self.joints:
            if len(j.pos)!=3 or not all(isfinite(v) for v in j.pos):raise ValueError('Invalid position')
            seen=set(); k=j
            while k.parent is not None:
                if k.name in seen or k.parent not in by:raise ValueError('Invalid parent graph')
                seen.add(k.name); k=by[k.parent]
        names=set()
        for r in self.regions:
            if r.name in names or r.style not in ('soft','segmented') or len(r.joints)!=len(r.radii) or len(r.joints)<2:raise ValueError('Invalid region')
            names.add(r.name)
            if any(k not in by for k in r.joints):raise ValueError('Unknown joint')
            if any(by[b].parent!=a for a,b in zip(r.joints,r.joints[1:])):raise ValueError('Region must follow hierarchy')
            if any(dist(by[a].pos,by[b].pos)<1e-6 for a,b in zip(r.joints,r.joints[1:])):raise ValueError('Coincident landmarks')
            if any(len(p)!=2 or min(p)<=0 or not all(isfinite(v) for v in p) for p in r.radii):raise ValueError('Invalid radii')
            if self.support=='exoskeleton' and r.style!='segmented':raise ValueError('Exoskeletal regions need segmented construction')
        for f in self.foils:
            if f.name in names or f.root not in by or len(f.rows)<2:raise ValueError('Invalid foil')
            if any(len(row)!=7 or not all(isfinite(v) for v in row) for row in f.rows):raise ValueError('Invalid foil rows')
            names.add(f.name)
        return by
    def compile(self,palette,structure_only=False):
        by=self.validate(); m=Surface()
        for n,c in palette.items():m.material(n,c)
        if structure_only:
            m.material('support',(.70,.59,.39));m.material('joint',(.92,.79,.52))
            for j in self.joints:
                m.oval('joint_'+j.name,j.pos,(.065,)*3,'joint',10,5)
                if j.parent:
                    a=by[j.parent].pos;b=j.pos
                    if dist(a,b)>1e-6:m.sweep('link_'+j.name,[(a,.035,.035),(b,.035,.035)],'support',8)
            return m
        for r in self.regions:
            points=[by[k].pos for k in r.joints]
            if r.style=='soft':
                # Explicit taper at ends; overlap root in trunk where needed.
                rows=[(p,*rad) for p,rad in zip(points,r.radii)]
                m.curve_loft(r.name,rows,r.material,24,4,reference=(1,0,0))
            else:
                # Independent tapered sclerite-like shells with small gaps at hinges.
                for i,(a,b) in enumerate(zip(points,points[1:])):
                    ra,rb=r.radii[i:i+2]; v=sub(b,a)
                    def row(t,k):return (add(a,mul(v,t)),ra[0]*(1-t)*k+rb[0]*t*k,ra[1]*(1-t)*k+rb[1]*t*k)
                    m.curve_loft(f'{r.name}_{i}',[row(.035,.75),row(.19,1),row(.80,1),row(.965,.7)],r.material,18,2)
                for i,p in enumerate(points[1:-1],1):
                    a,b=r.radii[i];rad=min(a,b)*.72;m.oval(f'{r.name}_hinge{i}',p,(rad,)*3,'hinge',12,6)
        for f in self.foils:
            x,y,z=by[f.root].pos
            m.foil(f.name,[(x+a,y+b,z+c,d,e,g,h) for a,b,c,d,e,g,h in f.rows],f.material,20)
        return m

def paired(joints,regions,name,parent,coords,radii,role,mat,style='soft'):
    """Mirror authored limb chains across X. Root attachment is explicit."""
    for s,side in ((-1,'L'),(1,'R')):
        names=[];p=parent
        for i,(x,y,z) in enumerate(coords):
            n=f'{name}_{side}{i}';joints.append(Joint(n,(s*x,y,z),p));names.append(n);p=n
        regions.append(Region(name+'_'+side,tuple(names),tuple(radii),role,mat,style))
