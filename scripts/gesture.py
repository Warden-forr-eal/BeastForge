"""Landmark-driven static gesture warp. Z up, +Y forward.
One continuous spatial map for all shells, preserving shared locations.
Not an IK solver, rig, collision check, or physical balance simulation.
"""
from dataclasses import dataclass
from math import sin,cos,tanh,isfinite,radians
import numpy as np

def smooth(a,b,x):
    if not a<b: raise ValueError('Increasing falloff interval required')
    t=np.clip((np.asarray(x)-a)/(b-a),0,1)
    return t*t*(3-2*t)

@dataclass(frozen=True)
class Gesture:
    neck_y:float=1.1
    head_z:float=4.35
    head_y:float=2.15
    yaw_deg:float=15
    lift_deg:float=9
    neck_sway:float=.15
    front_stagger:float=.31
    rear_stagger:float=-.22
    tail_sweep:float=.55
    def validate(self):
        if not all(isfinite(x) for x in vars(self).values()):raise ValueError('Nonfinite gesture')
        if max(abs(self.yaw_deg),abs(self.lift_deg))>30 or max(abs(self.neck_sway),abs(self.front_stagger),abs(self.rear_stagger),abs(self.tail_sweep))>.8:raise ValueError('Gesture outside tested range')
    def apply(self,vertices):
        self.validate();p=np.asarray(vertices,dtype=float)
        if p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all():raise ValueError('Expected finite Nx3')
        x,y,z=p.T;out=p.copy()
        # Gradually stagger the stance; feet translate as a unit, not independently per toe.
        low=1-smooth(.48,2.85,z);side=np.tanh(x/0.24)
        front=smooth(-.85,.40,y)
        out[:,1]+=low*side*(self.rear_stagger*(1-front)+self.front_stagger*front)
        # Shift upper mass toward the supporting diagonal without lifting any foot.
        out[:,0]+=smooth(.5,2.75,z)*(1-smooth(3.3,4.2,z))*.065
        head=smooth(self.neck_y, self.neck_y+.72,y)*smooth(3.25,4.12,z)
        yaw=radians(self.yaw_deg)*head;lift=radians(self.lift_deg)*head
        qx=out[:,0].copy();qy=out[:,1]-self.head_y;qz=out[:,2]-self.head_z
        # Rotate muzzle upward and turn the gaze. Neck falloff carries attached features.
        ry=qy*np.cos(lift)-qz*np.sin(lift);rz=qy*np.sin(lift)+qz*np.cos(lift)
        out[:,0]=qx*np.cos(yaw)-ry*np.sin(yaw)+self.neck_sway*head
        out[:,1]=self.head_y+qx*np.sin(yaw)+ry*np.cos(yaw);out[:,2]=self.head_z+rz
        # Tail has independent smooth lateral sweep; no limb movement in this region.
        tail=1-smooth(-4.05,-2.38,y)
        out[:,0]+=self.tail_sweep*tail;out[:,2]+=.16*tail
        return out

def strain_report(before,after,faces):
    """Measure edge stretch on actual geometry; no self-intersection guarantee."""
    a,b=np.asarray(before),np.asarray(after);f=np.asarray(faces,dtype=int)
    edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    lengths=lambda v:np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
    old=lengths(a);new=lengths(b)
    if np.any(old<=1e-10):raise ValueError('Degenerate source edge')
    r=new/old
    return {'min_edge_ratio':float(r.min()),'max_edge_ratio':float(r.max()),'p95_absolute_change':float(np.percentile(abs(r-1),95))}
