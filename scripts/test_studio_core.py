import unittest, tempfile, json
from pathlib import Path
from studio_core import Settings, PRESETS, build, validate_mesh, material_role
from audit_obj import audit

class StudioTests(unittest.TestCase):
    def test_all_presets(self):
        for name in PRESETS:
            with self.subTest(name=name):
                m=build(Settings(preset=name));r,g=validate_mesh(m)
                self.assertEqual(r['errors'],[]);self.assertGreater(r['triangles'],5000);self.assertGreater(len(g),20)
                self.assertAlmostEqual(min(z for x,y,z in m.vertices),0.)
    def test_changed_proportions(self):
        for name in PRESETS:
            with self.subTest(name=name):
                s=Settings(preset=name);a=build(s);b=build(Settings(preset=name,width=1.2,length=.85,height=1.15,head_width=.9,span=1.1))
                self.assertEqual(a.faces,b.faces);self.assertNotEqual(a.vertices,b.vertices);self.assertEqual(validate_mesh(b)[0]['errors'],[])
    def test_extreme_controls(self):
        for name in PRESETS:
            for x in (.75,1.25):
                with self.subTest(name=name,value=x):
                    self.assertEqual(validate_mesh(build(Settings(preset=name,width=x,length=x,height=x,head_width=x,span=x)))[0]['errors'],[])
    def test_palette_preserves_metals(self):
        for name in PRESETS:
            a=build(Settings(preset=name));b=build(Settings(preset=name,palette='ember'))
            self.assertEqual(a.vertices,b.vertices);self.assertNotEqual(a.materials,b.materials)
            for k,v in a.materials.items():
                if material_role(k,PRESETS[name][2]) in ('metal','horn','gloss'):self.assertEqual(v,b.materials[k])
    def test_repeatability(self):
        a=build(Settings(preset='vesperhart'));b=build(Settings(preset='vesperhart'))
        self.assertEqual(a.vertices,b.vertices);self.assertEqual(a.faces,b.faces);self.assertIsNot(a,b)
    def test_invalid_settings(self):
        for s in (Settings(preset='bad'),Settings(width=float('nan')),Settings(grain=1.1),Settings(span=.5),Settings(palette='bad')):
            with self.assertRaises(ValueError):build(s)
    def test_export_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            for name in PRESETS:
                m=build(Settings(preset=name));p=Path(d)/(name+'.obj');m.write(p);r=audit(p)
                self.assertEqual(r['errors'],[]);self.assertEqual(r['boundary_edges'],0);self.assertEqual(r['triangles'],len(m.faces))
    def test_json_roundtrip(self):
        s=Settings(preset='tideveil',palette='frost',span=1.1);self.assertEqual(s,Settings(**json.loads(json.dumps(s.to_dict()))))
if __name__=='__main__':unittest.main()
