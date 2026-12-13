"""Portable role-aware surface maps; object-space fields without periodic striping."""
from pathlib import Path
import argparse
import numpy as np
from material_bake import bake, noise3, smooth
from studio_core import material_role
PROFILES=('fur','shell','marine')

def studio_field(p,c,g,m,profile):
    x,y,z=np.moveaxis(p,-1,0);role=material_role(m,profile)
    color=np.broadcast_to(c,p.shape).copy()
    broad=noise3(2.1*x+7,2.6*y,2.8*z)
    h=np.full_like(x,.5);rough=np.full_like(x,.5);metal=np.zeros_like(x)
    if role=='gloss':
        color*= (1+.035*broad)[...,None];rough[:]=.23
    elif role=='metal':
        grain=noise3(20*x,70*y,20*z);color*=(1+.13*broad+.06*grain)[...,None]
        h+=.04*grain;rough[:]=np.clip(.30+.09*broad,.13,.55);metal[:]=.78
    elif role=='horn':
        grain=noise3(28*x,29*y,9*z);color*=(1+.15*broad+.09*grain)[...,None]
        h+=.11*grain;rough[:]=.54+.08*broad
    elif role=='fur':
        leg=1-smooth(.65,1.6,z);a=z*(1-leg)+y*leg;b=y*(1-leg)+z*leg
        warp=noise3(6*x,6*a,6*b)*.055
        locks=noise3(23*(x+warp),25*(a+warp),5*b)
        fibres=noise3(65*(x+warp),72*(a+warp),14*b)
        color*=(1+.24*broad+.17*locks+.10*fibres)[...,None]
        h+=.16*locks+.11*fibres;rough[:]=.76+.12*broad
    elif role=='marine':
        flow=noise3(26*x,6*y,18*z);mottle=noise3(7*x,7*y,7*z);fine=noise3(34*x,37*y+11,36*z)
        color*=(1+.23*broad+.17*mottle+.07*flow)[...,None]
        h+=.065*flow+.05*fine;rough[:]=.36+.13*mottle
    else:
        grain=noise3(23*x,56*y,26*z);cells=noise3(12*x,12*y,12*z)
        color*=(1+.25*broad+.16*cells+.10*grain)[...,None]
        h+=.13*cells+.09*grain;rough[:]=.43+.13*cells
    return np.clip(color,0,1),np.clip(rough,.04,.98),metal,np.clip(h,0,1)

def bake_studio(source,out,profile='shell',resolution=2048):
    if profile not in PROFILES:raise ValueError('Unknown material profile')
    if resolution not in (1024,2048,4096):raise ValueError('Resolution must be 1024, 2048 or 4096')
    out=Path(out)
    if out.exists() and any(out.iterdir()):raise FileExistsError('Use an empty output folder')
    return bake(source,out,profile,resolution,field_fn=studio_field)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--profile',choices=PROFILES,default='shell');p.add_argument('--resolution',type=int,choices=(1024,2048,4096),default=2048);a=p.parse_args();print(bake_studio(a.source,a.output,a.profile,a.resolution))
