"""Generate an original stylized reed-dwelling fantasy creature demonstrator."""
import argparse, json
from pathlib import Path
from geometry import Mesh

def build():
    m=Mesh()
    for name,rgb in {'hide':(.18,.36,.31),'belly':(.64,.73,.49),'dark':(.07,.14,.15),'plate':(.32,.53,.39),'cream':(.94,.85,.60),'gold':(.95,.54,.18),'pupil':(.035,.035,.045),'highlight':(.98,.98,.95),'fin':(.75,.31,.18)}.items(): m.material(name,rgb)
    m.sweep('body',[((0,-1.3,1.65),.35,.38),((0,-.95,1.67),.63,.67),((0,-.15,1.72),.77,.81),((0,.55,1.88),.69,.64),((0,.86,2.02),.39,.42)],['hide','hide','hide','plate'],20)
    m.sweep('head',[((0,.45,2.10),.36,.34),((0,.82,2.44),.59,.64),((0,1.29,2.43),.67,.71),((0,1.76,2.28),.44,.52),((0,2.03,2.20),.29,.33)],['hide','hide','plate','plate'],20)
    m.sweep('jaw',[((0,.99,1.98),.16,.43),((0,1.55,1.94),.19,.46),((0,2.02,2.03),.10,.29)],'belly',16)
    m.sweep('tail',[((0,-1.12,1.64),.31,.32),((.12,-1.66,1.41),.26,.28),((.25,-2.21,1.35),.20,.21),((.47,-2.78,1.64),.12,.14),((.75,-3.10,1.97),.025,.04)],['hide','hide','plate','fin'],14)
    for s,side in [(-1,'L'),(1,'R')]:
        for y,label in [(.48,'front'),(-.82,'rear')]:
            x=s*(.54 if label=='front' else .57)
            m.sweep(f'{label}_{side}',[((x,y,1.81),.28,.29),((x*1.27,y-.12,1.23),.29,.25),((x*1.23,y+.02,.64),.17,.19),((x*1.18,y+.19,.22),.20,.24)],['hide','hide','dark'],14)
            m.oval(f'foot_{label}_{side}',(x*1.18,y+.30,.20),(.28,.39,.21),'plate',12,7)
            for k in [-1,0,1]: m.oval(f'toe_{label}_{side}',(x*1.18+k*.145,y+.54,.14),(.085,.16,.10),'cream',10,5)
        m.oval(f'eye_socket_{side}',(s*.54,1.39,2.61),(.19,.30,.25),'dark',16,9)
        m.oval(f'eye_{side}',(s*.63,1.45,2.64),(.13,.22,.17),'gold',16,9)
        m.oval(f'pupil_{side}',(s*.74,1.51,2.65),(.035,.10,.12),'pupil',12,7)
        m.oval(f'eye_glint_{side}',(s*.77,1.54,2.71),(.018,.035,.03),'highlight',10,5)
        m.sweep(f'brow_{side}',[((s*.36,1.02,2.91),.10,.13),((s*.57,1.36,2.87),.13,.16),((s*.56,1.66,2.79),.065,.075)],'plate',12)
        m.sweep(f'crest_{side}',[((s*.32,.95,2.87),.19,.16),((s*.49,.63,3.15),.14,.12),((s*.66,.27,3.33),.07,.06),((s*.76,.05,3.31),.018,.018)],['plate','cream','cream'],12)
        m.sweep(f'cheek_fin_{side}',[((s*.47,1.00,2.35),.15,.16),((s*.77,.81,2.43),.12,.20),((s*.91,.54,2.57),.025,.10)],['plate','fin'],12)
    for i,y in enumerate([.45,.12,-.24,-.62,-.94]):
        z=2.46-.11*i
        m.sweep('dorsal_crest',[((0,y,z),.14,.20),((0,y-.13,z+.30-.025*i),.09,.13),((0,y-.27,z+.45-.035*i),.015,.025)],['plate','fin'],10)
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,required=True,help='New OBJ file'); a=p.parse_args()
    a.output=a.output.resolve(); meta=a.output.with_suffix('.json')
    if meta.exists(): raise FileExistsError('Choose a new output path')
    mesh=build(); mesh.write(a.output)
    meta.write_text(json.dumps({'species':'Reedglider','units':'arbitrary game units','up':'+Z','forward':'+Y','pose':'neutral','attachment_candidates':{'head':{'position':[0,.65,2.12],'orientation':'identity in model coordinates'},'tail':{'position':[0,-1.12,1.64],'orientation':'identity in model coordinates'}},'limitations':['Separate overlapping shells; not welded','No UVs, skeletal rig or animations','Attachment positions are provisional and not fit-tested','Not imported into a game engine']},indent=2)+'\n')
    print(f'Wrote {len(mesh.vertices)} vertices, {len(mesh.faces)} triangles to {a.output.name}')
if __name__=='__main__': main()
