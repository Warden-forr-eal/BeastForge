import json,tempfile,unittest
from pathlib import Path
import numpy as np
from surface import Surface
from creative import copy_selected,lock,anchored_lock,rim_panel,tapered_fan,append_transformed
from creative_recipe import compile_recipe,run
from detail import MeshSurface
from component_audit import report

class TestCreative(unittest.TestCase):
 def fixture(self):
  m=Surface();m.material('skin',(.2,.4,.5));m.material('edge',(.8,.6,.2));m.oval('body',(0,0,0),(1,1,1),'skin',24,12);m.oval('extra',(0,0,3),(.3,.3,.3),'skin',12,6);return m
 def audit(self,m):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'test.obj';m.write(p);r=report(p);self.assertFalse(r['errors']);self.assertEqual(r['boundary_edges'],0);self.assertFalse(r['orientation_review'])
 def test_copy_exact(self):
  m=self.fixture();n=copy_selected(m,lambda g:g=='body');self.assertEqual({f[3] for f in n.faces},{'body'});self.assertEqual(n.vertices,m.vertices[:len(n.vertices)]);self.audit(n)
 def test_lock(self):
  m=self.fixture();lock(m,'lock',[(1,0,0),(1.2,-.4,.1),(1.3,-.8,0)],[.1,.16,0],[.05,.07,0],'skin');self.audit(m)
 def test_anchored_lock(self):
  m=self.fixture();s=MeshSurface(m,['body']);self.assertTrue(anchored_lock(m,s,'lock',(2,0,0),(-1,0,0),[(0,0,0),(.15,-.25,0),(.20,-.55,0)],[.1,.14,0],[.05,.07,0],'skin'));self.audit(m)
 def test_missing_anchor(self):
  m=self.fixture();s=MeshSurface(m,['body']);count=len(m.faces);self.assertFalse(anchored_lock(m,s,'lock',(2,5,0),(-1,0,0),[(0,0,0),(.1,.2,0),(.2,.4,0)],[.1,.14,0],[.05,.07,0],'skin'));self.assertEqual(len(m.faces),count)
 def test_rim_panel(self):
  m=self.fixture();s=MeshSurface(m,['body']);self.assertTrue(rim_panel(m,'plate',s,(2,0,0),(-1,0,0),(0,1,0),(0,0,1),[(-.25,-.2),(.25,-.2),(.25,.2),(-.25,.2)],'skin','edge'));self.audit(m)
 def test_bad_outline(self):
  m=self.fixture();s=MeshSurface(m,['body']);n=len(m.faces)
  with self.assertRaises(ValueError):rim_panel(m,'plate',s,(2,0,0),(-1,0,0),(0,1,0),(0,0,1),[(-.25,-.2),(.25,.2),(.25,-.2),(-.25,.2)],'skin','edge')
  self.assertEqual(n,len(m.faces))
 def test_transformed_append(self):
  m=self.fixture();n=copy_selected(m,lambda g:g=='extra');v=len(m.vertices);append_transformed(m,n,lambda x:x+np.array([0,1,0]));self.assertTrue(np.allclose(m.vertices[v:],np.array(n.vertices)+[0,1,0]));self.audit(m)
 def test_fan(self):
  m=self.fixture();tapered_fan(m,'fan',[(0,0,1)], [[(0,0,0),(0,-.4,.1),(0,-.8,.3)]], [[.15,.20,0]],[[.05,.09,0]],['skin']);self.audit(m)
 def recipe(self):return {'schema':1,'budget':5000,'source_groups':['body'],'replace':['extra'],'operations':[{'kind':'lock','name':'crest','origin':[2,0,0],'ray':[-1,0,0],'offsets':[[0,0,0],[.15,-.2,0],[.2,-.6,0]],'widths':[.10,.12,0],'depths':[.05,.07,0],'material':'skin'}]}
 def test_recipe_transaction(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'source.obj';self.fixture().write(p);b=p.read_bytes();q=Path(t)/'new.obj';r=run(p,self.recipe(),q);self.assertFalse(r['errors']);self.assertEqual(p.read_bytes(),b);self.assertEqual(len(r['operations']),1);self.assertTrue(q.exists())
 def test_recipe_budget(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'source.obj';self.fixture().write(p);r=self.recipe();r['budget']=1;q=Path(t)/'new.obj'
   with self.assertRaises(ValueError):run(p,r,q)
   self.assertFalse(q.exists())
 def test_recipe_replacement(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'source.obj';self.fixture().write(p);r=self.recipe();r['replace']=['missing']
   with self.assertRaises(ValueError):compile_recipe(p,r)
 def test_recipe_preserve_source(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'source.obj';self.fixture().write(p);before=p.read_bytes()
   with self.assertRaises(FileExistsError):run(p,self.recipe(),p)
   self.assertEqual(before,p.read_bytes())
