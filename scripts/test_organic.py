import unittest,tempfile,math
from pathlib import Path
from organic import Organic
from moonmantle_v03 import build
from audit_obj import audit
class OrganicTests(unittest.TestCase):
    def check(self,m):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'model.obj';m.write(p);a=audit(p)
            self.assertEqual(a['errors'],[]);self.assertEqual(a['boundary_edges'],0);self.assertEqual(a['nonmanifold_edges'],0);self.assertEqual(a['inconsistent_edges'],0);return a
    def test_panel(self):
        m=Organic();m.material('a',(1,1,1));m.panel('shell',lambda u,v:(u,v,.2*math.sin(u*math.pi)*math.sin(v*math.pi)),'a');self.check(m)
    def test_mirror_panel(self):
        m=Organic();m.material('a',(1,1,1));m.panel('shell',lambda u,v:(-u,v,.2*math.sin(u*math.pi)*math.sin(v*math.pi)),'a',reverse=True);self.check(m)
    def test_curve_loft(self):
        m=Organic();m.material('a',(1,1,1));m.curve_loft('form',[((0,0,0),0,0),((0,1,.5),.4,.3),((.4,2,1),.2,.1),((.8,3,1),0,0)],'a');self.check(m)
    def test_invalid(self):
        m=Organic();self.assertRaises(ValueError,m.panel,'a',lambda u,v:(u,v,0),'a',thickness=0)
    def test_moonmantle(self):
        a=self.check(build());self.assertLessEqual(a['triangles'],12000);self.assertGreaterEqual(len(a['materials_used']),10)
if __name__=='__main__':unittest.main()
