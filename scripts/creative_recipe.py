"""Versioned, declarative, non-destructive creature finishing operations.
Explicit authored recipe: no autonomous animal anatomy or guaranteed art quality.
Source meshes are positive-index, local OBJ/MTL only; static output.
"""
from pathlib import Path
import json,sys
from fnmatch import fnmatchcase
from creative import copy_selected,compact_materials,anchored_lock,rim_panel,tapered_fan
from detail import MeshSurface
from optimize import read_mesh
from component_audit import report


def compile_recipe(source,recipe):
    if recipe.get('schema')!=1:raise ValueError('Unsupported creative recipe schema')
    if type(recipe.get('budget')) is not int or recipe['budget']<=0:raise ValueError('Positive triangle budget required')
    src=read_mesh(source);groups={f[3] for f in src.faces};remove=recipe.get('replace',[])
    if any(not any(fnmatchcase(g,p) for g in groups) for p in remove):raise ValueError('Replacement pattern not found')
    m=copy_selected(src,lambda g:not any(fnmatchcase(g,p) for p in remove))
    for k,v in recipe.get('materials',{}).items():
        if k in m.materials and m.materials[k]!=tuple(v):raise ValueError('Cannot silently change existing material: '+k)
        m.material(k,v)
    surf=MeshSurface(m,recipe['source_groups']);existing={f[3] for f in m.faces};stats=[]
    for op in recipe.get('operations',[]):
        p=dict(op);kind=p.pop('kind');name=p['name']
        if name in existing or any(g.startswith(name+'_') for g in existing):raise ValueError('Output group already exists: '+name)
        before=len(m.faces)
        if kind=='lock':ok=anchored_lock(m,surf,**p)
        elif kind=='panel':ok=rim_panel(m,source=surf,**p)
        elif kind=='fan':tapered_fan(m,**p);ok=True
        else:raise ValueError('Unknown creative operation: '+kind)
        if not ok:raise ValueError('Required surface attachment failed: '+name)
        if len(m.faces)>recipe['budget']:raise ValueError('Recipe exceeds triangle budget')
        existing.update(f[3] for f in m.faces[before:]);stats.append({'name':name,'kind':kind,'triangles_added':len(m.faces)-before})
    if len(m.faces)>recipe['budget']:raise ValueError('Base exceeds budget')
    compact_materials(m);return m,stats


def run(source,recipe,output):
    source=Path(source);output=Path(output)
    if source.resolve()==output.resolve() or output.exists() or output.with_suffix('.mtl').exists() or output.with_suffix('.json').exists():raise FileExistsError('Use an unused destination; preserve source')
    m,stats=compile_recipe(source,recipe)
    # Audit in a private temporary directory before committing.
    import tempfile,shutil
    with tempfile.TemporaryDirectory(dir=output.parent if output.parent.exists() else None) as t:
        tmp=Path(t)/output.name;m.write(tmp);r=report(tmp)
        if r['errors'] or r['boundary_edges'] or r['orientation_review']:raise ValueError('Creative output failed closed-shell audit')
        r['operations']=stats;r['budget']=recipe['budget'];output.parent.mkdir(parents=True,exist_ok=True)
        for file in (tmp,tmp.with_suffix('.mtl')):
            target=output.parent/file.name
            with target.open('xb') as fd:fd.write(file.read_bytes())
        with output.with_suffix('.json').open('x') as fd:json.dump(r,fd,indent=2)
    return r

if __name__=='__main__':
    s,r,o=sys.argv[1:4];print(run(s,json.loads(Path(r).read_text()),o)['triangles'])
