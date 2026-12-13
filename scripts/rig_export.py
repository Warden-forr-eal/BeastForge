"""Self-contained glTF 2.0 skin and rotation animation export. No DCC dependency."""
import base64,json
from pathlib import Path
import numpy as np
from rig import quaternion,validate_weights
# Z-up +Y-forward -> glTF Y-up -Z-forward. Proper rotation, no mirrored winding.
C=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
def export_gltf(path,mesh,skeleton,j,w,clips):
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    if path.suffix!='.gltf':raise ValueError('Expected .gltf')
    v=np.asarray(mesh.vertices,float);validate_weights(j,w,len(v),len(skeleton.bones));data=bytearray();views=[];accessors=[]
    def acc(arr,kind,typ,target=None,bounds=False):
        a=np.ascontiguousarray(arr);data.extend(b'\0'*((-len(data))%4));offset=len(data);data.extend(a.tobytes());view={'buffer':0,'byteOffset':offset,'byteLength':a.nbytes}
        if target:view['target']=target
        views.append(view);item={'bufferView':len(views)-1,'componentType':typ,'count':len(a),'type':kind}
        if bounds:item.update(min=np.min(a,axis=0).reshape(-1).tolist(),max=np.max(a,axis=0).reshape(-1).tolist())
        accessors.append(item);return len(accessors)-1
    p=(v@C.T).astype('<f4'); pa=acc(p,'VEC3',5126,34962,True);ja=acc(j.astype('<u2'),'VEC4',5123,34962);wa=acc(w.astype('<f4'),'VEC4',5126,34962)
    f=np.asarray([x[:3] for x in mesh.faces])-1
    raw=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);n=np.zeros_like(p)
    for k in range(3):np.add.at(n,f[:,k],raw)
    length=np.linalg.norm(n,axis=1);n[length<1e-10]=[0,1,0];n/=np.linalg.norm(n,axis=1)[:,None];na=acc(n.astype('<f4'),'VEC3',5126,34962)
    mats=[];primitives=[]
    for name,rgb in mesh.materials.items():
        ids=[i for i,x in enumerate(mesh.faces) if x[-1]==name]
        if not ids:continue
        mats.append({'name':name,'pbrMetallicRoughness':{'baseColorFactor':[*rgb,1],'metallicFactor':0,'roughnessFactor':.8}})
        ia=acc(f[ids].astype('<u4').reshape(-1),'SCALAR',5125,34963)
        primitives.append({'attributes':{'POSITION':pa,'NORMAL':na,'JOINTS_0':ja,'WEIGHTS_0':wa},'indices':ia,'material':len(mats)-1})
    nodes=[];ib=[]
    for i,b in enumerate(skeleton.bones):
        parent=skeleton.parents[i];delta=skeleton.heads[i]-(skeleton.heads[parent] if parent>=0 else 0)
        node={'name':b.name,'translation':(C@delta).tolist()};children=[k for k,x in enumerate(skeleton.parents) if x==i]
        if children:node['children']=children
        nodes.append(node);inverse=np.eye(4);inverse[:3,3]=-C@skeleton.heads[i];ib.append(inverse.T.reshape(-1))
    iba=acc(np.array(ib,dtype='<f4'),'MAT4',5126);nodes.append({'name':'CreatureMesh','mesh':0,'skin':0})
    animations=[]
    for name,keys in clips.items():
        times=np.array([t for t,_ in keys],dtype='<f4')
        if len(times)<2 or not np.isfinite(times).all() or times[0]<0 or np.any(np.diff(times)<=0):raise ValueError('Invalid keyframe times')
        for _,pose in keys:skeleton.matrices(pose)
        ta=acc(times,'SCALAR',5126,bounds=True);samplers=[];channels=[]
        for i,b in enumerate(skeleton.bones):
            if not any(b.name in pose for _,pose in keys):continue
            qs=[]
            for _,pose in keys:
                axis,deg=pose.get(b.name,((1,0,0),0));q=quaternion(C@np.asarray(axis),deg)
                if qs and np.dot(q,qs[-1])<0:q=-q
                qs.append(q)
            qa=acc(np.array(qs,dtype='<f4'),'VEC4',5126);samplers.append({'input':ta,'output':qa,'interpolation':'LINEAR'});channels.append({'sampler':len(samplers)-1,'target':{'node':i,'path':'rotation'}})
        if channels:animations.append({'name':name,'samplers':samplers,'channels':channels})
    doc={'asset':{'version':'2.0','generator':'BeastForge v0.9'},'scene':0,'scenes':[{'nodes':[0,len(nodes)-1]}],'nodes':nodes,'meshes':[{'primitives':primitives}],'skins':[{'joints':list(range(len(skeleton.bones))),'skeleton':0,'inverseBindMatrices':iba}],'materials':mats,'animations':animations,'buffers':[{'byteLength':len(data),'uri':'data:application/octet-stream;base64,'+base64.b64encode(data).decode()}],'bufferViews':views,'accessors':accessors}
    path.write_text(json.dumps(doc,separators=(',',':')));return doc
