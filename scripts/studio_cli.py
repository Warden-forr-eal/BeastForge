"""Generate the same preset meshes as the add-on without installing Blender."""
import argparse, json
from pathlib import Path
from studio_core import Settings, PRESETS, PALETTES, build, validate_mesh


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('preset',choices=PRESETS);p.add_argument('output',type=Path)
    p.add_argument('--palette',choices=PALETTES,default='original')
    for key in ('width','length','height','head-width','span'):
        p.add_argument('--'+key,type=float,default=1.)
    a=p.parse_args();s=Settings(preset=a.preset,palette=a.palette,width=a.width,length=a.length,height=a.height,head_width=a.head_width,span=a.span)
    m=build(s);report,_=validate_mesh(m)
    if report['errors']:p.error(str(report['errors']))
    m.write(a.output);print(json.dumps(report,indent=2))

if __name__=='__main__':main()
