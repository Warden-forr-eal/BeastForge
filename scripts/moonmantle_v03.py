"""Moonmantle: organic shell plates, tapered insect limbs and inset face."""
from pathlib import Path
from math import sin,cos,pi
from organic import Organic

def build():
    m=Organic()
    palette={'deep':'172636','shadow':'111827','indigo':'30465E','blue':'526E8D','ice':'83A6B5','rim':'B9D1CE','gold':'B79B62','goldlit':'E5CB8D','cream':'EFE6C2','eye':'A7F3DE','pupil':'152831','joint':'233342','belly':'475461','violet':'454663','glint':'F5FFF8'}
    for k,h in palette.items():m.material(k,tuple(int(h[i:i+2],16)/255 for i in (0,2,4)))
    def loft(n,rows,mat,s=16,steps=2,**kw):m.curve_loft(n,rows,mat,s,steps,**kw)
    def lens(n,c,axes,r,mat,s=16,rings=6):m.lens(n,c,axes,r,mat,s,rings)
    def blade(n,rows,mat,s=12,ref=(0,0,1)):m.blade(n,rows,mat,s,reference=ref)
    # A low, broad abdomen under two tapered, vaulted, solid wing cases.
    loft('abdomen',[((0,-1.85,1.18),0,0),((0,-1.54,1.24),.37,.63),((0,-.95,1.29),.60,1.01),((0,-.22,1.33),.65,1.16),((0,.43,1.36),.54,.99),((0,.91,1.41),.38,.64),((0,1.12,1.49),.24,.36)],lambda i,t:'indigo' if cos(t)>.35 else 'deep' if cos(t)>-.62 else 'belly',24,fixed_axis=(0,1,0))
    # Continuous shell surface, split into distinct wing cases and scalloped overlapping collar.
    def shell(s,u,v,offset=0):
        # u along body, v from center seam to outside edge. Width and vault taper organically.
        y=-1.82+2.86*u+.39*v*v*(1-2*u); envelope=sin(pi*(.09+.82*u))**.72
        w=.19+1.18*envelope; h=.24+1.06*envelope
        theta=.035+1.41*v
        return (s*(.018+w*sin(theta)),y+.12*v*v*sin(pi*u),1.23+h*cos(theta)+offset)
    for s,side in [(-1,'L'),(1,'R')]:
        def coat(u,v,part):
            if part!='top':return 'deep'
            if v>.92:return 'gold' if .18<u<.83 else 'ice'
            if v<.09:return 'ice'
            if .36<v<.45:return 'blue'
            return 'indigo' if v>.69 else 'blue' if u>.32 else 'violet'
        m.panel('elytron_'+side,lambda u,v:shell(s,u,v),coat,16,10,.085,reverse=s>0)
        # Sculpted crescent-shaped raised ridges follow the shell surface instead of floating bars.
        for j,(u0,width) in enumerate([(.24,.075),(.51,.085),(.77,.07)]):
            def crest(u,v):
                vv=.12+.80*v; uu=u0+width*u+.08*sin(pi*v)
                lift=.025+.09*sin(pi*u)*sin(pi*v)
                return shell(s,uu,vv,lift)
            m.panel('crescent_ridge_'+side+str(j),crest,lambda u,v,p:'deep' if p=='bottom' else 'gold' if p=='edge' else 'ice' if u>.65 else 'blue',3,8,.055,reverse=s>0)
        # Overlapping flared collar plates, shaped into a taper instead of cones.
        for j in range(3):
            y=.83-j*.24;z=1.84+j*.055
            blade('collar_'+side+str(j),[((s*.38,y+.12,z),.10,.18),((s*.75,y+.07,z+.18),.14,.27),((s*1.10,y-.09,z+.14),.11,.23),((s*(1.36+j*.03),y-.34,z-.01),.055,.13),((s*(1.49+j*.03),y-.50,z-.13),0,0)],lambda i,t:'goldlit' if i==3 else 'ice' if cos(t)>.45 else 'indigo',14)
        # Different leg postures and lengths; broad root narrows toward articulated tarsus.
        for j,(y,dy,reach,h) in enumerate([(.65,.59,1.66,1.17),(-.05,-.01,1.96,1.10),(-.91,-.65,1.77,1.02)]):
            root=(s*.62,y,1.37);knee=(s*reach,y+dy,h)
            loft('femur_'+side+str(j),[(root,.23,.23),((s*.92,y+dy*.22,1.42),.29,.23),((s*(reach-.36),y+dy*.70,h+.14),.22,.16),(knee,.13,.125)],lambda i,t:'ice' if cos(t)>.76 else 'blue' if cos(t)>.03 else 'joint',16)
            lens('joint_'+side+str(j),knee,((0,0,1),(1,0,0)),(.17,.15,.14),'joint',10,4)
            loft('tibia_'+side+str(j),[(knee,.125,.13),((s*(reach+.13),y+dy+.05,h-.24),.16,.095),((s*(reach+.17),y+dy+.09,.48),.11,.075),((s*(reach+.08),y+dy+.21,.24),.075,.075),((s*(reach+.12),y+dy+.36,.10),.085,.09)],lambda i,t:'gold' if i==3 else 'ice' if cos(t)>.7 else 'indigo' if cos(t)>-.2 else 'deep',14)
            blade('knee_shell_'+side+str(j),[((s*(reach-.21),y+dy-.04,h+.12),.065,.10),((s*(reach+.04),y+dy,h+.13),.09,.13),((s*(reach+.17),y+dy+.11,h-.08),.07,.07),((s*(reach+.18),y+dy+.15,h-.27),0,0)],lambda i,t:'goldlit' if cos(t)>.3 else 'gold',12)
            for q in (-1,1):
                loft('tarsal_claw_'+side+str(j)+str(q+1),[((s*(reach+.12)+q*.045,y+dy+.32,.12),.065,.052),((s*(reach+.14)+q*.075,y+dy+.43,.10),.045,.04),((s*(reach+.17)+q*.09,y+dy+.56,.035),0,0)],'cream',10,steps=1)
    # Broad browed head, sharply shaped cheeks, mouth plates and forward tilted eyes.
    loft('head',[((0,.70,1.59),.21,.33),((0,1.03,1.64),.42,.56),((0,1.31,1.61),.43,.64),((0,1.58,1.51),.31,.51),((0,1.84,1.43),.16,.31),((0,1.97,1.39),0,0)],lambda i,t:'ice' if cos(t)>.85 else 'blue' if cos(t)>.22 else 'indigo' if cos(t)>-.6 else 'deep',24,fixed_axis=(0,1,0))
    loft('mouth_base',[((0,1.17,1.28),.115,.33),((0,1.52,1.23),.12,.37),((0,1.81,1.30),.07,.22),((0,1.89,1.34),0,0)],'deep',16,fixed_axis=(0,1,0))
    for s,side in [(-1,'L'),(1,'R')]:
        # Correct axis: depth normal points outward along the skull, not forward into the face.
        normal=(s*.83,.56,.05);vertical=(0,0,1)
        lens('socket_'+side,(s*.47,1.52,1.66),(normal,vertical),(.105,.25,.27),'shadow',16,6)
        lens('eye_'+side,(s*.53,1.56,1.675),(normal,vertical),(.07,.18,.19),'eye',18,6)
        lens('pupil_'+side,(s*.585,1.60,1.677),(normal,vertical),(.022,.135,.056),'pupil',16,6)
        lens('glint_'+side,(s*.600,1.612,1.748),(normal,vertical),(.013,.034,.027),'glint',12,5)
        loft('brow_'+side,[((s*.30,1.22,1.96),.06,.09),((s*.54,1.34,1.94),.115,.12),((s*.65,1.52,1.86),.09,.09),((s*.52,1.76,1.75),.045,.055),((s*.34,1.87,1.58),0,0)],lambda i,t:'goldlit' if cos(t)>.42 else 'gold',14)
        blade('cheek_'+side,[((s*.32,1.75,1.42),.06,.12),((s*.59,1.53,1.43),.095,.17),((s*.73,1.24,1.53),.09,.14),((s*.87,.99,1.69),0,0)],lambda i,t:'ice' if cos(t)>.3 else 'indigo',14)
        # Curved, tapering mandibles express insect anatomy, not a humanoid mouth.
        loft('mandible_'+side,[((s*.35,1.47,1.29),.11,.13),((s*.40,1.70,1.22),.11,.10),((s*.30,1.94,1.23),.075,.09),((s*.17,2.06,1.34),.045,.045),((s*.10,2.08,1.43),0,0)],lambda i,t:'cream' if i>1 else 'gold',14)
        # Tall outward-sweeping antenna, with a crescent blade following the spine.
        loft('antenna_'+side,[((s*.23,1.19,1.99),.13,.12),((s*.37,1.09,2.22),.13,.11),((s*.62,.99,2.46),.09,.10),((s*.85,1.03,2.72),.07,.09),((s*.94,1.21,2.98),.055,.06),((s*.85,1.46,3.15),.03,.04),((s*.72,1.59,3.19),0,0)],lambda i,t:'indigo' if i==0 else 'goldlit' if cos(t)>.2 else 'gold',14)
        blade('lunar_crest_'+side,[((s*.38,1.06,2.25),.045,.13),((s*.65,.92,2.49),.07,.23),((s*.90,.95,2.76),.09,.29),((s*1.01,1.13,3.04),.055,.21),((s*.87,1.39,3.20),.035,.12),((s*.72,1.59,3.19),0,0)],lambda i,t:'cream' if i>=3 else 'rim' if cos(t)>.2 else 'blue',16,ref=(0,1,0))
    lens('forehead_rim',(0,1.51,1.96),((0,.7,.7),(1,0,0)),(.065,.24,.21),'gold',18,6)
    lens('moonstone',(0,1.56,2.015),((0,.7,.7),(1,0,0)),(.065,.13,.12),'eye',16,6)
    return m

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);args=p.parse_args();build().write(args.output)
