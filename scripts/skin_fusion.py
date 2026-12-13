"""Selective closed-shell fusion for static creature sculpts (not retopology).
Voxelize each selected shell independently, blend the union's signed distance,
and preserve every unselected face and vertex. Requires trimesh, scipy, skimage.
"""
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt, gaussian_filter
from skimage.measure import marching_cubes
from geometry import Mesh
from pathlib import Path

def load_mesh(path):
    m=Mesh();g='default';mat=None
    for l in Path(path).read_text().splitlines():
        s=l.split()
        if not s:continue
        if s[0]=='mtllib':
            for line in (Path(path).parent/Path(s[1]).name).read_text().splitlines():
                t=line.split()
                if t and t[0]=='newmtl':name=t[1]
                elif t and t[0]=='Kd':m.material(name,tuple(map(float,t[1:4])))
        elif s[0]=='v':m.vertex(tuple(map(float,s[1:4])))
        elif s[0]=='g':g=s[1]
        elif s[0]=='usemtl':mat=s[1]
        elif s[0]=='f':m.tri(*map(int,s[1:4]),g,mat)
    return m

def fuse(mesh, groups, pitch=.065, smoothing=.095, material='base', name='unified_skin', junctions=()):
    if not groups or not .015<=pitch<=.2 or not 0<=smoothing<=.3:raise ValueError('Invalid fusion settings')
    v=np.asarray(mesh.vertices);selected=[f for f in mesh.faces if f[3] in groups]
    if set(f[3] for f in selected)!=set(groups):raise ValueError('Missing group')
    ids=np.array([f[:3] for f in selected])-1; used=np.unique(ids)
    lo=np.floor(v[used].min(0)/pitch).astype(int)-8;hi=np.ceil(v[used].max(0)/pitch).astype(int)+8
    shape=hi-lo+1
    if np.prod(shape)>8_000_000:raise ValueError('Voxel grid too large')
    mask=np.zeros(shape,bool)
    for group in groups:
        a=np.array([f[:3] for f in selected if f[3]==group])-1
        u, inv=np.unique(a,return_inverse=True)
        tm=trimesh.Trimesh(vertices=v[u],faces=inv.reshape(-1,3),process=False)
        if not tm.is_watertight:raise ValueError('Source shell not closed: '+group)
        vox=tm.voxelized(pitch).fill(); indices=np.rint(vox.points/pitch).astype(int)-lo
        mask[tuple(indices.T)]=True
    field=(distance_transform_edt(~mask)-distance_transform_edt(mask))*pitch
    # Half-cell offset compensates for conservative triangle rasterization.
    field=gaussian_filter(field,smoothing/pitch)+pitch*.38
    if junctions:
        # Use exact grid sizes rather than floating arange endpoints.
        xyz=np.ix_(*[(lo[i]+np.arange(shape[i]))*pitch for i in range(3)])
        influence=np.zeros(shape)
        for center,radius in junctions:
            d2=sum((xyz[i]-center[i])**2 for i in range(3)); influence=np.maximum(influence,np.clip(1-d2/radius**2,0,1)**2)
        smooth=gaussian_filter(field,.19/pitch);field=field+(smooth-field)*influence
    if min(field[0].min(),field[-1].min(),field[:,0].min(),field[:,-1].min(),field[:,:,0].min(),field[:,:,-1].min())<=0:raise ValueError('Clipped field')
    verts,faces,_,_=marching_cubes(field.astype('float32'),pitch*.0237,spacing=(pitch,)*3,allow_degenerate=False,gradient_direction='ascent');verts+=lo*pitch
    tm=trimesh.Trimesh(vertices=verts,faces=faces,process=False)
    if tm.volume<0:faces=faces[:,::-1]
    out=Mesh();out.materials=mesh.materials.copy();rem=[f for f in mesh.faces if f[3] not in groups];keep=sorted({i for f in rem for i in f[:3]}); mapping={i:out.vertex(mesh.vertices[i-1]) for i in keep}
    for a,b,c,g,m in rem:out.tri(mapping[a],mapping[b],mapping[c],g,m)
    offset=len(out.vertices)+1
    for p in verts:out.vertex(p)
    for face in faces:
        p=verts[face].mean(0);mat=material(p) if callable(material) else material
        out.tri(*(face+offset),name,mat)
    return out,{'source_triangles':len(selected),'fused_triangles':len(faces),'preserved_triangles':len(rem),'pitch':pitch,'smoothing':smoothing,'source_groups':list(groups)}
