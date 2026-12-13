"""Reusable landmark-driven loft compiler for quadruped massing.
Z up, +Y forward. All dimensions are explicit design choices, not universal anatomy.
"""
from dataclasses import dataclass
from math import isfinite, dist

@dataclass(frozen=True)
class Section:
    center: tuple
    width: float
    depth: float
    def validate(self):
        if len(self.center)!=3 or not all(isfinite(v) for v in (*self.center,self.width,self.depth)) or min(self.width,self.depth)<=0:
            raise ValueError('Section needs finite center and positive radii')
        return self
    def row(self, side=1):
        x,y,z=self.center
        return ((side*x,y,z),self.width,self.depth)

@dataclass(frozen=True)
class Profile:
    name: str
    sections: tuple
    sides: int=24
    steps: int=3
    def validate(self):
        if len(self.sections)<2 or not 8<=self.sides<=64 or not 1<=self.steps<=8:raise ValueError('Invalid profile sampling')
        for s in self.sections:s.validate()
        if any(dist(a.center,b.center)<1e-5 for a,b in zip(self.sections,self.sections[1:])):raise ValueError('Duplicate landmarks')
        return self
    def build(self,mesh,material,side=1,reference=(1,0,0),suffix='',**kwargs):
        self.validate()
        if side not in (-1,1):raise ValueError('Invalid mirror side')
        mesh.curve_loft(self.name+suffix,[s.row(side) for s in self.sections],material,self.sides,self.steps,reference=reference,**kwargs)

def profile(name,rows,sides=24,steps=3):
    return Profile(name,tuple(Section(tuple(p),a,b) for p,a,b in rows),sides,steps).validate()

def stance_report(mesh,foot_groups,ground=0,tolerance=.04):
    """Check actual emitted contact geometry, not a claimed pose. No physics or collision test."""
    feet={}
    for group in foot_groups:
        ids={v for a,b,c,g,_ in mesh.faces if g==group for v in (a,b,c)}
        if not ids:raise ValueError('Missing foot group '+group)
        z=min(mesh.vertices[i-1][2] for i in ids)
        feet[group]={'min_z':round(z,6),'contact':abs(z-ground)<=tolerance}
    return {'feet':feet,'all_contact':all(f['contact'] for f in feet.values()),'lowest_vertex':round(min(p[2] for p in mesh.vertices),6)}
