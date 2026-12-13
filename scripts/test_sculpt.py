import unittest,tempfile,math
from pathlib import Path
from sculpt import Sculpt
from audit_obj import audit
from demo_v02 import build
class SculptTests(unittest.TestCase):
    def check(self,m):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'model.obj';m.write(p);r=audit(p);self.assertEqual(r['errors'],[]);self.assertEqual(r['boundary_edges'],0);self.assertEqual(r['inconsistent_edges'],0);return r
    def test_demo(self):
        r=self.check(build());self.assertTrue(6000<=r['triangles']<=12000);self.assertGreaterEqual(len(r['materials_used']),12)
    def test_poles(self):
        m=Sculpt();m.material('a',(1,1,1));m.lens('eye',(0,0,0),((1,0,0),(0,1,0)),(1,.3,.15),'a',12,6);self.check(m)
    def test_sector(self):
        m=Sculpt();m.material('a',(1,1,1));m.material('b',(0,0,0));m.loft('body',[((0,0,0),1,1),((0,1,0),.5,.7)],lambda i,t:'a' if math.cos(t)>0 else 'b',12);self.assertEqual(self.check(m)['materials_used'],['a','b'])
    def test_invalid_pole(self):
        m=Sculpt();self.assertRaises(ValueError,m.loft,'bad',[((0,0,0),1,1),((0,1,0),0,0),((0,2,0),1,1)],'a')
    def test_profile(self):
        m=Sculpt();m.material('a',(1,1,1));m.loft('body',[((0,0,0),1,1),((0,1,0),.5,.7)],'a',16,profile=lambda i,t:1+.1*math.cos(4*t));self.check(m)
if __name__=='__main__':unittest.main(verbosity=2)
