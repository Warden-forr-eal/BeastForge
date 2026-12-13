import unittest,tempfile
from pathlib import Path
import numpy as np
from surface import Surface
from art_surface import wrap_shell,recolor,transplant
from detail import MeshSurface
from component_audit import report
class ArtSurfaceTests(unittest.TestCase):
 def setUp(self):
  self.m=Surface();self.m.material('base',(.3,.4,.5));self.m.material('metal',(.6,.6,.8));self.m.material('rim',(.8,.6,.2));self.m.oval('body',(0,0,0),(1,2,1),'base',32,16)
  self.c=np.array([[(0,y,0) for a in np.linspace(.25,1.1,5)] for y in np.linspace(-.5,.5,5)]);self.d=np.array([[(np.sin(a),0,np.cos(a)) for a in np.linspace(.25,1.1,5)] for y in np.linspace(-.5,.5,5)])
 def test_wrap_closed(self):
  n=wrap_shell(self.m,MeshSurface(self.m,['body']),'plate',self.c,self.d,'metal','rim');self.assertEqual(n,96)
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'test.obj';self.m.write(p);r=report(p);self.assertEqual(r['errors'],[]);self.assertEqual(r['boundary_edges'],0);self.assertEqual(r['orientation_review'],[]);self.assertEqual(r['component_count'],2)
 def test_miss_transactional(self):
  n=len(self.m.faces);v=len(self.m.vertices)
  with self.assertRaises(ValueError):wrap_shell(self.m,MeshSurface(self.m,['body']),'plate',self.c+np.array([0,9,0]),self.d,'metal','rim')
  self.assertEqual((n,v),(len(self.m.faces),len(self.m.vertices)))
 def test_bad_direction(self):
  with self.assertRaises(ValueError):wrap_shell(self.m,MeshSurface(self.m,['body']),'plate',self.c,self.d*0,'metal','rim')
 def test_recolor_preserves_vertices(self):
  v=self.m.vertices.copy();recolor(self.m,['body'],{'base':'rim'});self.assertEqual(self.m.vertices,v);self.assertTrue(all(f[4]=='rim' for f in self.m.faces))
 def test_transplant_preserves_other_groups(self):
  m=self.m;m.oval('extra',(0,0,3),(.2,.2,.2),'base',8,5);source=Surface();source.material('base',(.3,.4,.5));source.oval('body',(0,0,0),(.7,1.5,.7),'base',16,8)
  result=transplant(m,source,['body']);self.assertEqual(sum(f[3]=='body' for f in result.faces),len(source.faces));self.assertEqual(sum(f[3]=='extra' for f in result.faces),sum(f[3]=='extra' for f in m.faces))
if __name__=='__main__':unittest.main()
