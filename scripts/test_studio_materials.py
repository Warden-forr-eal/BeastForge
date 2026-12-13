import unittest,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from material_bake import read_obj
from studio_materials import studio_field,bake_studio,PROFILES
class StudioMaterialTests(unittest.TestCase):
    def test_fields_bounded_continuous_deterministic(self):
        p=np.array([[.2,.6,1.8],[.20000001,.6,1.8]])
        for profile in PROFILES:
            out=studio_field(p,[.4,.5,.6],'body','hide',profile)
            for a,b in zip(out,studio_field(p,[.4,.5,.6],'body','hide',profile)):
                self.assertTrue(np.isfinite(a).all());self.assertTrue(((a>=0)&(a<=1)).all());np.testing.assert_array_equal(a,b);self.assertLess(np.max(abs(a[0]-a[1])),.001)
    def test_distinct_roles(self):
        p=np.array([[.4,.3,.7]])
        _,r,m,_=studio_field(p,[.6,.5,.2],'trim','gold','shell');self.assertGreater(m[0],.7)
        _,r2,m2,_=studio_field(p,[.2,.5,.6],'body','hide','fur');self.assertEqual(m2[0],0);self.assertGreater(r2[0],r[0])
    def test_portable_bake(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);src=p/'sample.obj';src.write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\ng body\nf 1 2 3\n');out=p/'out'
            bake_studio(src,out,'marine',1024)
            for f in ('basecolor','roughness','metallic','height'):
                with Image.open(out/(f+'.png')) as im:self.assertEqual(im.size,(1024,1024))
            a=read_obj(src);b=read_obj(out/'textured.obj');np.testing.assert_array_equal(a[0],b[0]);np.testing.assert_array_equal(a[1],b[1])
            with self.assertRaises(FileExistsError):bake_studio(src,out,'marine',1024)
if __name__=='__main__':unittest.main()
