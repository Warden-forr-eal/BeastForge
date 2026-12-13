"""Tideveil: an original reef ray, continuous sculpted fins and coral-gold accents."""
from math import sin,cos,pi
from pathlib import Path
from surface import Surface

def build():
    m=Surface(); colors={'midnight':'102C3C','deep':'174659','teal':'247A83','jade':'3E9F9E','seafoam':'76C7BC','pale':'B4DFCF','belly':'789E9D','shadow':'10222D','gold':'B89C65','ivory':'F2DDB0','coral':'CA7958','corallight':'F6B78A','iris':'F6CE6B','pupil':'182D38','glint':'FFF6DD'}
    for k,h in colors.items():m.material(k,tuple(int(h[i:i+2],16)/255 for i in (0,2,4)))
    def loft(n,r,mat,s=16,steps=2,**kw):m.curve_loft(n,r,mat,s,steps,**kw)
    def lens(n,c,axis,r,mat,s=14,rings=5):m.lens(n,c,axis,r,mat,s,rings)
    def dorsal(i,t):return 'jade' if cos(t)>.8 else 'teal' if cos(t)>.08 else 'deep' if cos(t)>-.45 else 'belly'
    loft('body',[((0,-2.03,.12),0,0),((0,-1.65,.16),.31,.51),((0,-.95,.21),.54,.91),((0,-.15,.22),.65,1.12),((0,.68,.19),.57,.95),((0,1.20,.12),.42,.73),((0,1.60,.04),.29,.52),((0,1.86,.02),.14,.30),((0,1.99,.02),0,0)],dorsal,32,fixed_axis=(0,1,0))
    loft('tail',[((0,-1.6,.13),.30,.40),((0,-2.2,.05),.21,.28),((.12,-2.9,-.10),.13,.18),((.45,-3.65,-.14),.105,.14),((.95,-4.22,.04),.09,.12),((1.48,-4.55,.30),.075,.095),((1.94,-4.74,.47),.04,.055),((2.14,-4.87,.52),0,0)],lambda i,t:'seafoam' if i>5 else 'teal' if cos(t)>.2 else 'deep',20)
    # Wings: long crescent leading edge, scalloped trailing edge, arched tips.
    base=[(.42,-.03,.13,3.25,.83,.10,0),(.88,-.13,.14,3.34,.72,.12,-.02),(1.38,-.32,.17,3.12,.49,.14,-.05),(1.96,-.43,.23,2.93,.32,.17,-.10),(2.53,-.68,.31,2.67,.23,.15,-.16),(3.04,-.93,.43,2.30,.16,.12,-.21),(3.50,-1.15,.59,1.98,.12,.10,-.28),(3.91,-1.35,.80,1.57,.085,.08,-.36),(4.27,-1.58,1.04,1.08,.06,.05,-.40),(4.56,-1.83,1.26,.53,.04,.02,-.44),(4.77,-2.04,1.42,0,0,0,-.48)]
    for s,side in ((-1,'L'),(1,'R')):
        rows=[(s*r[0],*r[1:]) for r in base]
        def coat(i,t):
            q=cos(t);h=sin(t)
            if h<0:return 'pale' if q<-.62 else 'belly' if q<.57 else 'deep'
            if i>=9:return 'ivory'
            if q<-.86:return 'gold' if i>1 else 'seafoam'
            if q>.82:return 'deep'
            if q<-.62:return 'seafoam'
            if i in (7,8):return 'jade'
            return 'teal' if q<.4 else 'jade'
        m.foil('wing_'+side,rows,coat,36)
        # Raised, tapered fin ridges follow actual cross section; no floating plates.
        for j,angle in enumerate((.74,1.47,2.18)):
            rr=[]
            for k in range(1,10):
                x,y,z=m.foil_point(rows[k],angle+.20*sin(k*.37+j*.8));g=sin(pi*(k-.75)/9.5)
                rr.append(((x,y,z+.017),.014+.025*g,.025+.051*g))
            rr.append((m.foil_point(rows[10],angle),0,0))
            loft('wing_rib_'+side+str(j),rr,lambda i,t:'jade' if cos(t)>.1 else 'teal',9,steps=1)
        # Flowing paired cephalic fins give a manta face with a distinct silhouette.
        m.foil('cephalic_'+side,[(s*.36,1.47,.08,.73,.30,.04,.16),(s*.58,1.67,.11,.79,.24,.07,.30),(s*.81,1.92,.22,.72,.17,.08,.48),(s*1.03,2.20,.37,.49,.10,.04,.75),(s*1.13,2.39,.55,.25,.055,.01,.9),(s*1.14,2.50,.68,0,0,0,1.0)],lambda i,t:'ivory' if i==4 else 'gold' if cos(t)>.65 else 'jade' if sin(t)>0 else 'deep',24)
        # Eyes embedded in the raised side cheeks, with oriented almond lids.
        loft('cheek_'+side,[((s*.43,.90,.32),.14,.16),((s*.62,1.30,.37),.25,.24),((s*.62,1.58,.34),.23,.24),((s*.43,1.84,.19),.12,.14),((s*.30,1.98,.11),0,0)],lambda i,t:'jade' if cos(t)>.45 else 'deep',18)
        normal=(s*.70,.58,.40);axis=(normal,(0,0,1))
        lens('socket_'+side,(s*.77,1.54,.46),axis,(.11,.21,.27),'shadow',20,6)
        lens('eye_'+side,(s*.84,1.60,.50),axis,(.075,.156,.198),'iris',20,6)
        lens('pupil_'+side,(s*.89,1.64,.53),axis,(.025,.105,.052),'pupil',16,5)
        lens('glint_'+side,(s*.906,1.66,.60),axis,(.011,.025,.032),'glint',10,4)
        loft('brow_'+side,[((s*.42,1.19,.63),.04,.07),((s*.67,1.37,.72),.10,.085),((s*.84,1.51,.70),.08,.075),((s*.77,1.76,.59),.045,.045),((s*.59,1.89,.37),0,0)],lambda i,t:'gold' if cos(t)>.5 else 'jade',12)
        # Three shallow gill covers following the ventrolateral body.
        for j in range(3):
            y=.58-j*.28; x=.64+j*.035
            loft('gill_'+side+str(j),[((s*x,y,-.22),.035,.05),((s*(x+.15),y-.10,-.24),.052,.08),((s*(x+.30),y-.22,-.19),.04,.065),((s*(x+.40),y-.33,-.13),0,0)],'deep',10,steps=1)
        # Broad signature crown frills nestled along the dorsal head.
        m.blade('crown_'+side,[((s*.12,.96,.62),.075,.13),((s*.25,.69,.85),.095,.23),((s*.37,.30,1.06),.083,.27),((s*.50,-.04,1.13),.05,.17),((s*.58,-.27,1.08),0,0)],lambda i,t:'corallight' if i==3 else 'gold' if cos(t)>.55 else 'coral' if cos(t)>-.1 else 'teal',16)
    # Mouth rim and narrow shadow underneath the snout.
    loft('mouth',[((0,1.24,-.20),.065,.34),((0,1.59,-.17),.072,.42),((0,1.79,-.095),.04,.34),((0,1.91,-.035),0,0)],'shadow',20,fixed_axis=(0,1,0))
    loft('lower_lip',[((0,1.29,-.25),.075,.29),((0,1.61,-.24),.078,.36),((0,1.80,-.15),.035,.30),((0,1.91,-.07),0,0)],'pale',20,fixed_axis=(0,1,0))
    # Long dorsal sail with alternating silhouette notches, thickness near root.
    m.blade('dorsal_sail',[((0,.71,.70),.10,.22),((0,.34,.94),.14,.30),((0,-.12,1.16),.12,.35),((0,-.62,1.18),.09,.33),((0,-1.05,1.03),.06,.24),((0,-1.50,.62),0,0)],lambda i,t:'corallight' if cos(t)>.5 else 'coral' if cos(t)>-.5 else 'gold',18,reference=(1,0,0))
    # Tail fin: forked silhouette using two mirrored swept blades, following the curved tail.
    for s,side in ((-1,'L'),(1,'R')):
        m.blade('tail_fluke_'+side,[((1.55,-4.55,.31),.08,.14),((1.81+s*.15,-4.69,.40),.09,.23),((2.05+s*.38,-4.79,.45+s*.18),.075,.23),((2.18+s*.63,-4.96,.49+s*.39),.045,.15),((2.23+s*.83,-5.14,.52+s*.56),0,0)],lambda i,t:'ivory' if i==3 else 'seafoam' if cos(t)>.3 else 'teal',14)
    return m

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);build().write(p.parse_args().output)
