"""Audit a positive-index triangle OBJ with optional MTL references. No dependencies."""
import argparse, collections, json, math, sys
from pathlib import Path
from geometry import sub,cross,dot

def audit(path):
    vertices=[]; triangles=[]; errors=[]; warnings=[]; groups=collections.Counter(); edges=collections.Counter(); directions=collections.Counter(); mat_names=set(); used=set(); libs=[]; group='default'
    for n,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
        s=line.split('#',1)[0].split()
        if not s: continue
        try:
            if s[0]=='v':
                if len(s)!=4: raise ValueError('Expected XYZ only')
                p=tuple(map(float,s[1:]));
                if not all(math.isfinite(x) for x in p): raise ValueError('Nonfinite vertex')
                vertices.append(p)
            elif s[0]=='g': group=' '.join(s[1:]) or 'default'
            elif s[0]=='mtllib': libs.extend(s[1:])
            elif s[0]=='usemtl': used.add(' '.join(s[1:]))
            elif s[0]=='f':
                if len(s)!=4: raise ValueError('Only triangulated faces supported')
                f=tuple(int(x.split('/')[0]) for x in s[1:]);
                if min(f)<1 or max(f)>len(vertices): raise ValueError('Invalid or unsupported vertex index')
                triangles.append(f); groups[group]+=1
                a,b,c=(vertices[i-1] for i in f); area=cross(sub(b,a),sub(c,a))
                if len(set(f))<3 or dot(area,area)<1e-20: errors.append(f'Line {n}: degenerate triangle')
                for u,v in zip(f,(f[1],f[2],f[0])): edges[tuple(sorted((u,v)))]+=1; directions[(u,v)]+=1
        except (ValueError,IndexError) as exc: errors.append(f'Line {n}: {exc}')
    if not vertices or not triangles: errors.append('No usable mesh')
    for lib in libs:
        if Path(lib).name!=lib: warnings.append('External material path not inspected'); continue
        file=path.parent/lib
        if not file.is_file(): errors.append(f'Missing material library: {lib}'); continue
        for line in file.read_text().splitlines():
            if line.startswith('newmtl '): mat_names.add(line[7:].strip())
    for m in sorted(used-mat_names): errors.append(f'Undefined material: {m}')
    boundary=sum(v==1 for v in edges.values()); nonmanifold=sum(v>2 for v in edges.values()); inconsistent=sum(count==2 and directions[e]!=1 for e,count in edges.items())
    if boundary: warnings.append(f'{boundary} boundary edges: confirm intentional openings')
    if nonmanifold: errors.append(f'{nonmanifold} edges shared by more than two faces')
    if inconsistent: errors.append(f'{inconsistent} inconsistently oriented paired edges')
    bounds=[round(max(v[i] for v in vertices)-min(v[i] for v in vertices),6) for i in range(3)] if vertices else None
    return {'vertices':len(vertices),'triangles':len(triangles),'bounds_xyz':bounds,'groups':dict(groups),'materials_used':sorted(used),'boundary_edges':boundary,'nonmanifold_edges':nonmanifold,'inconsistent_edges':inconsistent,'errors':errors,'warnings':warnings,'not_checked':['self-intersections','duplicate coincident shells','UVs','rigging','attachment fit','visual quality','engine import','render performance']}
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('obj',type=Path); p.add_argument('--budget',type=int,default=None); p.add_argument('--closed',action='store_true'); a=p.parse_args(); r=audit(a.obj)
    if a.budget is not None and r['triangles']>a.budget: r['errors'].append('Triangle budget exceeded')
    if a.closed and r['boundary_edges']: r['errors'].append('Closed-shell requirement failed')
    print(json.dumps(r,indent=2)); sys.exit(bool(r['errors']))
if __name__=='__main__': main()
