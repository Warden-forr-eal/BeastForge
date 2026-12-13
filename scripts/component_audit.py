"""Connected-component and closed-shell orientation audit for toolkit OBJ files.
Connectivity is by shared edges; no welding or intersection detection is performed.
"""
from collections import defaultdict,Counter
from pathlib import Path
import argparse,json
from geometry import dot,cross
from audit_obj import audit

def components(path):
    vertices=[];faces=[];groups=[];g='default'
    for line in Path(path).read_text().splitlines():
        s=line.split('#',1)[0].split()
        if not s:continue
        if s[0]=='v':vertices.append(tuple(map(float,s[1:4])))
        elif s[0]=='g':g=' '.join(s[1:])
        elif s[0]=='f':faces.append(tuple(int(x.split('/')[0])-1 for x in s[1:]));groups.append(g)
    parent=list(range(len(faces)));edges=defaultdict(list)
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,f in enumerate(faces):
        for a,b in zip(f,f[1:]+f[:1]):
            key=tuple(sorted((a,b)))
            if edges[key]:parent[root(i)]=root(edges[key][0])
            edges[key].append(i)
    parts=defaultdict(list)
    for i in range(len(faces)):parts[root(i)].append(i)
    reports=[]
    for idx in parts.values():
        gs=Counter(groups[i] for i in idx);used={v for i in idx for v in faces[i]};origin=vertices[next(iter(used))]
        local=lambda i:tuple(x-y for x,y in zip(vertices[i],origin))
        edgecounts=Counter(tuple(sorted((a,b))) for i in idx for a,b in zip(faces[i],faces[i][1:]+faces[i][:1]))
        closed=all(c==2 for c in edgecounts.values());vol=sum(dot(local(a),cross(local(b),local(c)))/6 for a,b,c in (faces[i] for i in idx)) if closed else None
        reports.append({'triangles':len(idx),'groups':dict(gs),'closed':closed,'signed_volume':round(vol,8) if vol is not None else None,'bounds':[[min(vertices[i][a] for i in used),max(vertices[i][a] for i in used)] for a in range(3)]})
    return sorted(reports,key=lambda x:-x['triangles'])

def report(path,expected=None):
    r=audit(Path(path))
    if r['errors']:return r
    parts=components(path);r['components']=parts;r['component_count']=len(parts)
    if expected is not None and len(parts)!=expected:r['errors'].append(f'Expected {expected} edge-connected components; found {len(parts)}')
    r['orientation_review']=[i for i,p in enumerate(parts) if p['signed_volume'] is not None and p['signed_volume']<=0]
    if r['orientation_review']:r['warnings'].append('Nonpositive shell volume: inspect winding; inward cavity surfaces may be intentional')
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('obj',type=Path);p.add_argument('--components',type=int);a=p.parse_args();r=report(a.obj,a.components);print(json.dumps(r,indent=2));raise SystemExit(bool(r['errors']))
