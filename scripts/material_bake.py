"""Coordinate-continuous procedural material atlas. Padded per-triangle UV charts.
No mesh edits. Z up, +Y forward for the example canid coat.
"""
from pathlib import Path
import argparse,json,math
import numpy as np
from PIL import Image

def read_obj(path):
    p=Path(path);v=[];f=[];g=[];m=[];mats={'default':(.55,.55,.55)};group=mat='default'
    for l in p.read_text().splitlines():
        a=l.split()
        if not a:continue
        if a[0]=='v':v.append(list(map(float,a[1:4])))
        elif a[0]=='g':group=' '.join(a[1:])
        elif a[0]=='usemtl':mat=a[1]
        elif a[0]=='mtllib':
            for l2 in (p.parent/a[1]).read_text().splitlines():
                b=l2.split()
                if b and b[0]=='newmtl':name=b[1]
                if b and b[0]=='Kd':mats[name]=tuple(map(float,b[1:4]))
        elif a[0]=='f':
            if len(a)!=4:raise ValueError('Triangular OBJ required')
            f.append([int(x.split('/')[0])-1 for x in a[1:]]);g.append(group);m.append(mat)
    v=np.array(v);f=np.array(f)
    if not len(f) or f.min()<0 or f.max()>=len(v) or not np.isfinite(v).all():raise ValueError('Invalid geometry')
    return v,f,np.array([mats[x] for x in m]),np.array(g),np.array(m)

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

def noise3(x,y,z):
    """Deterministic smooth lattice noise, without repeating sinusoidal bands."""
    ix=np.floor(x).astype(np.int64);iy=np.floor(y).astype(np.int64);iz=np.floor(z).astype(np.int64)
    fx=x-ix;fy=y-iy;fz=z-iz;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);fz=fz*fz*(3-2*fz)
    # integer mixing avoids periodic directional striping
    def at(a,b,c):
        k=(a*73856093)^(b*19349663)^(c*83492791);k=(k^(k>>13))*1274126177;k=k^(k>>16);return (k & 65535)/32767.5-1
    r=np.zeros_like(x,dtype=float)
    for a in (0,1):
        for b in (0,1):
            for c in (0,1):r+=at(ix+a,iy+b,iz+c)*(fx if a else 1-fx)*(fy if b else 1-fy)*(fz if c else 1-fz)
    return r

def field(p,c,g,m,profile):
    x,y,z=np.moveaxis(p,-1,0);n=(np.sin(17*x+9*y+12*z)+np.sin(23*x-14*y+19*z)+np.sin(37*x+29*y-7*z))/3
    macro=(np.sin(4.7*x+2*y+3.9*z)+np.sin(8*x-3.3*y+5*z))/2
    color=np.broadcast_to(c,p.shape).copy();r=np.full(x.shape,.6);metal=np.zeros_like(r);h=.5+.08*n
    if profile=='fur' and (g=='skin' or g.startswith(('cheek','brow','ear'))):
        if g=='skin':
            t=np.clip(.12+.86*smooth(1.17,2.15,z)-.23*smooth(.55,1.3,y)*(1-smooth(1.7,2.1,z))+.25*smooth(1.32,1.95,y)*smooth(1.86,2.15,z)+.18*(1-smooth(.16,.48,z))+.065*macro,0,1)
            cs=np.array([[.82,.78,.68],[.61,.55,.44],[.38,.38,.35],[.19,.23,.27]]);k=np.minimum((t*3).astype(int),2);s=t*3-k;color=cs[k]*(1-s[...,None])+cs[k+1]*s[...,None]
        # Elongated noise follows the torso toward the tail and down the limbs.
        leg=1-smooth(.65,1.4,z);a=z*(1-leg)+y*leg;b=y*(1-leg)+z*leg
        grain=noise3(70*x,74*a,12*b);fine=noise3(142*x+8,140*a+3,27*b);patch=noise3(10*x,12*y,13*z)
        color*=(1+.16*grain+.065*fine+.09*patch)[...,None];h=.5+.22*grain+.09*fine;r[:]=.80
    elif profile=='shell':
        if 'gold' in m or m in ('brass','trim','amber'):
            metal[:]=.8;r[:]=.36;color*=(1+.07*macro+.045*n)[...,None];h=.5+.035*n
        elif 'eye' in g or m in ('iris','pupil','gem','glow'):r[:]=.22
        else:
            bands=np.sin(35*y+4*np.sin(5*x)+4*z);grain=np.sin(104*y+13*z+2*np.sin(15*x));color*=(1+.13*macro+.06*bands+.035*grain+.04*n)[...,None];h=.5+.11*bands+.035*grain;r[:]=np.clip(.48+.06*macro,.25,.8)
    elif m in ('nose','eye_dark','iris','pupil','highlight'):r[:]=.24 if m!='nose' else .42;color*=1+.025*n[...,None]
    else:color*=1+.045*n[...,None]
    return np.clip(color,0,1),r,metal,np.clip(h,0,1)

def bake(source,out,profile='fur',resolution=4096,pad=3,field_fn=None):
    v,f,c,g,m=read_obj(source);n=len(f);cols=math.ceil(math.sqrt(n));tile=resolution//cols
    if tile<2*pad+5:raise ValueError('Atlas too small for padding')
    out=Path(out);out.mkdir(parents=True,exist_ok=True);span=tile-2*pad-1
    u=(np.arange(tile)-pad)/span;s,t=np.meshgrid(u,u);s=np.clip(s,0,1);t=np.clip(t,0,1);e=np.maximum((s+t-1)/2,0);s-=e;t-=e
    albedo=np.zeros((resolution,resolution,3),np.uint8);rough=np.full((resolution,resolution),153,np.uint8);metal=np.zeros_like(rough);height=np.full_like(rough,128);uv=np.empty((n,3,2));tri=v[f]
    # Batch charts sharing a group/material so the procedural fields evaluate in arrays.
    pairs={}
    for i, key in enumerate(zip(g,m)): pairs.setdefault(key,[]).append(i)
    yy,xx=np.indices((tile,tile))
    for (group,mat),ids in pairs.items():
        for start in range(0,len(ids),128):
            i=np.array(ids[start:start+128]);row,col=np.divmod(i,cols);x=col*tile;y=row*tile
            p=tri[i,0,None,None,:]+s[None,:,:,None]*(tri[i,1]-tri[i,0])[:,None,None,:]+t[None,:,:,None]*(tri[i,2]-tri[i,0])[:,None,None,:]
            a,b,k,h=(field_fn or field)(p,c[i,None,None,:],group,mat,profile)
            sl=(y[:,None,None]+yy,x[:,None,None]+xx)
            albedo[sl]=np.rint(a*255).astype(np.uint8);rough[sl]=np.rint(b*255).astype(np.uint8);metal[sl]=np.rint(k*255).astype(np.uint8);height[sl]=np.rint(h*255).astype(np.uint8)
            uv[i,0]=np.stack((x+pad+.5,y+pad+.5),1);uv[i,1]=np.stack((x+pad+span+.5,y+pad+.5),1);uv[i,2]=np.stack((x+pad+.5,y+pad+span+.5),1)
    for name,arr in [('basecolor',albedo),('roughness',rough),('metallic',metal),('height',height)]:Image.fromarray(arr).save(out/(name+'.png'),compress_level=1)
    with (out/'textured.obj').open('w') as o:
        o.write('# BeastForge material atlas; Z up, +Y forward\nmtllib textured.mtl\n');o.writelines('v %.8f %.8f %.8f\n'%tuple(q) for q in v);o.writelines('vt %.10f %.10f\n'%(q[0]/resolution,1-q[1]/resolution) for q in uv.reshape(-1,2));o.write('usemtl atlas\n');last=None
        for i,(a,b,d) in enumerate(f):
            if g[i]!=last:o.write('g '+g[i]+'\n');last=g[i]
            o.write(f'f {a+1}/{3*i+1} {b+1}/{3*i+2} {d+1}/{3*i+3}\n')
    (out/'textured.mtl').write_text('newmtl atlas\nKd 1 1 1\nKa 0.1 0.1 0.1\nKs 0.15 0.15 0.15\nmap_Kd basecolor.png\nmap_Pr roughness.png\nmap_Pm metallic.png\nmap_Bump -bm 0.08 height.png\n');np.save(out/'uv_pixels.npy',uv)
    report={'source':Path(source).name,'profile':profile,'vertices':len(v),'triangles':n,'resolution':resolution,'chart_px':tile,'padding_px':pad,'geometry_changed':False};(out/'bake.json').write_text(json.dumps(report,indent=2));return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('out');p.add_argument('--profile',choices=['fur','shell'],default='fur');p.add_argument('--resolution',type=int,default=4096);a=p.parse_args();print(bake(a.source,a.out,a.profile,a.resolution))
