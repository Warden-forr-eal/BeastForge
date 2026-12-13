import unittest,tempfile,math
from pathlib import Path
from surface import Surface
from tideveil_v04 import build
from audit_obj import audit
from geometry import dot,cross

class SurfaceTests(unittest.TestCase):
    def check(self,m):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'mesh.obj';m.write(p);a=audit(p)
            self.assertEqual(a['errors'],[]);self.assertEqual(a['boundary_edges'],0);self.assertEqual(a['nonmanifold_edges'],0);self.assertEqual(a['inconsistent_edges'],0);return a
    def simple(self,sign):
        m=Surface();m.material('a',(1,1,1));m.foil('fin',[(0,0,0,2,.4,.1,0),(sign,0,.2,1.5,.2,.1,.3),(sign*2,-.5,.4,0,0,0,0)],'a');return m
    def test_right(self): self.check(self.simple(1))
    def test_left(self): self.check(self.simple(-1))
    def test_outward_winding(self):
        for sign in (-1,1):
            m=self.simple(sign);volume=sum(dot(m.vertices[a-1],cross(m.vertices[b-1],m.vertices[c-1]))/6 for a,b,c,*_ in m.faces);self.assertGreater(volume,0)
    def test_reject_nonmonotonic(self):
        m=Surface();self.assertRaises(ValueError,m.foil,'fin',[(0,0,0,2,.4,0,0),(1,0,0,1,.2,0,0),(.5,0,0,0,0,0,0)],'a')
    def test_point_matches_surface(self):
        m=self.simple(1);row=(0,0,0,2,.4,.1,0);self.assertEqual(m.vertices[0],m.foil_point(row,0));self.assertAlmostEqual(m.foil_point(row,math.pi/2)[2],.3)
    def test_tideveil(self):
        a=self.check(build());self.assertLessEqual(a['triangles'],10000);self.assertIn('wing_L',a['groups']);self.assertIn('wing_R',a['groups']);self.assertGreaterEqual(len(a['materials_used']),10)
if __name__=='__main__':unittest.main()
