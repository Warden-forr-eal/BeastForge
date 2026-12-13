"""Reusable landmark-driven facial sculpting on the implicit anatomy engine.
Coordinates Z up; eye direction can be oblique. Features are not tied to a species.
"""
from dataclasses import dataclass
import numpy as np
from anatomy import ellipsoid,segment,combine,vec,normalized

@dataclass(frozen=True)
class Eye:
    center: tuple
    normal: tuple
    width: float
    height: float
    depth: float
    def frame(self):
        n=normalized(self.normal); u=normalized(np.cross((0,0,1),n)); v=np.cross(n,u)
        return u,v,n

def eye_at(field,origin,direction,length,width,height,depth,recess=.35):
    if min(width,height,depth)<=0 or not 0<=recess<1:raise ValueError('Invalid eye dimensions or recess')
    p,n=field.anchor(origin,direction,length); n=normalized(-vec(direction))
    if abs(n[2])>.95:raise ValueError('Eye direction too vertical')
    return Eye(tuple(p-n*depth*recess),tuple(n),width,height,depth)

def socket(field,eye,clearance=1.18,blend=.025):
    if clearance<=1:raise ValueError('Socket must allow eye clearance')
    u,v,n=eye.frame(); c=vec(eye.center)+n*eye.depth*.16
    cutter=ellipsoid(c,(eye.width*clearance,eye.height*clearance,eye.depth*1.35),n,u)
    return field.cut(cutter,blend)

def ridge(field,points,radii,blend=.09):
    """Continuous brow, cheek or lip following authored landmarks."""
    if len(points)!=len(radii) or len(points)<2:raise ValueError('Need matching landmarks and radii')
    return field.union(combine([segment(a,b,ra,rb) for a,b,ra,rb in zip(points,points[1:],radii,radii[1:])],blend),blend)

def groove(field,points,radii,blend=.018):
    """Subtract an open surface crease. Check depth/connectivity after extraction."""
    if len(points)!=len(radii) or len(points)<2:raise ValueError('Need matching landmarks and radii')
    return field.cut(combine([segment(a,b,ra,rb) for a,b,ra,rb in zip(points,points[1:],radii,radii[1:])],blend),blend)

def eye_mesh(mesh,name,eye,materials,sides=32):
    """Closed oriented ellipsoidal eyeball with geometric iris/pupil bands.
    Width and height are semi-axes. Material order: sclera, iris rim, iris, pupil.
    """
    if len(materials)!=4 or min(eye.width,eye.height,eye.depth)<=0:raise ValueError('Invalid eye')
    u,v,n=eye.frame();c=vec(eye.center)
    # Back -> front; front cap material is the pupil. Extra rings resolve its edge.
    angles=np.array([-1.50,-1.05,-.55,0,.45,.72,.89,1.04,1.19,1.36,1.50])
    rows=[(tuple(c+n*eye.depth*np.sin(t)),eye.width*np.cos(t),eye.height*np.cos(t)) for t in angles]
    bands=[materials[0]]*5+[materials[1],materials[2],materials[2],materials[3],materials[3]]
    mesh.sweep(name,rows,bands,sides,reference=tuple(u))
