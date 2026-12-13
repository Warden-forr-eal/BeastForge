"""Dependency-free preset authoring shared by the CLI and the Blender add-on.
All dimensions use the original BeastForge convention: +Z up, +Y forward.
"""
from dataclasses import dataclass, asdict
from math import isfinite
from collections import Counter, defaultdict
from colorsys import rgb_to_hsv, hsv_to_rgb
from geometry import cross, sub, dot
import moonmantle_v03, tideveil_v04, vesperhart

PRESETS = {
    'moonmantle': ('Moonmantle', moonmantle_v03.build, 'shell'),
    'tideveil': ('Tideveil', tideveil_v04.build, 'marine'),
    'vesperhart': ('Vesperhart', vesperhart.build, 'fur'),
}
PALETTES = {'original': None, 'frost': .54, 'ember': .045, 'forest': .32}

@dataclass(frozen=True)
class Settings:
    preset: str = 'moonmantle'
    width: float = 1.0
    length: float = 1.0
    height: float = 1.0
    head_width: float = 1.0
    span: float = 1.0
    palette: str = 'original'
    grain: float = .65
    roughness: float = .5
    metallic: float = .65
    smooth: bool = True

    def validate(self):
        if self.preset not in PRESETS or self.palette not in PALETTES:
            raise ValueError('Unknown preset or palette')
        for key in ('width','length','height','head_width','span'):
            value=getattr(self,key)
            if not isinstance(value,(int,float)) or not isfinite(value) or not .75 <= value <= 1.25:
                raise ValueError(f'{key} must be in [0.75, 1.25]')
        for key in ('grain','roughness','metallic'):
            value=getattr(self,key)
            if not isinstance(value,(int,float)) or not isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f'{key} must be in [0, 1]')
        if not isinstance(self.smooth,bool): raise ValueError('smooth must be boolean')
        return self

    def to_dict(self): return asdict(self)


def ramp(x,a,b):
    t=max(0.0,min(1.0,(x-a)/(b-a)))
    return t*t*(3-2*t)


def material_role(name, profile):
    n=name.lower()
    if n in ('eye','iris','pupil','glint','white','gem','glow','moonstone','nose','socket','mouth') or n.startswith(('eye_','pupil_')): return 'gloss'
    if any(s in n for s in ('gold','gilt','brass','trim','metal')): return 'metal'
    if any(s in n for s in ('ivory','cream','horn','bone')): return 'horn'
    return profile


def palette_color(rgb, name, settings, profile):
    target=PALETTES[settings.palette]
    if target is None: return tuple(rgb)
    h,s,v=rgb_to_hsv(*rgb)
    role=material_role(name,profile)
    if role in ('metal','horn','gloss') or s<.09: return tuple(rgb)
    # Retain each swatch's relative brightness and saturation; keep modest hue variation.
    offset=((h-.53+.5)%1)-.5
    return hsv_to_rgb((target+.24*offset)%1,min(1,s*.95+.04),v)


def build(settings=Settings()):
    settings.validate()
    _,factory,profile=PRESETS[settings.preset]
    mesh=factory()
    mins=[min(p[k] for p in mesh.vertices) for k in range(3)]
    maxs=[max(p[k] for p in mesh.vertices) for k in range(3)]
    max_x=max(abs(mins[0]),abs(maxs[0]),1e-9)
    dy=max(maxs[1]-mins[1],1e-9)
    # Global, continuous deformation keeps coincident anatomical attachments together.
    # Front region and lateral region overlap gradually instead of moving isolated shells.
    vertices=[]
    for x,y,z in mesh.vertices:
        front=ramp((y-mins[1])/dy,.57,.90)
        lateral=ramp(abs(x)/max_x,.20,.86)
        sx=settings.width*(1+(settings.head_width-1)*front)*(1+(settings.span-1)*lateral)
        vertices.append((x*sx,y*settings.length,(z-mins[2])*settings.height))
    mesh.vertices=vertices
    mesh.materials={n:palette_color(c,n,settings,profile) for n,c in mesh.materials.items()}
    return mesh


def validate_mesh(mesh):
    """Check indexing, finite positions, degeneracy and paired oriented edges.
    Does not establish absence of intersections or animation readiness.
    """
    edges=Counter(); oriented=Counter(); groups=defaultdict(set); errors=[]
    for i,p in enumerate(mesh.vertices):
        if len(p)!=3 or not all(isfinite(v) for v in p): errors.append(f'Invalid vertex {i+1}')
    if not mesh.vertices or not mesh.faces: errors.append('Empty mesh')
    for i,(a,b,c,g,m) in enumerate(mesh.faces):
        if min(a,b,c)<1 or max(a,b,c)>len(mesh.vertices) or len({a,b,c})!=3:
            errors.append(f'Invalid face {i+1}');continue
        if m not in mesh.materials: errors.append(f'Unknown material {m}')
        p,q,r=(mesh.vertices[j-1] for j in (a,b,c))
        n=cross(sub(q,p),sub(r,p))
        if dot(n,n)<1e-20: errors.append(f'Degenerate face {i+1}')
        groups[g].update((a-1,b-1,c-1))
        for u,v in ((a,b),(b,c),(c,a)):
            edges[tuple(sorted((u,v)))]+=1;oriented[(u,v)]+=1
    boundary=sum(n==1 for n in edges.values())
    nonmanifold=sum(n>2 for n in edges.values())
    inconsistent=sum(n==2 and oriented[e]!=1 for e,n in edges.items())
    if boundary:errors.append(f'{boundary} boundary edges')
    if nonmanifold:errors.append(f'{nonmanifold} nonmanifold edges')
    if inconsistent:errors.append(f'{inconsistent} inconsistently oriented edges')
    return {'vertices':len(mesh.vertices),'triangles':len(mesh.faces),'groups':len(groups),'materials':len(mesh.materials),'boundary_edges':boundary,'nonmanifold_edges':nonmanifold,'inconsistent_edges':inconsistent,'errors':errors},groups
