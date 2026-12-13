"""Landmark-driven quadruped skeleton and constrained automatic skin weights.
Authored landmarks, not a biomechanical simulation or automatic species inference.
"""
from dataclasses import dataclass
import numpy as np
from scipy.sparse import coo_matrix,diags
from rig import Bone,Skeleton,validate_weights

@dataclass(frozen=True)
class Limb:
    name:str
    points:tuple
    parent:str
    def bones(self):
        if len(self.points)!=4:raise ValueError('Expected shoulder/hip, elbow/knee, wrist/hock, paw')
        a,b,c,d=self.points
        return [Bone(self.name+'_upper',self.parent,a,b),Bone(self.name+'_lower',self.name+'_upper',b,c),Bone(self.name+'_foot',self.name+'_lower',c,d)]

def quadruped(spine,tail,limbs):
    if len(spine)!=4 or len(tail)<2 or len(limbs)!=4:raise ValueError('Need four axial landmarks and four limbs')
    a,b,c,d=spine
    bones=[Bone('pelvis',None,a,b),Bone('chest','pelvis',b,c),Bone('neck','chest',c,d),Bone('head','neck',d,(d[0],d[1]+.2,d[2]))]
    for i,(p,q) in enumerate(zip(tail,tail[1:])):bones.append(Bone(f'tail_{i}','pelvis' if i==0 else f'tail_{i-1}',p,q))
    for limb in limbs:bones.extend(limb.bones())
    return Skeleton(bones)

def automatic_weights(mesh,skeleton,limbs,rigid=None,sigma=.19,steps=5):
    """Distance seed + mesh adjacency relaxation, limited to a side and anatomical region.
    Explicit rigid groups keep eyes/nose/ears locked to the skull. Four influences max.
    """
    if not np.isfinite(sigma) or sigma<=0 or type(steps)!=int or not 0<=steps<=30:raise ValueError('Invalid bind settings')
    v=np.asarray(mesh.vertices,float); n=len(v); f=np.array([x[:3] for x in mesh.faces])-1
    a=skeleton.heads;d=skeleton.tails-a;q=v[:,None,:]-a
    t=np.clip(np.einsum('nbi,bi->nb',q,d)/np.einsum('bi,bi->b',d,d),0,1)
    ds=np.sum((q-t[:,:,None]*d)**2,axis=2)
    allowed=np.ones_like(ds,dtype=bool)
    # Continuous body vertices cannot bind to the opposite limb. Distal limbs are
    # isolated from axial and other limb bones; near roots, axial influence is allowed.
    for limb in limbs:
        ids=[skeleton.ids[limb.name+'_'+s] for s in ('upper','lower','foot')]; root=np.asarray(limb.points[0]);side=np.sign(root[0]);allowed[:,ids]=v[:,0,None]*side>=-.015
    for i,p in enumerate(v):
        if p[2]>=min(l.points[0][2] for l in limbs)-.22:continue
        candidates=[l for l in limbs if p[0]*l.points[0][0]>0]
        if not candidates:continue
        l=min(candidates,key=lambda k:min(ds[i,skeleton.ids[k.name+'_'+s]] for s in ('upper','lower','foot')))
        root=np.asarray(l.points[0]);
        if p[2]<root[2]-.48 and abs(p[1]-root[1])<.85:
            allowed[i,:]=False;allowed[i,[skeleton.ids[l.name+'_'+s] for s in ('upper','lower','foot')]]=True
    ds[~allowed]=np.inf;w=np.exp(-(ds-ds.min(1,keepdims=True))/sigma**2);w/=w.sum(1,keepdims=True)
    rigid=rigid or {}; fixed=np.zeros(n,bool)
    for face in mesh.faces:
        if face[3] in rigid:
            ix=np.asarray(face[:3])-1;fixed[ix]=True;allowed[ix,:]=False;allowed[ix,skeleton.ids[rigid[face[3]]]]=True;w[ix,:]=0;w[ix,skeleton.ids[rigid[face[3]]]]=1
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0);i,j=np.concatenate([e,e[:,::-1]]).T
    graph=coo_matrix((np.ones(len(i)),(i,j)),shape=(n,n)).tocsr();graph=diags(1/np.maximum(np.asarray(graph.sum(1)).ravel(),1))@graph
    for _ in range(steps):
        new=.6*w+.4*(graph@w);new[~allowed]=0;new[fixed]=w[fixed];w=new/np.maximum(new.sum(1,keepdims=True),1e-30)
    ids=np.argsort(-w,axis=1,kind='stable')[:,:4];weights=np.take_along_axis(w,ids,axis=1);weights/=weights.sum(1,keepdims=True);ids=ids.astype(np.uint16);validate_weights(ids,weights,n,len(a));return ids,weights

def regional_weights(mesh,skeleton,limbs,rigid=None):
    """Continuous analytic 4-influence blend for forward-facing, standing quadrupeds.
    Transitions are tied to landmarks rather than a discontinuous nearest-bone mask.
    Uses Z as the monotonic limb-chain parameter; unsuitable for crouched or non-Z-up poses.
    """
    v=np.asarray(mesh.vertices,float);w=np.zeros((len(v),len(skeleton.bones)));x,y,z=v.T
    def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
    def chain_weights(values,knots,names):
        a=np.array(knots,float);assert np.all(np.diff(a)>0)
        i=np.clip(np.searchsorted(a,values)-1,0,len(a)-2);t=smooth((values-a[i])/(a[i+1]-a[i]));out=np.zeros_like(w);ids=np.array([skeleton.ids[n] for n in names]);out[np.arange(len(v)),ids[i]]=1-t;out[np.arange(len(v)),ids[i+1]]+=t;return out
    names=['pelvis','chest','neck','head'];knots=[skeleton.heads[skeleton.ids[n],1] for n in names];knots[-1]-=.10
    w=chain_weights(y,knots,names)
    tails=[b.name for b in skeleton.bones if b.name.startswith('tail_')];tailheads=[skeleton.heads[skeleton.ids[n],1] for n in tails];tailknots=[skeleton.tails[skeleton.ids[tails[-1]],1]]+tailheads[::-1]+[knots[0]]
    # Distal tail stays on the final bone. Avoid duplicate first two labels in interpolation.
    tailw=chain_weights(y,tailknots,[tails[-1]]+tails[::-1]+['pelvis']);mask=y<knots[0];w[mask]=tailw[mask]
    roots=np.array([l.points[0] for l in limbs]);mid=(max(roots[:,1])+min(roots[:,1]))/2
    for l in limbs:
        a,b,c,d=map(np.array,l.points);names=[l.name+'_foot',l.name+'_lower',l.name+'_upper'];ks=[c[2]-.02,b[2]-.16,b[2]+.18];lw=chain_weights(z,ks,names)
        side=np.sign(a[0]);lat=smooth((x*side-.055)/max(abs(a[0])*.62,.06));fore=a[1]>mid;long=smooth((y-mid)/max(abs(a[1]-mid)*.48,.08)) if fore else smooth((mid-y)/max(abs(a[1]-mid)*.48,.08));vertical=smooth((a[2]+.10-z)/.75);q=lat*long*vertical
        # Taper influence to zero outside each limb's longitudinal envelope, particularly on tail and muzzle.
        yy=np.array([a[1],b[1],c[1],d[1]]);q*=smooth((y-(yy.min()-.38))/.25)*smooth(((yy.max()+.40)-y)/.25)
        w=w*(1-q[:,None])+lw*q[:,None]
    for f in mesh.faces:
        if rigid and f[3] in rigid:
            ids=np.array(f[:3])-1;w[ids]=0;w[ids,skeleton.ids[rigid[f[3]]]]=1
    j=np.argsort(-w,axis=1,kind='stable')[:,:4];weights=np.take_along_axis(w,j,axis=1);weights/=weights.sum(1,keepdims=True);j=j.astype(np.uint16);validate_weights(j,weights,len(v),len(skeleton.bones));return j,weights
