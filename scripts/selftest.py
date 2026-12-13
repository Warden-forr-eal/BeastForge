"""Exercise the toolkit on fresh geometry and deliberate failures; no external dependencies."""
import argparse, tempfile, unittest
from pathlib import Path
from geometry import Mesh
from audit_obj import audit
from demo_creature import build

class ToolkitTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def test_full_demo(self):
        m=build(); p=self.root/'demo.obj'; m.write(p); r=audit(p)
        self.assertFalse(r['errors']); self.assertEqual(r['boundary_edges'],0)
        self.assertEqual(r['triangles'],len(m.faces)); self.assertGreater(len(r['groups']),12)
        with self.assertRaises(FileExistsError): m.write(p)
    def test_curved_horn(self):
        m=Mesh(); m.material('ivory',(.9,.8,.6)); m.material('tip',(.4,.6,.8))
        m.sweep('horn',[((0,0,0),.4,.3),((0,0,.8),.32,.25),((0,.4,1.5),.15,.12),((.1,.8,1.7),.025,.03)],['ivory','ivory','tip'],16)
        p=self.root/'horn.obj'; m.write(p); r=audit(p)
        self.assertEqual(r['triangles'],128); self.assertFalse(r['errors']); self.assertEqual(r['boundary_edges'],0)
        self.assertEqual(r['materials_used'],['ivory','tip'])
    def test_reject_bad_mesh(self):
        p=self.root/'bad.obj'; p.write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 1 2\nf 1 2 8\n')
        r=audit(p); self.assertTrue(any('degenerate' in x for x in r['errors'])); self.assertTrue(any('index' in x for x in r['errors']))
    def test_open_surface(self):
        p=self.root/'open.obj'; p.write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n')
        r=audit(p); self.assertEqual(r['boundary_edges'],3); self.assertTrue(r['warnings'])
    def test_undefined_material(self):
        p=self.root/'missing.obj'; p.write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\nusemtl unknown\nf 1 2 3\n')
        self.assertTrue(any('Undefined material' in x for x in audit(p)['errors']))
    def test_bad_radius(self):
        m=Mesh(); self.assertRaises(ValueError,m.sweep,'bad',[((0,0,0),0,1),((0,0,1),1,1)],'test')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.parse_args(); unittest.main(argv=['selftest'],verbosity=2)
