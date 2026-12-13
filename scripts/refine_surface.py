"""Bounded, feature-aware Taubin surface relaxation on selected closed mesh groups."""
from fnmatch import fnmatchcase
import numpy as np
from scipy.sparse import coo_matrix,diags

def relax(mesh,groups,iterations=4,max_move=.035,lock_seams=True):
    """Return counts and maximum displacement; mutates vertex coordinates only.
    Reject a pass that flips a triangle or reduces its area below 10% of the input.
    This is local validation, not a global intersection check.
    """
    if not groups or not isinstance(iterations,int) or not 1<=iterations<=30 or not np.isfinite(max_move) or max_move<=0:raise ValueError('Invalid relaxation settings')
    v=np.array(mesh.vertices,float);f=np.array([x[:3] for x in mesh.faces],int)-1
    selected=np.array([any(fnmatchcase(g,p) for p in groups) for *_,g,m in mesh.faces]); active=np.zeros(len(v),bool);active[f[selected].ravel()]=True;active[f[~selected].ravel()]=False
    if lock_seams:
        labels=[set() for _ in v]
        for face,(*_,g,m) in zip(f,mesh.faces):
            for i in face:labels[i].add((g,m))
        active &= np.array([len(l)==1 for l in labels])
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    i,j=np.concatenate([e,e[:,::-1]]).T
    a=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(v),len(v))).tocsr();deg=np.asarray(a.sum(1)).ravel();a=diags(1/np.maximum(deg,1))@a
    def raw(x):return np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
    base=raw(v);norm=np.linalg.norm(base,axis=1);orig=v.copy();passed=0
    for _ in range(iterations):
        candidate=v.copy()
        for rate in (.48,-.50):
            delta=(a@candidate-candidate)*rate;delta[~active]=0;candidate+=delta
        offset=candidate-orig;length=np.linalg.norm(offset,axis=1);candidate=orig+offset*np.minimum(1,max_move/np.maximum(length,1e-15))[:,None]
        rr=raw(candidate);area=np.linalg.norm(rr,axis=1)
        if np.any(area<norm*.1) or np.any(np.einsum('ij,ij->i',rr,base)<=0):break
        v=candidate;passed+=1
    mesh.vertices=[tuple(p) for p in v]
    return {'eligible_vertices':int(active.sum()),'iterations_requested':iterations,'iterations_accepted':passed,'max_displacement':float(np.linalg.norm(v-orig,axis=1).max())}

def prune_micro_islands(mesh,groups,max_faces=12):
    """Remove explicitly selected tiny disconnected sampling artifacts only.
    Never removes the largest component of a group. Returns removal records.
    Call before binding/UV creation; retained vertex coordinates are unchanged.
    """
    if not groups or type(max_faces)!=int or max_faces<1:raise ValueError('Invalid pruning settings')
    from collections import defaultdict
    bygroup=defaultdict(list)
    for i,(*_,g,m) in enumerate(mesh.faces):
        if any(fnmatchcase(g,p) for p in groups):bygroup[g].append(i)
    remove=set(); records=[]
    for g,ids in bygroup.items():
        links=defaultdict(list)
        for i in ids:
            f=mesh.faces[i][:3]
            for a,b in zip(f,f[1:]+f[:1]):links[tuple(sorted((a,b)))].append(i)
        adj=defaultdict(set)
        for fs in links.values():
            for i in fs:adj[i].update(fs)
        unseen=set(ids);parts=[]
        while unseen:
            q=[unseen.pop()];part=set(q)
            while q:
                neighbors=adj[q.pop()]&unseen;unseen-=neighbors;part|=neighbors;q.extend(neighbors)
            parts.append(part)
        parts.sort(key=lambda p:(-len(p),min(p)))
        for p in parts[1:]:
            if len(p)<=max_faces:remove|=p;records.append({'group':g,'faces':len(p)})
    mesh.faces=[f for i,f in enumerate(mesh.faces) if i not in remove]
    used=sorted({i for f in mesh.faces for i in f[:3]});remap={i:j+1 for j,i in enumerate(used)}
    mesh.vertices=[mesh.vertices[i-1] for i in used];mesh.faces=[(*[remap[i] for i in f[:3]],*f[3:]) for f in mesh.faces]
    return records
