"""Sample quaternion-interpolated animations and independently validate glTF skin data."""
import base64,json
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from rig import quaternion,deform,deformation_report
from rig_export import C

def interpolate(skeleton,a,b,t):
    if not 0<=t<=1:raise ValueError('Interpolation fraction')
    out={}
    for n in set(a)|set(b):
        if n not in skeleton.ids:raise ValueError('Unknown bone')
        qs=[quaternion(*p.get(n,((1,0,0),0))) for p in (a,b)]
        r=Slerp([0,1],Rotation.from_quat(qs))([t]).as_rotvec()[0];l=np.linalg.norm(r);out[n]=(r/l if l>1e-12 else (1,0,0),np.rad2deg(l))
    return out

def validate_clip(mesh,skeleton,j,w,keys,substeps=3,min_ratio=.12,max_ratio=2.8):
    if len(keys)<2 or type(substeps)!=int or substeps<1 or not 0<min_ratio<1<max_ratio or any(b[0]<=a[0] for a,b in zip(keys,keys[1:])):raise ValueError('Invalid clip')
    poses=[interpolate(skeleton,a[1],b[1],i/substeps) for a,b in zip(keys,keys[1:]) for i in range(substeps)]+[keys[-1][1]]
    lo=1.;hi=1.;failed=0
    for p in poses:
        r=deformation_report(mesh,deform(mesh,skeleton,j,w,p));lo=min(lo,r['minimum_area_ratio']);hi=max(hi,r['maximum_area_ratio']);failed+=int(r['minimum_area_ratio']<min_ratio or r['maximum_area_ratio']>max_ratio)
    return {'samples':len(poses),'failed_samples':failed,'min_area_ratio':lo,'max_area_ratio':hi,'passed':failed==0}

def verify_gltf(path,mesh,s,j,w,keys):
    """Independent numeric check of serialized buffer, accessors and keyframes."""
    from pathlib import Path
    doc=json.loads(Path(path).read_text());buf=base64.b64decode(doc['buffers'][0]['uri'].split(',')[1],validate=True)
    if len(buf)!=doc['buffers'][0]['byteLength']:raise ValueError('Buffer length mismatch')
    def read(i):
        a=doc['accessors'][i];b=doc['bufferViews'][a['bufferView']];n={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];dt=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]);o=b.get('byteOffset',0)+a.get('byteOffset',0);size=a['count']*n*dt.itemsize
        if o<0 or o+size>len(buf) or size>b['byteLength']:raise ValueError('Out of bounds accessor')
        return np.frombuffer(buf,dtype=dt,count=a['count']*n,offset=o).reshape(-1,n)
    attrs=doc['meshes'][0]['primitives'][0]['attributes'];v=read(attrs['POSITION']);js=read(attrs['JOINTS_0']);ws=read(attrs['WEIGHTS_0']);ib=read(doc['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    np.testing.assert_allclose(v,np.asarray(mesh.vertices)@C.T,atol=2e-6);np.testing.assert_array_equal(js,j);np.testing.assert_allclose(ws,w,atol=1e-6)
    for primitive in doc['meshes'][0]['primitives']:
        ids=read(primitive['indices']);assert len(ids)%3==0 and ids.max()<len(v)
    anim=doc['animations'][0];err=0.
    for ix,(_,pose) in enumerate(keys):
        rot={c['target']['node']:Rotation.from_quat(read(anim['samplers'][c['sampler']]['output'])[ix]).as_matrix() for c in anim['channels']};world=[]
        for i,b in enumerate(s.bones):
            loc=np.eye(4);loc[:3,3]=doc['nodes'][i]['translation'];loc[:3,:3]=rot.get(i,np.eye(3));parent=s.parents[i];world.append(world[parent]@loc if parent>=0 else loc)
        matrices=np.asarray(world)@ib;q=np.einsum('nkij,nj->nki',matrices[js],np.c_[v,np.ones(len(v))]);actual=np.einsum('nk,nki->ni',ws,q)[:,:3];expected=np.asarray(deform(mesh,s,j,w,pose).vertices)@C.T;err=max(err,float(np.max(np.abs(actual-expected))))
    if err>5e-6:raise ValueError('Roundtrip mismatch')
    return {'keyframes_verified':len(keys),'max_coordinate_error':err,'buffer_bytes':len(buf),'passed':True}
