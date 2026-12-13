import unittest,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from material_bake import read_obj,bake,field,noise3

class MaterialTests(unittest.TestCase):
    def test_noise_deterministic(self):
        a=np.linspace(-1,2,51);np.testing.assert_array_equal(noise3(a,a,a),noise3(a,a,a));self.assertTrue(np.isfinite(noise3(a,a,a)).all())
    def test_fur_continuity(self):
        p=np.array([[.1,.2,1.8],[.10000001,.2,1.8]]);c,*_=field(p,[.4,.4,.4],'skin','pelt','fur');self.assertLess(np.max(abs(c[0]-c[1])),.001)
    def test_material_properties(self):
        p=np.array([[.1,.2,.3]]);_,r,m,_=field(p,[.6,.5,.3],'horn','gold','shell');self.assertAlmostEqual(float(r[0]),.36);self.assertAlmostEqual(float(m[0]),.8)
    def test_bake_tiny(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'source.obj').write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\ng skin\nf 1 2 3\n');out=p/'out';bake(p/'source.obj',out,'fur',64,3);a=read_obj(p/'source.obj');b=read_obj(out/'textured.obj');np.testing.assert_array_equal(a[0],b[0]);np.testing.assert_array_equal(a[1],b[1]);self.assertTrue(np.all(np.load(out/'uv_pixels.npy')<64));self.assertEqual(Image.open(out/'basecolor.png').size,(64,64))
if __name__=='__main__':unittest.main()
