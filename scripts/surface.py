"""Cambered foil sections: continuous tapered wings, fins and flattened appendages."""
from math import sin,cos,pi,isfinite
from organic import Organic
from geometry import add,mul,sub,cross,dot

class Surface(Organic):
    @staticmethod
    def foil_point(row,theta):
        x,y,z,chord,thick,camber,twist=row
        q=cos(theta); dy=chord*q/2; dz=thick*sin(theta)*(1+.18*q)/2+camber*(1-q*q)
        return (x,y+dy*cos(twist)-dz*sin(twist),z+dy*sin(twist)+dz*cos(twist))
    def foil(self,name,rows,material,sides=24):
        """Rows (x,y,z,chord,thickness,camber,twist radians), monotonic span X.
        Last section may be a pole. Continuous closed shell; twist and camber independent.
        Materials take (band, theta). X increasing or decreasing controls winding.
        """
        if len(rows)<2 or not 8<=sides<=96:raise ValueError('Invalid foil resolution')
        for i,r in enumerate(rows):
            if len(r)!=7 or not all(isfinite(v) for v in r) or min(r[3:5])<0 or (r[3]==0)!=(r[4]==0) or (r[3]==0 and i not in (0,len(rows)-1)):raise ValueError('Invalid foil row')
        direction=1 if rows[-1][0]>rows[0][0] else -1
        if any(direction*(b[0]-a[0])<=0 for a,b in zip(rows,rows[1:])):raise ValueError('Span must be strictly monotonic')
        rings=[[self.vertex(self.foil_point(r,2*pi*j/sides)) for j in range(sides)] if r[3] else [self.vertex(r[:3])] for r in rows]
        def tri(a,b,c,i,j):
            mat=material(i,2*pi*(j+.5)/sides) if callable(material) else material
            self.tri(a,b,c,name,mat) if direction>0 else self.tri(a,c,b,name,mat)
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            if len(a)==len(b)==1:raise ValueError('Adjacent poles')
            for j in range(sides):
                k=(j+1)%sides
                if len(a)==1:tri(a[0],b[k],b[j],i,j)
                elif len(b)==1:tri(a[j],a[k],b[0],i,j)
                else:tri(a[j],a[k],b[k],i,j);tri(a[j],b[k],b[j],i,j)
        for ring,idx,rev in ((rings[0],0,True),(rings[-1],len(rows)-1,False)):
            if len(ring)==1:continue
            c=self.vertex(rows[idx][:3]);i=min(idx,len(rows)-2)
            for j in range(sides):
                k=(j+1)%sides;tri(c,ring[k] if rev else ring[j],ring[j] if rev else ring[k],i,j)
