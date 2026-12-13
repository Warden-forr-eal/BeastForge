"""Original organic shape helpers. Closed surface panels and interpolated lofts."""
from math import sin,cos,pi,isfinite
from geometry import add,sub,mul,dot,cross,unit
from sculpt import Sculpt

class Organic(Sculpt):
    def panel(self,name,surface,material,nu=12,nv=8,thickness=.04,inward=(0,0,-1),reverse=False):
        """Solid parametric panel. surface(u,v) -> xyz, both parameters in [0,1].
        The underside is offset in a fixed inward direction; choose one not tangent
        to the surface. reverse toggles winding for mirrored surfaces. Check overlap
        and self-intersections visually; the audit does not detect those.
        """
        if not (2<=nu<=96 and 2<=nv<=96 and isfinite(thickness) and thickness>0):raise ValueError('Invalid panel dimensions')
        shift=mul(unit(inward),thickness)
        top=[];bottom=[]
        for i in range(nu+1):
            a=[];b=[]
            for j in range(nv+1):
                p=surface(i/nu,j/nv);a.append(self.vertex(p));b.append(self.vertex(add(p,shift)))
            top.append(a);bottom.append(b)
        def tri(a,b,c,m):self.tri(a,c,b,name,m) if reverse else self.tri(a,b,c,name,m)
        def quad(a,b,c,d,m):tri(a,b,c,m);tri(a,c,d,m)
        def mat(u,v,side):return material(u,v,side) if callable(material) else material
        for i in range(nu):
            for j in range(nv):
                u=(i+.5)/nu;v=(j+.5)/nv
                quad(top[i][j],top[i+1][j],top[i+1][j+1],top[i][j+1],mat(u,v,'top'))
                quad(bottom[i][j],bottom[i][j+1],bottom[i+1][j+1],bottom[i+1][j],mat(u,v,'bottom'))
        # Boundary sequence matches outward top orientation. Reverse on walls.
        border=[(i,0) for i in range(nu+1)]+[(nu,j) for j in range(1,nv+1)]+[(i,nv) for i in range(nu-1,-1,-1)]+[(0,j) for j in range(nv-1,0,-1)]
        for (i,j),(k,l) in zip(border,border[1:]+border[:1]):
            quad(top[k][l],top[i][j],bottom[i][j],bottom[k][l],mat((i+k)/2/nu,(j+l)/2/nv,'edge'))
    def curve_loft(self,name,rows,material,sides=16,steps=3,**kwargs):
        """Interpolate authored sections with bounded cubic Hermite segments.
        Materials receive original section indices, so densifying does not change bands.
        """
        if len(rows)<2 or not 1<=steps<=12:raise ValueError('Invalid curve loft')
        flat=[(*p,a,b) for p,a,b in rows];dense=[]
        for i in range(len(flat)-1):
            p0,p1,p2,p3=[flat[k] for k in (max(0,i-1),i,i+1,min(len(flat)-1,i+2))]
            for j in range(steps):
                t=j/steps;v=[]
                for a,b,c,d in zip(p0,p1,p2,p3):
                    z=.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
                    v.append(max(min(b,c),min(max(b,c),z)))
                dense.append((tuple(v[:3]),v[3],v[4]))
        dense.append(rows[-1]);fn=(lambda i,t:material(i//steps,t)) if callable(material) else material
        self.loft(name,dense,fn,sides,**kwargs)
