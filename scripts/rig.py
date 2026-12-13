"""Hierarchical rigid bones, region-constrained skin weights and CPU linear blend skinning.
Coordinates match BeastForge (+Y forward, Z up); rotations use parent-relative rest axes.
"""
from dataclasses import dataclass
from fnmatch import fnmatchcase
import numpy as np
from geometry import Mesh, token

@dataclass(frozen=True)
class Bone:
    name: str
    parent: str | None
    head: tuple
    tail: tuple

class Skeleton:
    def __init__(self,bones):
        self.bones=tuple(bones); self.ids={}; self.heads=[]; self.parents=[]
        for i,b in enumerate(self.bones):
            token(b.name)
            if b.name in self.ids or (b.parent is not None and b.parent not in self.ids): raise ValueError('Duplicate bone or parent not earlier in hierarchy')
            h,t=np.asarray(b.head,float),np.asarray(b.tail,float)
            if h.shape!=(3,) or t.shape!=(3,) or not np.isfinite([h,t]).all() or np.linalg.norm(t-h)<1e-8: raise ValueError('Invalid bone landmarks')
            self.parents.append(-1 if b.parent is None else self.ids[b.parent]); self.ids[b.name]=i; self.heads.append(h)
        if not self.bones or self.parents.count(-1)!=1 or len(self.bones)>65535: raise ValueError('Require one root and at most 65535 bones')
        self.heads=np.array(self.heads); self.tails=np.array([b.tail for b in self.bones],float)
    def matrices(self,pose=None):
        """pose maps bone name to (axis_xyz, angle_degrees). Return current joint world matrices and rest-to-pose transforms."""
        pose=pose or {}; unknown=set(pose)-set(self.ids)
        if unknown: raise ValueError('Unknown pose bone: '+str(unknown))
        world=[]
        for i,b in enumerate(self.bones):
            p=self.parents[i]; local=np.eye(4); local[:3,3]=self.heads[i]-(self.heads[p] if p>=0 else 0)
            if b.name in pose: local[:3,:3]=rotation(*pose[b.name])
            world.append(world[p]@local if p>=0 else local)
        world=np.array(world); inv=np.repeat(np.eye(4)[None],len(world),axis=0);inv[:,:3,3]=-self.heads
        return world,world@inv
    def segments(self,pose=None):
        world,delta=self.matrices(pose)
        return world[:,:3,3],np.einsum('nij,nj->ni',delta[:,:3,:3],self.tails)+delta[:,:3,3]

def rotation(axis,deg):
    axis=np.asarray(axis,float)
    if axis.shape!=(3,) or not np.isfinite(axis).all() or np.linalg.norm(axis)<1e-10 or not np.isfinite(deg): raise ValueError('Invalid rotation')
    x,y,z=axis/np.linalg.norm(axis); a=np.deg2rad(deg); K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*(K@K)

def quaternion(axis,deg):
    rotation(axis,deg) # validation
    axis=np.asarray(axis,float); a=np.deg2rad(deg)/2
    return np.r_[axis/np.linalg.norm(axis)*np.sin(a),np.cos(a)]

@dataclass(frozen=True)
class ChainRule:
    """Smooth piecewise weights across ordered projected anatomical landmarks.
    knots are (coordinate, bone_name); axis may point in any direction.
    """
    axis: tuple
    knots: tuple
    def weights(self,points,skeleton):
        axis=np.asarray(self.axis,float); knots=np.array([k[0] for k in self.knots],float)
        if axis.shape!=(3,) or not np.isfinite(axis).all() or np.linalg.norm(axis)<1e-10 or not len(knots) or not np.isfinite(knots).all() or np.any(np.diff(knots)<=0): raise ValueError('Invalid chain rule')
        p=points@(axis/np.linalg.norm(axis));out=np.zeros((len(points),len(skeleton.bones)))
        if len(knots)==1: out[:,skeleton.ids[self.knots[0][1]]]=1; return out
        i=np.clip(np.searchsorted(knots,p)-1,0,len(knots)-2); t=np.clip((p-knots[i])/(knots[i+1]-knots[i]),0,1); t=t*t*(3-2*t)
        ids=np.array([skeleton.ids[k[1]] for k in self.knots]); rows=np.arange(len(p));np.add.at(out,(rows,ids[i]),1-t);np.add.at(out,(rows,ids[i+1]),t)
        return out

@dataclass(frozen=True)
class DistanceRule:
    """Distance-based bind restricted to explicitly allowed bones (prevents cross-limb leakage)."""
    bones: tuple
    radius: float
    def weights(self,points,skeleton):
        if not self.bones or not np.isfinite(self.radius) or self.radius<=0 or len(set(self.bones))!=len(self.bones): raise ValueError('Invalid distance rule')
        ids=[skeleton.ids[b] for b in self.bones]; a=skeleton.heads[ids]; d=skeleton.tails[ids]-a; q=points[:,None,:]-a
        t=np.clip(np.einsum('nbi,bi->nb',q,d)/np.einsum('bi,bi->b',d,d),0,1)
        dist=np.sum((q-t[:,:,None]*d)**2,axis=2); score=-(dist-dist.min(axis=1,keepdims=True))/self.radius**2; w=np.exp(score)
        out=np.zeros((len(points),len(skeleton.bones)));out[:,ids]=w/w.sum(axis=1,keepdims=True);return out

def bind(mesh,skeleton,rules,default):
    """Assign up to four influences. Rules match group globs; first match wins.
    Shared vertices combine adjacent groups once, never duplicated. A string rule is rigid.
    """
    v=np.asarray(mesh.vertices,float); labels=[set() for _ in v]
    for a,b,c,g,m in mesh.faces:
        for j in (a,b,c):
            if not 1<=j<=len(v): raise ValueError('Invalid mesh index')
            labels[j-1].add(g)
    if any(not x for x in labels): raise ValueError('Unreferenced vertex')
    by={};
    for i,gs in enumerate(labels):
        for g in gs: by.setdefault(g,[]).append(i)
    weights=np.zeros((len(v),len(skeleton.bones)))
    for g,ids in by.items():
        rule=next((r for pattern,r in rules if fnmatchcase(g,pattern)),default)
        if isinstance(rule,str): weights[ids,skeleton.ids[rule]]+=1
        else: weights[ids]+=rule.weights(v[ids],skeleton)
    j=np.argsort(-weights,axis=1,kind='stable')[:,:4]; w=np.take_along_axis(weights,j,axis=1)
    if j.shape[1]<4:
        pad=4-j.shape[1]; j=np.pad(j,((0,0),(0,pad)));w=np.pad(w,((0,0),(0,pad)))
    w/=w.sum(axis=1,keepdims=True);validate_weights(j,w,len(v),len(skeleton.bones));return j.astype(np.uint16),w

def validate_weights(j,w,n,b):
    j,w=np.asarray(j),np.asarray(w)
    if j.shape!=(n,4) or w.shape!=(n,4) or not np.issubdtype(j.dtype,np.integer) or np.any(j<0) or np.any(j>=b) or not np.isfinite(w).all() or np.any(w<0) or not np.allclose(w.sum(axis=1),1,atol=1e-6): raise ValueError('Invalid skin weights')

def deform(mesh,skeleton,j,w,pose=None):
    v=np.asarray(mesh.vertices,float);validate_weights(j,w,len(v),len(skeleton.bones));_,d=skeleton.matrices(pose)
    q=np.einsum('nkij,nj->nki',d[j,:,:],np.c_[v,np.ones(len(v))]);xyz=np.einsum('nk,nki->ni',w,q)[:,:3]
    result=Mesh();result.vertices=list(map(tuple,xyz));result.faces=list(mesh.faces);result.materials=dict(mesh.materials);return result

def deformation_report(mesh,posed):
    if mesh.faces!=posed.faces:raise ValueError('Topology changed')
    f=np.asarray([x[:3] for x in mesh.faces])-1
    def areas(m):
        v=np.asarray(m.vertices);return np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
    a,b=areas(mesh),areas(posed)
    if np.any(a<1e-12):raise ValueError('Degenerate bind mesh')
    r=b/a
    return {'triangles':len(f),'minimum_area_ratio':float(r.min()),'maximum_area_ratio':float(r.max()),'collapsed_triangles':int((r<.05).sum()),'extreme_stretch_triangles':int((r>3).sum()),'max_displacement':float(np.linalg.norm(np.asarray(mesh.vertices)-posed.vertices,axis=1).max())}
