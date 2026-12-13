"""Package the standalone Blender add-on with vendored relative-import core."""
from pathlib import Path
import argparse, re, zipfile
ROOT=Path(__file__).resolve().parents[1]
MODULES=('geometry','sculpt','organic','surface','moonmantle_v03','tideveil_v04','vesperhart','studio_core')

def package(output):
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT/'blender_addon/beastforge_studio/__init__.py','beastforge_studio/__init__.py')
        z.write(ROOT/'LICENSE','beastforge_studio/LICENSE')
        z.writestr('beastforge_studio/core/__init__.py','')
        for name in MODULES:
            source=(ROOT/'scripts'/f'{name}.py').read_text()
            for module in MODULES:
                source=re.sub(r'^from '+module+r' import ', 'from .'+module+' import ',source,flags=re.M)
            source=source.replace('import moonmantle_v03, tideveil_v04, vesperhart','from . import moonmantle_v03, tideveil_v04, vesperhart')
            z.writestr(f'beastforge_studio/core/{name}.py',source)
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args();print(package(a.output))
