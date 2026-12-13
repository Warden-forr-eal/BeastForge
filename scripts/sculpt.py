"""Original shape tools: custom ring silhouettes, sector materials, tapered plates.
Uses geometry.Mesh; all shells closed, but overlapping shells are not boolean-unioned.
"""
from math import sin, cos, pi, isfinite
from geometry import add,sub,mul,dot,cross,unit,Mesh

class Sculpt(Mesh):
    def loft(self, name, rows, material, sides=16, reference=(0,0,1), profile=None, fixed_axis=None):
        """Rows: (center, radius_u, radius_v). Radius pairs of zero create end poles.
        profile(i, theta) -> radial multiplier; material(band,theta) -> name, or string.
        fixed_axis locks cross-section orientation rather than following bends.
        """
        if len(rows)<2 or not 3<=sides<=128: raise ValueError('Invalid ring count')
        for i,(p,a,b) in enumerate(rows):
            if len(p)!=3 or not all(isfinite(x) for x in (*p,a,b)) or min(a,b)<0 or (a==0)!=(b==0) or (a==0 and i not in (0,len(rows)-1)): raise ValueError('Invalid ring')
        rings=[]; u=None
        for i,(p,a,b) in enumerate(rows):
            if a==0: rings.append([self.vertex(p)]);continue
            t=unit(fixed_axis or sub(rows[min(i+1,len(rows)-1)][0],rows[max(i-1,0)][0]))
            seed=reference if u is None else u
            proj=sub(seed,mul(t,dot(seed,t)))
            if dot(proj,proj)<1e-8:
                seed=min(((1,0,0),(0,1,0),(0,0,1)),key=lambda x:abs(dot(t,x)));proj=sub(seed,mul(t,dot(t,seed)))
            u=unit(proj);v=cross(t,u);ring=[]
            for j in range(sides):
                theta=2*pi*j/sides;k=profile(i,theta) if profile else 1
                if not isfinite(k) or k<=0: raise ValueError('Invalid profile')
                ring.append(self.vertex(add(p,add(mul(u,a*k*cos(theta)),mul(v,b*k*sin(theta))))))
            rings.append(ring)
        def mat(i,j):return material(i,2*pi*(j+.5)/sides) if callable(material) else material
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            if len(a)==len(b)==1:raise ValueError('Adjacent poles')
            for j in range(sides):
                k=(j+1)%sides;m=mat(i,j)
                if len(a)==1:self.tri(a[0],b[k],b[j],name,m)
                elif len(b)==1:self.tri(a[j],a[k],b[0],name,m)
                else:self.tri(a[j],a[k],b[k],name,m);self.tri(a[j],b[k],b[j],name,m)
        for ring,i,reverse in ((rings[0],0,True),(rings[-1],len(rows)-2,False)):
            if len(ring)==1:continue
            center=self.vertex(rows[0 if reverse else -1][0])
            for j in range(sides):
                k=(j+1)%sides; self.tri(center,ring[k] if reverse else ring[j],ring[j] if reverse else ring[k],name,mat(i,j))
    def lens(self,name,center,axes,radii,material,sides=16,rings=8):
        """Oriented ellipsoid with genuine poles. axes = (long axis, first cross axis)."""
        t,u=map(unit,axes);length,a,b=radii
        if min(radii)<=0 or rings<3:raise ValueError('Invalid lens')
        rows=[]
        for i in range(rings+1):
            q=-pi/2+pi*i/rings; p=add(center,mul(t,length*sin(q)));r=0 if i in (0,rings) else cos(q);rows.append((p,a*r,b*r))
        self.loft(name,rows,material,sides,reference=u,fixed_axis=t)
    def blade(self,name,rows,material,sides=10,reference=(0,0,1)):
        """Tapered fin/plate; cross-section radii encode thickness and blade width."""
        self.loft(name,rows,material,sides,reference=reference,profile=lambda i,t: .8+.2*abs(cos(2*t)))
