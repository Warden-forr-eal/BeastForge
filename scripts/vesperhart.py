"""Original Vesperhart frost-stag preset; standalone repeatable build."""
from math import sin,cos,pi
from organic import Organic

def build():
    m=Organic()
    colors={'night':'182b43','deep':'263e58','hide':'3e6077','light':'66899b','ice':'aacbd0','ivory':'e8e0c6','gold':'af8650','gilt':'e2c18a','dark':'111c2e','eye':'81e9d7','white':'f5fff4','violet':'584f7a','lavender':'9a93c4','nose':'202a3d'}
    for n,h in colors.items():m.material(n,tuple(int(h[i:i+2],16)/255 for i in (0,2,4)))
    def L(n,rows,c,s=16,st=2,**kw):m.curve_loft(n,rows,c,s,st,**kw)
    def B(n,rows,c,s=10,ref=(0,0,1)):m.blade(n,rows,c,s,reference=ref)
    def E(n,p,axis,r,c,s=16,ri=6):m.lens(n,p,axis,r,c,s,ri)
    def hide(i,t):return 'light' if cos(t)>.65 else 'hide' if cos(t)>-.25 else 'deep' if cos(t)>-.7 else 'ice'
    def plate(i,t):return 'ice' if cos(t)>.4 else 'light' if cos(t)>-.4 else 'deep'
    def antler(i,t):return 'gilt' if i==0 else 'ivory' if i>=2 or cos(t)>.15 else 'gold'
    # Body is elongated and deep at the shoulder, raised rump, narrower belly.
    L('body',[((0,-2.25,2.14),0,0),((0,-1.94,2.16),.55,.48),((0,-1.38,2.22),.76,.65),((0,-.60,2.26),.65,.50),((0,.18,2.30),.77,.59),((0,.85,2.44),.89,.68),((0,1.18,2.52),.65,.54),((0,1.42,2.61),.25,.27)],hide,24,fixed_axis=(0,1,0))
    L('neck',[((0,.65,2.45),.67,.57),((0,1.0,2.80),.66,.53),((0,1.30,3.18),.51,.43),((0,1.53,3.52),.43,.37),((0,1.72,3.87),.35,.32),((0,1.83,4.07),.25,.26)],hide,24,reference=(0,1,0))
    # Thick sculpted chest ruff, separate sweeping locks.
    L('chest',[((0,1.16,2.01),0,0),((0,1.40,2.38),.40,.42),((0,1.43,2.83),.56,.54),((0,1.57,3.22),.44,.40),((0,1.73,3.55),.27,.26)],lambda i,t:'ice' if cos(t)>.0 else 'light',18,reference=(0,1,0))
    for s in [-1,1]:
     side='L' if s<0 else 'R'
     # Front and rear leg profiles differ; digitigrade hock and planted split hooves.
     for kind,rows in [('front',[((s*.47,.83,2.55),.34,.36),((s*.58,.90,2.02),.37,.28),((s*.59,.82,1.47),.23,.20),((s*.60,1.00,1.10),.15,.15),((s*.60,.93,.55),.125,.12),((s*.62,1.05,.22),.16,.16)]),('rear',[((s*.48,-1.47,2.43),.43,.40),((s*.65,-1.38,1.98),.40,.30),((s*.66,-.94,1.52),.25,.21),((s*.68,-1.55,.94),.17,.16),((s*.69,-1.52,.54),.13,.12),((s*.70,-1.35,.23),.17,.15)])]:
      L(kind+side,rows,lambda i,t:'light' if i<2 and cos(t)>.4 else 'hide' if i<3 else 'deep' if i==3 else 'night',18,reference=(0,1,0))
      p=rows[-1][0]
      for j in [-1,1]:
       L('hoof'+kind+side+str(j),[((p[0]+j*.085,p[1]-.12,.14),.115,.095),((p[0]+j*.086,p[1]+.05,.14),.14,.105),((p[0]+j*.095,p[1]+.23,.13),.12,.10)],'dark',10,st=1,fixed_axis=(0,1,0))
      # Angular upper limb plates follow musculature; thin ivory rim.
      a,b=rows[1][0],rows[2][0]
      B('shin_armor'+kind+side,[((s*(abs(a[0])+.15),a[1]+.11,a[2]+.13),.06,.13),((s*(abs(a[0])+.22),a[1]+.11,a[2]-.04),.11,.22),((s*(abs(b[0])+.13),b[1]+.10,b[2]+.05),.07,.14),((s*(abs(b[0])+.04),b[1]+.12,b[2]-.29),0,0)],plate,12,ref=(1,0,0))
     # Layered shoulder mantle, curved swept plates. Deliberate shape hierarchy.
     for j in range(5):
      y=1.50-j*.31; z=3.39-j*.13; w=.23+j*.014
      B('mane_'+side+str(j),[((s*.18,y+.03,z+.08),.08,w*.65),((s*.43,y-.02,z+.08),.12,w),((s*.70,y-.18,z-.04),.14,w*1.1),((s*.92,y-.43,z-.29),.085,w*.83),((s*1.08,y-.64,z-.49),0,0)],lambda i,t:'ivory' if i>=3 else 'ice' if cos(t)>.15 else 'light',14)
     for j in range(3):
      y=.81-j*.37
      B('shoulder_'+side+str(j),[((s*.34,y,3.11),.06,.16),((s*.62,y-.01,3.05),.13,.27),((s*.88,y-.21,2.86),.12,.25),((s*1.02,y-.43,2.56),.06,.13),((s*.94,y-.66,2.36),0,0)],lambda i,t:'gilt' if i>=3 else 'ice' if cos(t)>.35 else 'deep',14)
     # cheek feathers, ears and long expressive muzzle.
     B('ear_'+side,[((s*.25,1.79,4.18),.10,.14),((s*.43,1.65,4.42),.12,.22),((s*.67,1.50,4.55),.08,.15),((s*.85,1.38,4.66),0,0)],lambda i,t:'violet' if cos(t)<-.15 else 'ice',14)
     for j in range(3):
      B('cheek_'+side+str(j),[((s*.32,2.05-j*.14,3.94+j*.055),.07,.13),((s*.46,1.94-j*.14,3.93+j*.06),.09,.15),((s*.59,1.73-j*.14,3.85+j*.06),.07,.13),((s*.68,1.52-j*.14,3.80+j*.06),0,0)],plate,12)
     # High crown with two branching swept main beams, not a pile of cones.
     beam=[((s*.26,1.77,4.23),.15,.14),((s*.43,1.67,4.52),.15,.13),((s*.68,1.42,4.83),.12,.11),((s*.97,1.17,5.13),.105,.09),((s*1.20,.87,5.36),.08,.072),((s*1.40,.47,5.50),.052,.055),((s*1.43,.16,5.69),0,0)]
     L('crown_'+side,beam,antler,16)
     for j,(p,delta) in enumerate([(beam[2][0],(.02,.28,.65)),(beam[3][0],(.25,.12,.65)),(beam[4][0],(.33,-.16,.48))]):
      x,y,z=p;dx,dy,dz=delta
      L('tine_'+side+str(j),[(p,.095,.085),((x+s*dx*.36,y+dy*.2,z+dz*.35),.08,.07),((x+s*dx*.78,y+dy*.65,z+dz*.77),.046,.048),((x+s*dx,y+dy,z+dz),0,0)],antler,12)
     # Tail plume: flowing layered locks, anchored at rump.
     for j in range(3):
      B('tail_plume_'+side+str(j),[((s*.08,-1.97,2.43-j*.11),.10,.15),((s*.25,-2.43,2.42-j*.14),.12,.24),((s*.27,-2.94,2.13-j*.13),.12,.22),((s*.19,-3.34,1.81-j*.10),.08,.13),((s*.12,-3.57,1.57-j*.07),0,0)],plate,12)
    # Skull and tapering snout; frontal forehead, contrasting nose and separate jaw.
    L('skull',[((0,1.45,3.96),.24,.28),((0,1.73,4.05),.41,.41),((0,2.03,4.02),.43,.43),((0,2.26,3.94),.34,.34),((0,2.52,3.82),.22,.27),((0,2.75,3.73),.15,.22),((0,2.88,3.73),.09,.15)],lambda i,t:'light' if cos(t)>.58 else 'hide' if cos(t)>-.1 else 'ice' if cos(t)<-.65 else 'deep',24,fixed_axis=(0,1,0))
    L('jaw',[((0,1.88,3.73),.14,.30),((0,2.16,3.66),.13,.29),((0,2.50,3.60),.105,.22),((0,2.76,3.61),.06,.14),((0,2.86,3.67),0,0)],'ice',18,fixed_axis=(0,1,0))
    E('nose',(0,2.86,3.77),((0,1,0),(0,0,1)),(.10,.115,.18),'nose',18,6)
    for s in [-1,1]:
     side='L' if s<0 else 'R';normal=(s*.82,.56,.10)
     E('socket_'+side,(s*.33,2.15,4.045),(normal,(0,0,1)),(.09,.165,.20),'dark',18,6)
     E('eye_'+side,(s*.375,2.18,4.05),(normal,(0,0,1)),(.057,.103,.147),'eye',18,6)
     E('pupil_'+side,(s*.416,2.21,4.052),(normal,(0,0,1)),(.017,.086,.040),'dark',12,5)
     E('glint_'+side,(s*.429,2.22,4.09),(normal,(0,0,1)),(.012,.019,.018),'white',10,4)
     L('brow_'+side,[((s*.19,1.99,4.29),.06,.08),((s*.32,2.09,4.24),.09,.11),((s*.42,2.22,4.17),.08,.085),((s*.32,2.40,4.05),0,0)],plate,14)
    # Crest gem is an intentional accent, not random spikes.
    E('crest_setting',(0,2.14,4.36),((0,.6,.8),(1,0,0)),(.06,.15,.19),'gold',14,5)
    E('crest_jewel',(0,2.18,4.41),((0,.6,.8),(1,0,0)),(.06,.09,.13),'eye',14,5)
    # Tail core and ridge plates down spine.
    L('tail_core',[((0,-1.84,2.32),.28,.30),((0,-2.22,2.40),.30,.31),((0,-2.68,2.29),.28,.29),((0,-3.16,1.98),.19,.21),((0,-3.60,1.59),0,0)],hide,18)
    for j in range(6):
     y=.15-j*.35;z=2.99-.06*j+.045*sin(j)
     B('dorsal_'+str(j),[((0,y+.15,z-.13),.13,.22),((0,y,z+.05),.15,.22),((0,y-.20,z+.16),.11,.15),((0,y-.43,z+.07),0,0)],plate,12)
    return m
