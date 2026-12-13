"""Reedglider v2: hand-authored ring anatomy, sector colors, recessed almond eyes."""
from math import cos,sin,pi
from pathlib import Path
import argparse,json
from sculpt import Sculpt

def build():
    m=Sculpt()
    palette={'deep':(.055,.14,.15),'hide':(.12,.33,.32),'jade':(.18,.46,.40),'ridge':(.28,.58,.48),'belly':(.48,.62,.49),'belly_dark':(.28,.43,.35),'armor':(.09,.25,.25),'armor_edge':(.34,.62,.50),'ivory':(.87,.80,.54),'horn_base':(.44,.46,.30),'horn_mid':(.67,.62,.40),'copper':(.65,.31,.16),'copper_tip':(.91,.58,.26),'socket':(.047,.09,.09),'iris':(.94,.65,.20),'pupil':(.035,.055,.052),'glint':(.98,.96,.82),'mouth':(.09,.14,.12)}
    for k,v in palette.items():m.material(k,v)
    def skin(i,t):
        c=cos(t)
        return 'ridge' if c>.82 else 'jade' if c>.25 else 'hide' if c>-.42 else 'belly_dark' if c>-.8 else 'belly'
    def L(n,r,mat=skin,s=20,ref=(0,0,1),axis=None,profile=None):m.loft(n,r,mat,s,reference=ref,fixed_axis=axis,profile=profile)
    def lens(n,c,axes,rad,mat,s=16,r=6):m.lens(n,c,axes,rad,mat,s,r)
    def blade(n,r,mat,s=10,ref=(0,0,1)):m.blade(n,r,mat,s,reference=ref)
    # Fixed cross-sections preserve independent belly, shoulder and haunch profiles.
    L('body',[((0,-1.30,1.79),.17,.21),((0,-1.13,1.73),.49,.54),((0,-.80,1.77),.68,.70),((0,-.38,1.82),.64,.64),((0,.08,1.89),.69,.67),((0,.49,1.96),.79,.69),((0,.78,2.12),.59,.49),((0,1.00,2.25),.34,.32)],s=24,axis=(0,1,0),profile=lambda i,t:1+.055*cos(4*t))
    L('neck',[((0,.53,2.00),.46,.45),((0,.79,2.22),.51,.48),((0,1.04,2.55),.51,.46),((0,1.27,2.62),.44,.40)],s=20)
    # Head: distinct forehead, zygomatic arch, snout bridge, muzzle.
    L('skull',[((0,.71,2.63),.17,.25),((0,.91,2.72),.48,.52),((0,1.18,2.75),.60,.69),((0,1.48,2.68),.48,.65),((0,1.78,2.56),.34,.47),((0,2.02,2.51),.26,.38),((0,2.17,2.48),.17,.26),((0,2.24,2.47),0,0)],lambda i,t:'ridge' if cos(t)>.48 else 'jade' if cos(t)>-.28 else 'hide' if cos(t)>-.75 else 'belly_dark',24,axis=(0,1,0),profile=lambda i,t:1+.07*cos(4*t))
    L('jaw',[((0,1.03,2.37),.15,.36),((0,1.42,2.24),.16,.48),((0,1.83,2.20),.11,.38),((0,2.12,2.33),.08,.25),((0,2.22,2.41),0,0)],lambda i,t:'mouth' if cos(t)>.55 else 'belly' if cos(t)<-.25 else 'belly_dark',18,axis=(0,1,0))
    # Tail is a flowing reed frond rather than another horn.
    L('tail',[((0,-1.10,1.76),.35,.38),((.02,-1.56,1.60),.28,.29),((.14,-2.0,1.46),.20,.22),((.32,-2.46,1.50),.16,.15),((.56,-2.89,1.69),.095,.09),((.81,-3.25,1.98),0,0)],s=16)
    blade('tail_frond',[((.16,-2.07,1.49),.07,.055),((.29,-2.39,1.59),.24,.062),((.43,-2.68,1.73),.33,.065),((.63,-3.00,1.99),.23,.045),((.86,-3.43,2.26),0,0)],lambda i,t:'copper_tip' if i==3 else 'copper' if i==2 and cos(t)>.4 else 'armor_edge' if cos(t)>.35 else 'jade',12)
    for s,side in [(-1,'L'),(1,'R')]:
        # Front and hind limbs are independent anatomical designs, not mirrored copies of one tube.
        for label,rows,foot in [('fore',[((s*.44,.54,2.05),.35,.47),((s*.62,.49,1.76),.36,.39),((s*.73,.36,1.31),.23,.24),((s*.73,.49,1.02),.17,.21),((s*.70,.61,.68),.15,.18),((s*.73,.66,.33),.19,.22)],(s*.73,.78,.22)),('hind',[((s*.44,-.82,1.91),.43,.48),((s*.65,-.75,1.65),.38,.43),((s*.78,-.46,1.21),.27,.30),((s*.76,-.90,.80),.17,.19),((s*.75,-.94,.51),.15,.17),((s*.76,-.72,.29),.19,.20)],(s*.76,-.58,.22))]:
            L(label+'_'+side,rows,lambda i,t:'armor' if i==4 else 'jade' if cos(t)*s>.5 else 'hide' if i<4 else 'deep',18,ref=(1,0,0))
            x,y,z=foot
            L(label+'_paw_'+side,[((x,y-.25,z),.12,.15),((x,y-.09,z),.18,.25),((x,y+.11,z),.19,.28),((x,y+.28,z-.03),.13,.23)],lambda i,t:'armor_edge' if cos(t)>.5 else 'hide',16,axis=(0,1,0))
            for k in (-1,0,1):
                tx=x+k*.158;ty=y+.21-.035*abs(k)
                L(label+'_toe_'+side,[((tx,ty-.09,.18),.11,.105),((tx,ty+.10,.15),.10,.09),((tx,ty+.24,.11),.06,.06),((tx,ty+.30,.09),0,0)],lambda i,t:'ivory' if i>=1 else 'horn_base',10,axis=(0,1,0))
            blade(label+'_ankle_plate_'+side,[((x+s*.08,y-.13,.65),.12,.12),((x+s*.18,y-.15,.48),.16,.10),((x+s*.22,y-.21,.33),0,0)],'armor_edge',10)
        # Eye layers hug skull. Almond profile with lids at upper/lower edges.
        long=(s*.28,.96,0); out=(s*.96,-.28,0)
        lens('socket_'+side,(s*.565,1.48,2.78),(long,(0,0,1)),(.285,.205,.12),'socket',20,8)
        lens('iris_'+side,(s*.653,1.50,2.78),(long,(0,0,1)),(.163,.135,.055),'iris',20,8)
        lens('pupil_'+side,(s*.701,1.493,2.78),((0,0,1),long),(.091,.033,.017),'pupil',14,6)
        lens('glint_'+side,(s*.720,1.52,2.83),((0,0,1),long),(.033,.025,.013),'glint',10,5)
        L('brow_'+side,[((s*.43,1.13,2.88),.085,.08),((s*.62,1.28,2.99),.12,.11),((s*.67,1.53,2.94),.105,.095),((s*.48,1.77,2.78),.055,.06)],'armor_edge',12)
        L('lower_lid_'+side,[((s*.44,1.28,2.65),.05,.07),((s*.63,1.47,2.60),.07,.08),((s*.56,1.68,2.64),.06,.06),((s*.42,1.77,2.67),0,0)],'jade',12)
        lens('nostril_'+side,(s*.29,2.05,2.61),((s*.24,.95,.15),(0,0,1)),(.074,.037,.025),'socket',12,5)
        # Curved horns with nested growth collars, head fins sweep backward.
        L('horn_'+side,[((s*.34,1.02,3.08),.19,.19),((s*.48,.83,3.26),.17,.16),((s*.63,.53,3.43),.125,.12),((s*.73,.22,3.51),.085,.075),((s*.78,-.02,3.48),.04,.035),((s*.79,-.14,3.43),0,0)],lambda i,t:['armor','horn_base','horn_mid','ivory','ivory'][i],14)
        for j,(y,z,w) in enumerate([(1.25,2.51,.21),(1.03,2.66,.26),(.85,2.80,.19)]):
            blade('cheek_plate_'+side,[((s*.43,y+.08,z),.10,.12),((s*.69,y-.13,z+.06),w,.12),((s*(.91+.06*(j==1)),y-.44,z+.16),0,0)],lambda i,t:'armor_edge' if cos(t)>.1 else 'armor',12)
        blade('ear_frond_'+side,[((s*.43,.92,2.85),.13,.12),((s*.72,.65,2.99),.22,.075),((s*.96,.36,3.10),.24,.065),((s*1.12,.14,3.12),.12,.035),((s*1.20,-.06,3.07),0,0)],lambda i,t:'copper_tip' if i==3 else 'jade' if cos(t)>.3 else 'copper',12)
        for j,(y,z) in enumerate([(.53,2.51),(.06,2.44),(-.40,2.39),(-.78,2.34)]):
            blade('flank_scutes_'+side,[((s*.36,y+.16,z-.06),.09,.10),((s*.57,y,z),.16,.12),((s*.65,y-.27,z+.10),0,0)],lambda i,t:'armor_edge' if cos(t)>.45 else 'armor',10)
    # Crest: varied low broad overlapping fronds, not repeated cones.
    for i,(y,z,h,w) in enumerate([(.55,2.64,.46,.23),(.19,2.60,.56,.24),(-.20,2.48,.47,.22),(-.60,2.44,.33,.18),(-.97,2.30,.22,.14)]):
        blade('dorsal_fronds',[((0,y+.18,z-.07),.10,w),((0,y-.04,z+.12),.17,w*.78),((0,y-.28,z+h*.78),.10,w*.37),((0,y-.43,z+h),0,0)],lambda band,t:'copper_tip' if band==2 else 'copper' if cos(t)>.35 else 'armor_edge',12,ref=(0,1,0))
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();m=build();meta=a.output.with_suffix('.json');
    if meta.exists():raise FileExistsError(meta)
    m.write(a.output);meta.write_text(json.dumps({'species':'Reedglider v2','axis':'+Z up, +Y forward','units':'arbitrary','pose':'neutral','rigged':False,'uvs':False,'limitations':['Closed overlapping shells; not unioned','Unverified Blender and engine import','No rigging or animations','Artistic acceptance pending']},indent=2)+'\n');print(len(m.vertices),len(m.faces))
if __name__=='__main__':main()
