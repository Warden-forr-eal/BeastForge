"""Topology-aware weight relaxation, preserving rigid attached components."""
import numpy as np
from scipy.sparse import coo_matrix,diags
from rig import validate_weights

def relax_weights(mesh,skeleton,j,w,*,rigid=None,steps=12,strength=.65):
    n=len(mesh.vertices);b=len(skeleton.bones);validate_weights(j,w,n,b)
    if type(steps)!=int or not 0<=steps<=100 or not 0<=strength<=1:raise ValueError('Invalid smoothing settings')
    f=np.array([t[:3] for t in mesh.faces])-1
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    a,c=np.concatenate([e,e[:,::-1]]).T
    graph=coo_matrix((np.ones(len(a)),(a,c)),shape=(n,n)).tocsr();graph=diags(1/np.maximum(np.asarray(graph.sum(1)).ravel(),1))@graph
    dense=np.zeros((n,b));np.add.at(dense,(np.arange(n)[:,None],j),w)
    fixed=np.zeros(n,bool)
    for face in mesh.faces:
        if rigid and face[3] in rigid:
            ix=np.array(face[:3])-1;fixed[ix]=True;dense[ix]=0;dense[ix,skeleton.ids[rigid[face[3]]]]=1
    seed=dense.copy()
    for _ in range(steps):
        dense=(1-strength)*dense+strength*(graph@dense);dense[fixed]=seed[fixed]
    ids=np.argsort(-dense,axis=1,kind='stable')[:,:min(4,b)];ww=np.take_along_axis(dense,ids,axis=1)
    if b<4:ids=np.pad(ids,((0,0),(0,4-b)));ww=np.pad(ww,((0,0),(0,4-b)))
    ww/=ww.sum(axis=1,keepdims=True);ids=ids.astype(np.uint16);validate_weights(ids,ww,n,b);return ids,ww

def gait_keys(limbs,amp):
    def gait(phase):
        p={'neck':((1,0,0),amp*.12*np.sin(phase)), 'head':((1,0,0),-amp*.12*np.sin(phase)), 'tail_0':((0,0,1),amp*.3*np.sin(phase)), 'tail_1':((0,0,1),amp*.4*np.sin(phase+.5))}
        for l in limbs:
            v=np.sin(phase+(0 if l.name in ('front_L','rear_R') else np.pi));p[l.name+'_upper']=((1,0,0),amp*v);p[l.name+'_lower']=((1,0,0),-amp*.60*v);p[l.name+'_foot']=((1,0,0),-amp*.25*v)
        return p
    return [(i*.2,gait(i*np.pi/4)) for i in range(9)]

def fast_clip(mesh,skeleton,j,w,keys,substeps=3):
    """Same area-ratio gate as motion_validation, using cached bind arrays."""
    from motion_validation import interpolate
    v=np.asarray(mesh.vertices,float);f=np.asarray([t[:3] for t in mesh.faces])-1;vh=np.c_[v,np.ones(len(v))]
    def area(p):return np.linalg.norm(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),axis=1)
    ref=area(v)
    if np.any(ref<1e-12):raise ValueError('Degenerate bind mesh')
    poses=[interpolate(skeleton,a[1],b[1],i/substeps) for a,b in zip(keys,keys[1:]) for i in range(substeps)]+[keys[-1][1]]
    low,high,fail=1.,1.,0
    for p in poses:
        _,d=skeleton.matrices(p);q=np.einsum('nkij,nj->nki',d[j],vh);x=np.einsum('nk,nki->ni',w,q)[:,:3];r=area(x)/ref;lo,hi=float(r.min()),float(r.max());low=min(low,lo);high=max(high,hi);fail+=int(lo<.12 or hi>2.8)
    return {'samples':len(poses),'failed_samples':fail,'min_area_ratio':low,'max_area_ratio':high,'passed':fail==0}
