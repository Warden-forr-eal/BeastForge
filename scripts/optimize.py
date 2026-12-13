"""Conservative feature-aware quadric edge collapse for BeastForge static triangle OBJ.
Preserves group/material seam vertices, protected groups and boundary vertices.
Not a UV/rig-preserving or animation-retopology tool.
"""
import argparse, heapq, json, math
from collections import defaultdict, Counter
from fnmatch import fnmatchcase
from pathlib import Path
import numpy as np
from geometry import Mesh
from audit_obj import audit
from component_audit import report


def read_mesh(path):
    path=Path(path); m=Mesh(); g='default'; mat=None
    for line in path.read_text().splitlines():
        a=line.split('#',1)[0].split()
        if not a: continue
        if a[0]=='v': m.vertex(tuple(map(float,a[1:])))
        elif a[0]=='mtllib':
            if len(a)!=2 or Path(a[1]).name!=a[1]: raise ValueError('Only local MTL supported')
            n=None
            for row in (path.parent/a[1]).read_text().splitlines():
                b=row.split()
                if not b: continue
                if b[0]=='newmtl': n=b[1]
                elif b[0]=='Kd': m.material(n,tuple(map(float,b[1:])))
        elif a[0]=='g': g=a[1]
        elif a[0]=='usemtl': mat=a[1]
        elif a[0]=='f':
            if len(a)!=4 or any(not x.isdecimal() for x in a[1:]): raise ValueError('Only positive XYZ triangle indices supported; UVs/normals unsupported')
            m.tri(*map(int,a[1:]),g,mat)
        elif a[0] in ('vt','vn','l','p','s'): raise ValueError('Unsupported attributes; refusing lossy import')
        elif a[0] not in ('o',): raise ValueError('Unsupported OBJ directive: '+a[0])
    return m


def simplify(mesh, target, protect=(), feature_angle=50., max_error=.012, normal_angle=50.):
    """Return a new mesh and diagnostics. target is a best-effort upper budget.
    max_error is maximum accumulated QEM RMS plane error / bounding-box diagonal,
    not a Hausdorff bound. Protect glob patterns retain complete named groups.
    """
    if not isinstance(target,int) or target<4 or not 0<feature_angle<=180 or not 0<normal_angle<90 or not math.isfinite(max_error) or max_error<=0: raise ValueError('Invalid optimizer settings')
    v=np.array(mesh.vertices,dtype=float); f=np.array([x[:3] for x in mesh.faces],dtype=int)-1
    labels=[x[3:] for x in mesh.faces]; n=len(f); nv=len(v)
    if n==0 or nv==0 or f.min()<0 or f.max()>=nv: raise ValueError('Invalid mesh')
    scale=float(np.linalg.norm(np.ptp(v,axis=0))); origin=v.mean(axis=0)
    if scale<=0: raise ValueError('Invalid bounds')
    v=(v-origin)/scale
    raw=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); length=np.linalg.norm(raw,axis=1)
    if np.any(length<1e-12): raise ValueError('Degenerate input triangle')
    normals=raw/length[:,None]; live=np.ones(n,dtype=bool); active=np.ones(nv,dtype=bool)
    incid=[set() for _ in v]; edges=defaultdict(set)
    def pairs(face):
        a,b,c=map(int,face);return ((min(a,b),max(a,b)),(min(b,c),max(b,c)),(min(c,a),max(c,a)))
    for i,face in enumerate(f):
        for x in face:incid[x].add(i)
        for e in pairs(face):edges[e].add(i)
    if any(len(s)>2 for s in edges.values()):raise ValueError('Nonmanifold input')
    locked=np.zeros(nv,dtype=bool); cos_feature=math.cos(math.radians(feature_angle)); cos_normal=math.cos(math.radians(normal_angle))
    for e,adj in edges.items():
        if len(adj)!=2:locked[list(e)]=True;continue
        a,b=adj
        if labels[a]!=labels[b] or float(normals[a]@normals[b])<cos_feature:locked[list(e)]=True
    # Also lock vertices touching multiple labels even if the seam meets only at a point.
    for i,ids in enumerate(incid):
        ls={labels[j] for j in ids}
        if len(ls)>1 or any(fnmatchcase(g,p) for g,_ in ls for p in protect):locked[i]=True
    # Each face contributes an area-weighted plane quadric and a normalization weight.
    planes=np.column_stack((normals,-np.einsum('ij,ij->i',normals,v[f[:,0]])))
    fq=planes[:,:,None]*planes[:,None,:]*length[:,None,None]; q=np.zeros((nv,4,4)); w=np.zeros(nv)
    for k in range(3):np.add.at(q,f[:,k],fq);np.add.at(w,f[:,k],length)
    ver=np.zeros(nv,dtype=int); heap=[]; serial=0; rejection=Counter()
    def enqueue(a,b):
        nonlocal serial
        if a>b:a,b=b,a
        if a==b or not active[a] or not active[b] or locked[a] or locked[b] or len(edges.get((a,b),()))!=2:return
        Q=q[a]+q[b]; delta=v[b]-v[a]; base=np.r_[v[a],1.]; d=np.r_[delta,0.]
        # Constrain the solution to the existing edge; avoids remote QEM minima.
        den=float(d@Q@d); t=float(np.clip(-(d@Q@base)/den,0,1)) if den>1e-15 else .5
        pt=v[a]+t*delta; ph=np.r_[pt,1.]; cost=max(0.,float(ph@Q@ph))/max(w[a]+w[b],1e-20)
        if cost>max_error**2:return
        serial+=1;heapq.heappush(heap,(cost,serial,a,b,int(ver[a]),int(ver[b]),pt))
    for a,b in sorted(edges):enqueue(a,b)
    count=n; collapses=0
    while count>target and heap:
        _,_,a,b,va,vb,pt=heapq.heappop(heap)
        if not active[a] or not active[b] or va!=ver[a] or vb!=ver[b]:continue
        shared=edges.get((a,b),set()).copy()
        if len(shared)!=2:continue
        ia=incid[a].copy();ib=incid[b].copy(); affected=ia|ib
        na={int(x) for i in ia for x in f[i]}-{a,b};nb={int(x) for i in ib for x in f[i]}-{a,b}
        opp={int(x) for i in shared for x in f[i]}-{a,b}
        if na&nb!=opp or len(opp)!=2:rejection['link']+=1;continue
        remain=sorted(affected-shared); new=[]; sig=set();good=True
        for i in remain:
            face=np.where(f[i]==b,a,f[i]); key=tuple(sorted(map(int,face)))
            if key in sig or len(set(key))<3:good=False;break
            sig.add(key);new.append(face)
        if not good:rejection['duplicate']+=1;continue
        nf=np.array(new,dtype=int); pts=v[nf].copy();pts[nf==a]=pt
        rr=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]); ll=np.linalg.norm(rr,axis=1)
        if np.any(ll<1e-12) or np.any(np.einsum('ij,ij->i',rr,normals[remain])<ll*cos_normal):rejection['normal_or_area']+=1;continue
        # Remove old incidences, then add the replacement triangles.
        for i in affected:
            for x in f[i]:incid[x].remove(i)
            for e in pairs(f[i]):
                edges[e].remove(i)
                if not edges[e]:del edges[e]
        for i in shared:live[i]=False
        for j,i in enumerate(remain):
            f[i]=nf[j];normals[i]=rr[j]/ll[j]
            for x in f[i]:incid[x].add(i)
            for e in pairs(f[i]):edges[e].add(i)
        v[a]=pt; q[a]+=q[b]; w[a]+=w[b];active[b]=False
        # Requeue all edges incident to the changed one-ring; topology checks may change.
        touched=na|nb|{a,b}
        for x in touched:ver[x]+=1
        es={e for x in touched for i in incid[x] for e in pairs(f[i]) if x in e}
        for e in sorted(es):enqueue(*e)
        count-=2;collapses+=1
    out=Mesh();out.materials=dict(mesh.materials); remap={}
    for i in np.flatnonzero(live):
        for x in f[i]:
            if x not in remap:remap[x]=out.vertex(tuple(v[x]*scale+origin))
        out.tri(*(remap[x] for x in f[i]),*labels[i])
    return out,{'before':n,'after':len(out.faces),'target':target,'target_met':len(out.faces)<=target,'collapses':collapses,'locked_vertices':int(locked.sum()),'protected_patterns':list(protect),'rejections':dict(rejection),'max_error_normalized':max_error,'feature_angle_degrees':feature_angle,'normal_angle_degrees':normal_angle,'stop_reason':'budget reached' if len(out.faces)<=target else 'no eligible safe collapse'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--target',type=int,required=True);p.add_argument('--protect',action='append',default=[]);p.add_argument('--feature-angle',type=float,default=50);p.add_argument('--max-error',type=float,default=.012);a=p.parse_args()
    before=report(a.source)
    if before['errors']:raise SystemExit('Input audit failed: '+str(before['errors']))
    m,r=simplify(read_mesh(a.source),a.target,a.protect,a.feature_angle,a.max_error);m.write(a.output);after=report(a.output)
    r['audit_errors']=after['errors'];r['components_before']=before['component_count'];r['components_after']=after.get('component_count');r['boundary_edges_before']=before['boundary_edges'];r['boundary_edges_after']=after['boundary_edges'];r['orientation_review']=after.get('orientation_review');print(json.dumps(r,indent=2));raise SystemExit(bool(after['errors'] or before['component_count']!=after.get('component_count') or before['boundary_edges']!=after['boundary_edges'] or not r['target_met']))
if __name__=='__main__':main()
