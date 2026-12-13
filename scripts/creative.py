"""Non-destructive art-direction tools for authored creature assets (Z up).
Closed ornamental shells are intentional; collision/rig/engine checks are separate.
"""
from dataclasses import dataclass
import numpy as np
from surface import Surface
from geometry import unit
from detail import MeshSurface
from skin_fusion import load_mesh


def copy_selected(mesh, keep=lambda g:True):
    """Copy selected groups exactly, compacting indices without altering their geometry."""
    out=Surface();out.materials=mesh.materials.copy()
    selected=[f for f in mesh.faces if keep(f[3])]
    used=sorted({i for f in selected for i in f[:3]}); remap={i:j+1 for j,i in enumerate(used)}
    out.vertices=[mesh.vertices[i-1] for i in used]
    out.faces=[(*[remap[i] for i in f[:3]],*f[3:]) for f in selected]
    return out


def lock(mesh,name,points,widths,depths,material,normal=(1,0,0),sides=12,steps=2):
    """Tapered sculpted lock with varying section and raised longitudinal ridge.
    Points define a gesture curve, not a straight surface normal extrusion.
    """
    p=np.array(points,float);w=np.asarray(widths,float);d=np.asarray(depths,float)
    if len(p)<3 or len(p)!=len(w) or len(p)!=len(d) or p.shape[1:]!=(3,) or not np.isfinite(p).all() or not np.isfinite(w).all() or not np.isfinite(d).all() or min(w[:-1])<=0 or min(d[:-1])<=0 or w[-1]!=0 or d[-1]!=0:raise ValueError('Invalid lock')
    # Loft uses first cross axis for depth, perpendicular for width.
    mesh.curve_loft(name,[(tuple(a),float(b),float(c)) for a,b,c in zip(p,d,w)],material,sides,steps,reference=normal,profile=lambda i,t: .90+.10*abs(np.cos(2*t)))


def anchored_lock(mesh,source,name,origin,ray,offsets,widths,depths,material,steps=2,sides=12):
    """Anchor a free-form sculpted curve in a surface. Offsets in XYZ, first root embedded."""
    h=source.ray(origin,ray,8)
    if h is None or np.dot(h.normal,-np.array(unit(ray)))<.15:return False
    p=h.point-h.normal*depths[0]*.65
    lock(mesh,name,p+np.array(offsets),widths,depths,material,normal=tuple(h.normal),steps=steps,sides=sides)
    return True


def rim_panel(mesh,name,source,origin,ray,across,length_axis,outline,material,edge,relief=.10,embed=.035):
    """Project a convex authored outline onto a curved source; beveled perimeter + crown.
    Returns False without modifying mesh if any ray misses or hits a back-facing surface.
    """
    o=np.array(origin,float);d=np.array(unit(ray));u=np.array(unit(across));v=np.array(unit(length_axis));a=np.asarray(outline,float)
    if len(a)<4 or a.shape[1:]!=(2,) or not np.isfinite(a).all() or abs(d@u)>.01 or abs(d@v)>.01 or abs(u@v)>.01 or min(relief,embed)<=0:raise ValueError('Invalid projected panel')
    # Enforce positive winding relative to outward normal.
    if np.cross(u,v)@(-d)<0:a=a[::-1]
    # Caller outlines use ordered convex points around zero. Validate local turns.
    edges=np.roll(a,-1,axis=0)-a;turn=edges[:,0]*np.roll(edges,-1,axis=0)[:,1]-edges[:,1]*np.roll(edges,-1,axis=0)[:,0]
    if not (np.all(turn>1e-8) or np.all(turn<-1e-8)):raise ValueError('Outline must be strictly convex')
    if (min(np.linalg.norm(a,axis=1))<1e-6):raise ValueError('Invalid outline')
    def project(q):return source.ray(o+q[0]*u+q[1]*v,d,8)
    hs=[project(q) for q in a];ins=[project(q*.78) for q in a];c=project((0,0))
    if any(h is None or h.normal@(-d)<.18 for h in hs+ins+[c]):return False
    bottom=[mesh.vertex(h.point+d*embed) for h in hs];outer=[mesh.vertex(h.point-d*.015) for h in hs];inner=[mesh.vertex(h.point-d*relief*.68) for h in ins]
    top=mesh.vertex(c.point-d*relief);base=mesh.vertex(c.point+d*embed)
    for i in range(len(a)):
        j=(i+1)%len(a)
        for tri,mat in [((bottom[i],bottom[j],outer[j]),edge),((bottom[i],outer[j],outer[i]),edge),((outer[i],outer[j],inner[j]),edge),((outer[i],inner[j],inner[i]),edge),((inner[i],inner[j],top),material),((base,bottom[j],bottom[i]),edge)]:mesh.tri(*tri,name,mat)
    return True


def compact_materials(mesh):
    names={f[4] for f in mesh.faces};mesh.materials={k:v for k,v in mesh.materials.items() if k in names}


def append_transformed(mesh,other,transform):
    """Append a temporary authored region after applying the same transform to every vertex."""
    v=np.asarray(transform(np.asarray(other.vertices,float)),float)
    if v.shape!=(len(other.vertices),3) or not np.isfinite(v).all():raise ValueError('Invalid transform')
    for k,c in other.materials.items():
        if k in mesh.materials and mesh.materials[k]!=c:raise ValueError('Material conflict')
    mesh.materials.update(other.materials);offset=len(mesh.vertices);mesh.vertices.extend(map(tuple,v))
    mesh.faces.extend((a+offset,b+offset,c+offset,g,m) for a,b,c,g,m in other.faces)


def tapered_fan(mesh,name,roots,paths,widths,depths,materials,normal=(0,0,1)):
    """Authored coherent swept fan; each lock has an explicit start and curve."""
    if not len(roots)==len(paths)==len(widths)==len(depths)==len(materials) or not roots:raise ValueError('Mismatched fan arrays')
    for i,(root,path,w,d,mat) in enumerate(zip(roots,paths,widths,depths,materials)):
        lock(mesh,f'{name}_{i:02d}',np.asarray(root)+np.asarray(path),w,d,mat,normal=normal,sides=14,steps=3)
