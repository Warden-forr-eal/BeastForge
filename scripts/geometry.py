"""Small original mesh construction library; Python 3.10+, standard library only."""
from math import cos, sin, pi, sqrt, isfinite
from pathlib import Path
import re

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,s): return tuple(x*s for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
    n=sqrt(dot(a,a))
    if n<1e-10: raise ValueError('Zero-length direction')
    return mul(a,1/n)
def token(s):
    if not re.fullmatch(r'[A-Za-z0-9_-]+',s): raise ValueError('Unsafe group/material name')
    return s
class Mesh:
    def __init__(self): self.vertices=[]; self.faces=[]; self.materials={}
    def material(self,name,rgb):
        token(name)
        if len(rgb)!=3 or any(not isfinite(v) or not 0<=v<=1 for v in rgb): raise ValueError('Invalid RGB')
        self.materials[name]=tuple(rgb)
    def vertex(self,p):
        if len(p)!=3 or not all(isfinite(v) for v in p): raise ValueError('Invalid position')
        self.vertices.append(tuple(p)); return len(self.vertices)
    def tri(self,a,b,c,group,mat): self.faces.append((a,b,c,token(group),token(mat)))
    def sweep(self,group,rows,mat,sides=12,reference=(0,0,1)):
        """Rows are (center_xyz, radius_u, radius_v); both radii positive. Closed shell.
        Frame is parallel transported along centerline. Material can be a name or one name per band.
        """
        if len(rows)<2 or not 3<=sides<=128: raise ValueError('Need >=2 rings, 3–128 sides')
        if any(len(p)!=3 or not all(isfinite(v) for v in (*p,ru,rv)) or min(ru,rv)<=0 for p,ru,rv in rows): raise ValueError('Invalid sweep row')
        if not isinstance(mat,str) and len(mat)!=len(rows)-1: raise ValueError('One material per band required')
        def band(i): return mat if isinstance(mat,str) else mat[i]
        rings=[]; u=None
        for i,(p,ru,rv) in enumerate(rows):
            t=unit(sub(rows[min(i+1,len(rows)-1)][0],rows[max(0,i-1)][0]))
            seed=reference if u is None else u
            proj=sub(seed,mul(t,dot(seed,t)))
            if dot(proj,proj)<1e-8:
                seed=min([(1,0,0),(0,1,0),(0,0,1)],key=lambda x:abs(dot(x,t)))
                proj=sub(seed,mul(t,dot(seed,t)))
            u=unit(proj); v=cross(t,u)
            rings.append([self.vertex(add(p,add(mul(u,ru*cos(2*pi*j/sides)),mul(v,rv*sin(2*pi*j/sides))))) for j in range(sides)])
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            for j in range(sides):
                k=(j+1)%sides
                self.tri(a[j],a[k],b[k],group,band(i)); self.tri(a[j],b[k],b[j],group,band(i))
        first=self.vertex(rows[0][0]); last=self.vertex(rows[-1][0])
        for j in range(sides):
            k=(j+1)%sides
            self.tri(first,rings[0][k],rings[0][j],group,band(0))
            self.tri(last,rings[-1][j],rings[-1][k],group,band(len(rows)-2))
    def oval(self,group,center,radii,mat,sides=16,rings=8):
        if min(radii)<=0 or rings<3: raise ValueError('Invalid oval')
        x,y,z=center; rx,ry,rz=radii; rows=[]
        for i in range(1,rings):
            a=-pi/2+pi*i/rings
            rows.append(((x,y,z+rz*sin(a)),rx*cos(a),ry*cos(a)))
        self.sweep(group,rows,mat,sides,reference=(1,0,0))
    def write(self,path):
        path=Path(path)
        if path.suffix.lower()!='.obj': raise ValueError('Use an .obj output path')
        token(path.stem)
        if not self.faces or any(m not in self.materials for *_,m in self.faces): raise ValueError('Missing geometry/material')
        path.parent.mkdir(parents=True,exist_ok=True)
        mtl=path.with_suffix('.mtl')
        if path.exists() or mtl.exists(): raise FileExistsError('Choose a new output path')
        mtl.write_text(''.join(f'newmtl {n}\nKd {r:.5f} {g:.5f} {b:.5f}\nKa 0.1 0.1 0.1\nKs 0.15 0.15 0.15\nNs 24\n\n' for n,(r,g,b) in self.materials.items()))
        with path.open('x') as f:
            f.write(f'# BeastForge example; Z up, +Y forward\nmtllib {mtl.name}\n')
            for p in self.vertices: f.write('v '+' '.join(f'{v:.8f}' for v in p)+'\n')
            group=mat=None
            for a,b,c,g,m in self.faces:
                if g!=group: f.write(f'g {g}\n'); group=g
                if m!=mat: f.write(f'usemtl {m}\n'); mat=m
                f.write(f'f {a} {b} {c}\n')
