import unittest,tempfile
from pathlib import Path
import numpy as np
from anatomy import ellipsoid,Anatomy
from face import Eye,eye_at,socket,ridge,groove,eye_mesh
from component_audit import report

class FaceTests(unittest.TestCase):
    def setUp(self):self.f=ellipsoid((0,0,0),(1,1,1));self.e=eye_at(self.f,(0,3,0),(0,-1,0),4,.3,.2,.25,.6)
    def test_anchor_recess(self):np.testing.assert_allclose(self.e.center,(0,.85,0),atol=1e-7)
    def test_frame(self):
        u,v,n=Eye((0,0,0),(.6,.8,.1),.3,.2,.25).frame();np.testing.assert_allclose(np.stack([u,v,n])@np.stack([u,v,n]).T,np.eye(3),atol=1e-8);self.assertGreater(np.dot(np.cross(u,v),n),.999)
    def test_socket(self):
        f=socket(self.f,self.e);self.assertLess(self.f(self.e.center),0);self.assertGreater(f(self.e.center),0);self.assertLess(f((0,0,0)),0)
    def test_ridge(self):
        f=ridge(self.f,[(-.4,.97,0),(.4,.97,0)],[.15,.15]);self.assertGreater(self.f((0,1.08,0)),0);self.assertLess(f((0,1.08,0)),0)
    def test_groove(self):
        f=groove(self.f,[(-.4,.9,0),(.4,.9,0)],[.13,.13]);self.assertLess(self.f((0,.94,0)),0);self.assertGreater(f((0,.94,0)),0)
    def test_eye_mesh(self):
        m=Anatomy();names=['white','rim','iris','pupil'];
        for n in names:m.material(n,(.5,.5,.5))
        eye_mesh(m,'eye',self.e,names)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'eye.obj';m.write(p);r=report(p,1)
        self.assertEqual(r['errors'],[]);self.assertEqual(r['boundary_edges'],0);self.assertEqual(r['orientation_review'],[]);self.assertEqual(set(r['materials_used']),set(names))
    def test_invalid_input(self):
        with self.assertRaises(ValueError):eye_at(self.f,(0,3,0),(0,-1,0),4,-.3,.2,.25)
        with self.assertRaises(ValueError):socket(self.f,self.e,.9)
        with self.assertRaises(ValueError):ridge(self.f,[(0,0,0)],[.1])
    def test_symmetric_anchors(self):
        a=eye_at(self.f,(2,2,.1),(-1,-1,0),4,.2,.2,.2);b=eye_at(self.f,(-2,2,.1),(1,-1,0),4,.2,.2,.2);np.testing.assert_allclose(a.center,np.asarray(b.center)*[-1,1,1],atol=1e-8)
if __name__=='__main__':unittest.main()
