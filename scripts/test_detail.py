import unittest,tempfile
from pathlib import Path
import numpy as np
from anatomy import Anatomy,ellipsoid
from detail import MeshSurface,Patch,scale_patch,TRIS_PER_SCALE
from component_audit import report
class DetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=Anatomy()
        for n in ('skin','edge','crest','plate'):cls.base.material(n,(.4,.5,.6))
        cls.base.skin('body',ellipsoid((0,0,0),(1,1,1)),((-1.3,-1.3,-1.3),(1.3,1.3,1.3)),'skin',3500,40)
        cls.source=MeshSurface(cls.base)
    def params(self,**kw):
        p=dict(mesh=Anatomy(),source=self.source,patch=Patch((0,0,2),(0,0,-1),(1,0,0),(-.4,.4,-.4,.4),4),name='scale',spacing=(.3,.3),size=(.14,.19),relief=.04,embed=.025,materials=('edge','crest','plate'),budget=500)
        p.update(kw)
        for n in ('edge','crest','plate'):p['mesh'].material(n,(.4,.5,.6))
        return p
    def test_ray_actual_mesh(self):
        h=self.source.ray((0,0,2),(0,0,-1),4);self.assertGreater(h.point[2],.98);self.assertGreater(h.normal[2],.9);self.assertIsNone(self.source.ray((2,0,2),(0,0,-1),4))
        t=self.source.t[h.face];self.assertAlmostEqual(float(np.dot(h.point-t[0],h.normal)),0,places=8)
    def test_group_filter(self):
        with self.assertRaises(ValueError):MeshSurface(self.base,{'missing'})
    def test_closed_scale_shells(self):
        p=self.params();r=scale_patch(**p);self.assertGreater(r['placed'],0);self.assertEqual(len(p['mesh'].faces),r['placed']*TRIS_PER_SCALE)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'scales.obj';p['mesh'].write(f);a=report(f,r['placed']);self.assertEqual(a['errors'],[]);self.assertEqual(a['boundary_edges'],0);self.assertEqual(a['orientation_review'],[])
    def test_budget(self):
        p=self.params(budget=TRIS_PER_SCALE+5);r=scale_patch(**p);self.assertEqual(r['placed'],1);self.assertGreater(r['budget_skipped'],0)
    def test_region(self):
        r=scale_patch(**self.params(region=lambda u,v:False));self.assertEqual(r['placed'],0);self.assertGreater(r['masked'],0)
    def test_style(self):
        r=scale_patch(**self.params(style=lambda u,v,h:(.11,.16,.03,'edge'),profile='scute'));self.assertTrue(r['sites']);self.assertTrue(all(s['size']==[.11,.16] and s['material']=='edge' for s in r['sites']))
    def test_deterministic(self):
        a,b=self.params(),self.params();self.assertEqual(scale_patch(**a),scale_patch(**b));self.assertEqual(a['mesh'].vertices,b['mesh'].vertices)
    def test_reject_invalid(self):
        for kw in ({'spacing':(0,.2)},{'profile':'wrong'},{'budget':-1}):
            with self.assertRaises(ValueError):scale_patch(**self.params(**kw))
    def test_missed_patch(self):
        r=scale_patch(**self.params(patch=Patch((4,0,2),(0,0,-1),(1,0,0),(-.4,.4,-.4,.4),4)));self.assertEqual(r['placed'],0);self.assertGreater(r['missed'],0)
if __name__=='__main__':unittest.main()
