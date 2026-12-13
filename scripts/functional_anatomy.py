"""Bounded, role-driven artistic morphs of a comparative BodyPlan.
Not biomechanical predictions. Source plans remain immutable.
"""
from dataclasses import dataclass,replace
from math import isfinite, exp, sin, pi, cos, sqrt
from bodyplan import BodyPlan,Joint,Region
from geometry import add,sub,mul

@dataclass(frozen=True)
class Function:
    load:float=0
    propulsion:float=0
    streamlining:float=0
    reach:float=0
    def validate(self):
        if any(not isfinite(x) or not 0<=x<=1 for x in (self.load,self.propulsion,self.streamlining,self.reach)):
            raise ValueError('Function controls must be in [0,1]')

def adapt(plan:BodyPlan, function:Function):
    """Apply smooth proximal/distal profiles by region role; no named species dependency."""
    function.validate(); by=plan.validate(); f=function
    if plan.support=='hydrostatic':raise ValueError('Use hydrostatic arm profiles for this support type')
    changes=[]; regions=[]
    for r in plan.regions:
        role=r.role; new=[]
        for i,(a,b) in enumerate(r.radii):
            t=i/(len(r.radii)-1)
            belly=exp(-((t-.27)/.27)**2); mid=sin(pi*t)**2
            if role=='weight-bearing':
                scale=1+f.load*(.34+.30*belly)-f.propulsion*.12*(1-belly)
                u,v=scale,scale*(1+f.load*.10*belly)
            elif role=='propulsion':
                scale=1+f.propulsion*.58*belly+f.load*.25-f.propulsion*.13*t
                u,v=scale,scale*(1+f.propulsion*.13*belly)
            elif role=='axial support':
                u=1+f.load*.35*mid;v=1+f.load*.24*mid
            elif role=='axial propulsion':
                u=1-f.streamlining*.30*mid+f.propulsion*.12*(1-t)*mid
                v=1-f.streamlining*.22*mid+f.propulsion*.18*(1-t)*mid
            elif role=='caudal propulsion':
                u=1+f.propulsion*.32*mid;v=1+f.propulsion*.32*mid
            elif role in ('external support','jointed locomotion'):
                u=v=1+f.load*.30*(.4+.6*mid)+f.propulsion*.12*belly
            else:u=v=1
            new.append((a*u,b*v))
        regions.append(replace(r,radii=tuple(new)))
        changes.append({'region':r.name,'role':role,'radius_scale_range':[min(min(a/x,b/y) for (a,b),(x,y) in zip(new,r.radii)),max(max(a/x,b/y) for (a,b),(x,y) in zip(new,r.radii))]})
    # Reach extends foil span only, leaves root position and chord intact.
    foils=[]
    for foil in plan.foils:
        x0=foil.rows[0][0]
        rows=tuple((x0+(x-x0)*(1+.35*f.reach),y,z,c,h,k,t) for x,y,z,c,h,k,t in foil.rows)
        foils.append(replace(foil,rows=rows))
    result=replace(plan,regions=tuple(regions),foils=tuple(foils));result.validate()
    return result,changes

@dataclass(frozen=True)
class SoftArm:
    """A continuous tapered arm with authored centerline samples, not bone links."""
    name:str
    rows:tuple
    def stretch(self,factor):
        if not isfinite(factor) or not .65<=factor<=1.6:raise ValueError('Stretch outside study bounds')
        root=self.rows[0][0]
        return replace(self,rows=tuple((add(root,mul(sub(p,root),factor)),a/sqrt(factor),b/sqrt(factor)) for p,a,b in self.rows))
    def volume_proxy(self):
        from math import dist
        # Trapezoidal integral of cross-sectional areas along sampled centerline.
        return sum(dist(a[0],b[0])*pi*(a[1]*a[2]+b[1]*b[2])/2 for a,b in zip(self.rows,self.rows[1:]))
    def emit(self,mesh,material):
        mesh.curve_loft(self.name,self.rows,material,20,3)
