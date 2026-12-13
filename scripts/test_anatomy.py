import unittest,tempfile
from pathlib import Path
import numpy as np
from anatomy import Anatomy,ellipsoid,segment,combine,extract
from component_audit import report

B=((-3,-3,-3),(3,3,3))
class AnatomyTests(unittest.TestCase):
    def mesh(self,f,budget=5000,expected=1):
        m=Anatomy();m.material('a',(1,1,1));m.material('b',(0,0,0));stats=m.skin('body',f,B,lambda p,n:'a' if n[2]>0 else 'b',budget,52)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'body.obj';m.write(p);r=report(p,expected)
        self.assertEqual(r['errors'],[]);self.assertEqual(r['boundary_edges'],0);self.assertLessEqual(r['triangles'],budget);self.assertEqual(r['triangles'],stats['triangles']);return r
    def test_connected_junction(self):
        a=ellipsoid((0,0,0),(1,1.2,.8));b=segment((.4,0,0),(1.6,0,-1),.5,.3);r=self.mesh(a.union(b,.35));self.assertGreater(r['components'][0]['signed_volume'],0)
    def test_disconnected_components(self): self.mesh(ellipsoid((-1.5,0,0),(.5,.5,.5)).union(ellipsoid((1.5,0,0),(.5,.5,.5))),expected=2)
    def test_cut(self):
        f=ellipsoid((0,0,0),(1,1,1)).cut(ellipsoid((0,0,1),(.5,.5,.7)),.1);self.assertGreater(f((0,0,.8)),0);self.assertLess(f((0,0,0)),0);self.mesh(f)
    def test_anchor(self):
        f=ellipsoid((0,0,0),(1,2,1));p,n=f.anchor((0,0,3),(0,0,-1),4);np.testing.assert_allclose(p,(0,0,1),atol=1e-7);np.testing.assert_allclose(n,(0,0,1),atol=1e-7)
    def test_mirror(self):
        f=segment((1,0,0),(2,0,0),.5,.3);self.assertAlmostEqual(f((1,0,0)),f.mirrored()((-1,0,0)))
    def test_budget(self): self.mesh(ellipsoid((0,0,0),(1.2,1.2,1.2)),budget=1500)
    def test_bounds_guard(self):
        with self.assertRaises(ValueError):extract(ellipsoid((0,0,0),(1,1,1)),((-.5,-2,-2),(2,2,2)),32)
    def test_budget_guard(self):
        m=Anatomy();m.material('a',(1,1,1))
        with self.assertRaises(ValueError):m.skin('body',ellipsoid((0,0,0),(1,1,1)),B,'a',8,24,18)
        self.assertEqual(m.vertices,[])
    def test_ray_miss(self):
        with self.assertRaises(ValueError):ellipsoid((0,0,0),(1,1,1)).anchor((3,0,0),(1,0,0),2)
    def test_smooth_union(self):
        a=ellipsoid((-.8,0,0),(1,1,1));b=a.mirrored();self.assertLess(a.union(b,.5)((0,0,0)),a.union(b)((0,0,0)))
if __name__=='__main__':unittest.main()
