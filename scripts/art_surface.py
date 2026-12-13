"""Surface-following closed armor sheets and controlled mesh-region editing.
Explicit artist-authored paths; no collision or biological simulation.
"""
import numpy as np
from fnmatch import fnmatchcase
from geometry import unit
from creative import copy_selected,append_transformed
from surface import Surface

def wrap_shell(mesh,source,name,centers,directions,material,edge,relief=.07,embed=.035):
    """Project a 2D lattice around a body, creating one closed contoured sheet.
    centers[i,j] is an interior target, directions[i,j] points outward.
    All projection samples must succeed before any geometry is committed.
    """
    c=np.asarray(centers,float);d=np.asarray(directions,float)
    if c.ndim!=3 or c.shape!=d.shape or c.shape[2]!=3 or min(c.shape[:2])<3 or not np.isfinite(c).all() or not np.isfinite(d).all() or not 0<embed<relief or material not in mesh.materials or edge not in mesh.materials:raise ValueError('Invalid sheet')
    n,m=c.shape[:2];length=np.linalg.norm(d,axis=2)
    if (length<1e-8).any():raise ValueError('Zero projection direction')
    d=d/length[:,:,None];p=np.empty_like(c)
    for i in range(n):
        for j in range(m):
            v=d[i,j];h=source.ray(c[i,j]+v*3,-v,3.4)
            if h is None or h.normal@v<.18:raise ValueError(f'Missing or oblique surface {i},{j}')
            p[i,j]=h.point
    q=Surface();q.materials=mesh.materials.copy()
    top=np.zeros((n,m),int);bot=top.copy()
    for i in range(n):
        for j in range(m):
            u=i/(n-1);v=j/(m-1);height=relief*(.65+.35*np.sin(np.pi*u)*np.sin(np.pi*v))
            top[i,j]=q.vertex(p[i,j]+d[i,j]*height);bot[i,j]=q.vertex(p[i,j]-d[i,j]*embed)
    for i in range(n-1):
        for j in range(m-1):
            mat=edge if i in (0,n-2) or j in (0,m-2) else material
            a,b,e,f=top[i,j],top[i+1,j],top[i+1,j+1],top[i,j+1];q.tri(a,b,e,name,mat);q.tri(a,e,f,name,mat)
            a,b,e,f=bot[i,j],bot[i+1,j],bot[i+1,j+1],bot[i,j+1];q.tri(a,e,b,name,edge);q.tri(a,f,e,name,edge)
    ring=[(i,0) for i in range(n)]+[(n-1,j) for j in range(1,m)]+[(i,m-1) for i in range(n-2,-1,-1)]+[(0,j) for j in range(m-2,0,-1)]
    for (i,j),(k,l) in zip(ring,ring[1:]+ring[:1]):
        a,b=top[i,j],top[k,l];e,f=bot[k,l],bot[i,j];q.tri(a,e,b,name,edge);q.tri(a,f,e,name,edge)
    v=np.array(q.vertices);f=np.array([x[:3] for x in q.faces])-1
    if np.min(np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1))<1e-9:raise ValueError('Degenerate projection')
    if np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()<0:q.faces=[(a,c,b,g,mat) for a,b,c,g,mat in q.faces]
    append_transformed(mesh,q,lambda v:v)
    return len(q.faces)

def recolor(mesh,groups,mapping):
    if not set(mapping.values())<=set(mesh.materials):raise ValueError('Unknown replacement material')
    mesh.faces=[(a,b,c,g,mapping.get(mat,mat) if any(fnmatchcase(g,p) for p in groups) else mat) for a,b,c,g,mat in mesh.faces]

def transplant(mesh,source,patterns):
    """Exact replacement of group families from a preserved alternative."""
    match=lambda g:any(fnmatchcase(g,p) for p in patterns)
    replacement=copy_selected(source,match)
    if not replacement.faces:raise ValueError('Empty replacement')
    out=copy_selected(mesh,lambda g:not match(g));replacement.materials={k:v for k,v in replacement.materials.items() if any(f[4]==k for f in replacement.faces)}
    append_transformed(out,replacement,lambda v:v);return out
