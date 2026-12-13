"""Optional implicit anatomy backend. NumPy + scikit-image; negative inside.
Field values are distance approximations, not exact signed distances. Z up, +Y forward.
"""
from dataclasses import dataclass
import math
import numpy as np
from skimage.measure import marching_cubes
from surface import Surface

def vec(x):
    a=np.asarray(x,dtype=float)
    if a.shape!=(3,) or not np.isfinite(a).all(): raise ValueError('Expected finite XYZ')
    return a

def normalized(x):
    a=vec(x);n=np.linalg.norm(a)
    if n<1e-10: raise ValueError('Zero direction')
    return a/n

@dataclass(frozen=True)
class Field:
    fn: object
    def __call__(self,p): return self.fn(np.asarray(p,dtype=float))
    def union(self,other,blend=0):
        if not math.isfinite(blend) or blend<0: raise ValueError('Nonnegative blend required')
        def f(p):
            a,b=self(p),other(p)
            if blend==0:return np.minimum(a,b)
            h=np.maximum(blend-np.abs(a-b),0)/blend
            return np.minimum(a,b)-h*h*blend*.25
        return Field(f)
    def cut(self,other,blend=0):
        return Field(lambda p:-self.negated().union(other,blend)(p))
    def negated(self): return Field(lambda p:-self(p))
    def mirrored(self,axis=0):
        if axis not in (0,1,2):raise ValueError('Bad axis')
        s=np.ones(3);s[axis]=-1
        return Field(lambda p:self(p*s))
    def normal(self,p,eps=1e-4):
        p=vec(p)
        if not math.isfinite(eps) or eps<=0:raise ValueError('Positive epsilon required')
        e=np.eye(3)*eps
        return normalized(self(p+e)-self(p-e))
    def anchor(self,origin,direction,length,samples=128):
        """First surface hit along a bounded ray (either entry or exit); returns point, outward normal.
        Thin or tangent hits may be missed; verify on the exported mesh. No automatic placement claim.
        """
        o=vec(origin);d=normalized(direction)
        if not math.isfinite(length) or length<=0 or not 2<=samples<=4096:raise ValueError('Invalid ray')
        ts=np.linspace(0,length,samples+1);v=self(o+ts[:,None]*d)
        for i in range(samples):
            if v[i]==0: p=o+ts[i]*d;return p,self.normal(p)
            if v[i]*v[i+1]<=0:
                lo,hi=ts[i],ts[i+1];sign=v[i]<0
                for _ in range(35):
                    mid=(lo+hi)/2
                    if (self(o+mid*d)<0)==sign:lo=mid
                    else:hi=mid
                p=o+(lo+hi)/2*d;return p,self.normal(p)
        raise ValueError('Ray missed surface')

def ellipsoid(center,radii,axis=(0,0,1),reference=(1,0,0)):
    c=vec(center);r=vec(radii);z=normalized(axis)
    if np.min(r)<=0:raise ValueError('Positive radii required')
    x=vec(reference);x=x-z*np.dot(x,z)
    if np.linalg.norm(x)<1e-8:
        x=np.eye(3)[np.argmin(np.abs(z))];x=x-z*np.dot(x,z)
    x=normalized(x);y=np.cross(z,x);frame=np.stack([x,y,z],axis=1)
    return Field(lambda p:(np.linalg.norm(((p-c)@frame)/r,axis=-1)-1)*min(r))

def segment(a,b,ra,rb):
    """Rounded, variable-radius segment; useful for connected necks, tails and limbs."""
    a=vec(a);b=vec(b);d=b-a;den=np.dot(d,d)
    if den<1e-12 or not all(math.isfinite(x) and x>0 for x in (ra,rb)):raise ValueError('Invalid segment')
    def f(p):
        t=np.clip(((p-a)@d)/den,0,1);return np.linalg.norm(p-a-t[...,None]*d,axis=-1)-(ra+(rb-ra)*t)
    return Field(f)

def combine(fields,blend):
    it=iter(fields)
    try:out=next(it)
    except StopIteration:raise ValueError('Empty anatomy')
    for f in it:out=out.union(f,blend)
    return out

def extract(field,bounds,resolution):
    """Isotropic grid, resolution along longest axis; bounded memory and no clipped surface."""
    lo,hi=map(vec,bounds);span=hi-lo
    if np.min(span)<=0 or not 12<=resolution<=128:raise ValueError('Invalid bounds/resolution')
    step=max(span)/resolution;shape=np.ceil(span/step).astype(int)+1
    axes=[lo[i]+np.arange(shape[i])*step for i in range(3)]
    points=np.stack(np.meshgrid(*axes,indexing='ij'),axis=-1)
    v=field(points)
    if v.shape!=tuple(shape) or not np.isfinite(v).all():raise ValueError('Invalid field samples')
    if min(v[0].min(),v[-1].min(),v[:,0].min(),v[:,-1].min(),v[:,:,0].min(),v[:,:,-1].min())<=0:raise ValueError('Field touches bounds; enlarge domain')
    if v.min()>=0:raise ValueError('No surface detected at this resolution')
    verts,faces,_,_=marching_cubes(v.astype(np.float32),0,spacing=(step,)*3,allow_degenerate=False,gradient_direction='ascent')
    verts=verts+lo
    # Establish winding from field gradient, not library convention. Internal cavities preserved.
    t=verts[faces];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);cent=t.mean(axis=1);length=np.linalg.norm(n,axis=1);n=n/np.maximum(length[:,None],1e-15)
    vote=np.sum((field(cent+n*step*.1)-field(cent-n*step*.1))*length)
    if vote<0:faces=faces[:,::-1]
    return verts,faces

class Anatomy(Surface):
    def skin(self,name,field,bounds,material,budget=6000,resolution=64,min_resolution=18):
        """Extract continuous skin. Try decreasing grid densities; never exceed requested budget.
        Returns chosen density and count. Does not guarantee preservation of fine features.
        material(point, outward_normal) or constant material name.
        """
        if not 12<=min_resolution<=resolution<=128 or not isinstance(budget,int) or budget<8:raise ValueError('Invalid budget or resolution')
        r=resolution
        while True:
            v,f=extract(field,bounds,r)
            if len(f)<=budget:break
            if r==min_resolution:raise ValueError('Budget cannot be met at minimum resolution')
            r=max(min_resolution,min(r-1,int(r*math.sqrt(budget/len(f))*.96)))
        t=v[f];normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
        mats=[material(p,n) if callable(material) else material for p,n in zip(t.mean(axis=1),normals)]
        if any(mat not in self.materials for mat in mats):raise ValueError('Undefined skin material')
        ids=[self.vertex(p) for p in v]
        for (a,b,c),mat in zip(f,mats):self.tri(ids[a],ids[b],ids[c],name,mat)
        return {'resolution':r,'triangles':len(f),'requested_budget':budget,'vertices':len(v)}
