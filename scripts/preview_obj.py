"""CPU orthographic, z-buffered OBJ preview. Optional dependencies: numpy, Pillow.
This is not Blender or engine rendering. Supports toolkit-generated OBJ/MTL files.
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def load(p):
    v=[]; f=[]; c=[]; mats={}; color=(.55,.55,.55)
    for line in p.read_text().splitlines():
        a=line.split()
        if not a:continue
        if a[0]=='mtllib':
            for l in (p.parent/Path(a[1]).name).read_text().splitlines():
                b=l.split()
                if not b:continue
                if b[0]=='newmtl':name=b[1]
                if b[0]=='Kd':mats[name]=tuple(map(float,b[1:]))
        elif a[0]=='v':v.append(tuple(map(float,a[1:4])))
        elif a[0]=='usemtl':color=mats[a[1]]
        elif a[0]=='f':f.append([int(x.split('/')[0])-1 for x in a[1:]]);c.append(color)
    return np.array(v),np.array(f),np.array(c)
def norm(a):return a/np.linalg.norm(a,axis=-1,keepdims=True)
def render(mesh, direction, size=(620,430), scale=None, wire=False):
    v,f,c=mesh; w,h=size; d=norm(np.array(direction,dtype=float));right=norm(np.cross([0,0,1],d));up=np.cross(d,right);center=(v.min(0)+v.max(0))/2
    v=v-center;xy=np.stack((v@right,-v@up,v@d),axis=1);xy[:,:2]*=scale or min(w/(np.ptp(xy[:,0])*1.14),h/(np.ptp(xy[:,1])*1.14));xy[:,:2]+=[w/2,h/2]
    n=norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]));light=norm(d*.55+up*.8-right*.6);shade=.58+.42*np.clip(n@light,0,1);colors=np.uint8(np.clip(c*shade[:,None]*255,0,255));im=np.full((h,w,3),[232,235,229],dtype=np.uint8);z=np.full((h,w),-np.inf)
    for k,ids in enumerate(f):
        a,b,e=xy[ids];x0=max(0,int(np.floor(min(a[0],b[0],e[0]))));x1=min(w-1,int(np.ceil(max(a[0],b[0],e[0]))));y0=max(0,int(np.floor(min(a[1],b[1],e[1]))));y1=min(h-1,int(np.ceil(max(a[1],b[1],e[1]))));
        if x0>x1 or y0>y1:continue
        u=b-a;q=e-a;den=u[0]*q[1]-u[1]*q[0]
        if abs(den)<1e-9:continue
        yy,xx=np.ogrid[y0:y1+1,x0:x1+1];xx=xx+.5-a[0];yy=yy+.5-a[1];s=(xx*q[1]-yy*q[0])/den;t=(u[0]*yy-u[1]*xx)/den;zz=a[2]+s*u[2]+t*q[2];zs=z[y0:y1+1,x0:x1+1];mask=(s>=-1e-8)&(t>=-1e-8)&(s+t<=1+1e-8)&(zz>zs);zs[mask]=zz[mask];region=im[y0:y1+1,x0:x1+1];region[mask]=colors[k]
        if wire:
            # Barycentric weights converted to pixel distance to each projected edge.
            ds=np.minimum(np.minimum(np.abs(s*den)/max(np.linalg.norm(q[:2]),1e-9),np.abs(t*den)/max(np.linalg.norm(u[:2]),1e-9)),np.abs((1-s-t)*den)/max(np.linalg.norm((b-e)[:2]),1e-9))
            region[mask & (ds<.65)]=np.uint8(colors[k]*.48)
    return Image.fromarray(im)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('obj',type=Path);p.add_argument('output',type=Path);a=p.parse_args();m=load(a.obj);scale=min(530/max(np.ptp(m[0][:,0]),np.ptp(m[0][:,1])),338/np.ptp(m[0][:,2]));sheet=Image.new('RGB',(1240,1000),'#e8ebe5');draw=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype('DejaVuSans.ttf',21);title=ImageFont.truetype('DejaVuSans-Bold.ttf',32)
    except OSError:font=title=ImageFont.load_default()
    draw.text((620,28),'REEDGLIDER / SCULPT PASS',font=title,fill='#203b35',anchor='mt')
    for i,(label,d) in enumerate([('Front',(0,1,.07)),('Side',(1,0,.07)),('Rear',(0,-1,.07)),('Three-quarter',(1,1,.40))]):
        x=(i%2)*620;y=80+(i//2)*440;draw.text((x+310,y),label,font=font,fill='#203b35',anchor='mt');sheet.paste(render(m,d,(620,400),scale=scale),(x,y+28))
    draw.text((620,976),'Orthographic software preview • not Blender or engine rendering',font=font,fill='#52615a',anchor='ms');sheet.save(a.output)
if __name__=='__main__':main()
