"""Art-directed feather fan built from named arm/wrist/tip landmarks.
A geometric avian-inspired wing, not a flight model or a true feather skeleton.
"""
from dataclasses import dataclass
from math import isfinite,sin,pi
from geometry import add,sub,mul,unit
from surface import Surface
@dataclass(frozen=True)
class FeatherWing:
    shoulder:tuple
    elbow:tuple
    wrist:tuple
    tip:tuple
    primary_count:int=8
    secondary_count:int=7
    spread:float=.85
    def validate(self):
        p=(self.shoulder,self.elbow,self.wrist,self.tip)
        if any(len(v)!=3 or not all(isfinite(x) for x in v) for v in p) or not all(a[0]<b[0] for a,b in zip(p,p[1:])):raise ValueError('Expected increasing positive-X landmarks')
        if not 4<=self.primary_count<=16 or not 3<=self.secondary_count<=16 or not .35<=self.spread<=1.25:raise ValueError('Invalid feather fan parameters')
    def emit(self,m,side=1,feathers=True):
        self.validate()
        if side not in (-1,1):raise ValueError('Invalid side')
        def mirror(p):return (side*p[0],p[1],p[2])
        tag='L' if side<0 else 'R'
        points=(self.shoulder,self.elbow,self.wrist,self.tip)
        m.foil('wing_'+tag,[(*mirror(p),c,h,k,t) for p,c,h,k,t in zip(points,(.78,.91,.65,0),(.25,.18,.10,0),(.03,.07,.04,0),(0,.05,.06,0))],'wing',24)
        if not feathers:return
        # Two overlapping rows, each rooted along the arm, then fanned backward.
        for label,start,end,count in [('secondary',self.elbow,self.wrist,self.secondary_count),('primary',self.wrist,self.tip,self.primary_count)]:
            for i in range(count):
                t=(i+.25)/count;root=add(start,mul(sub(end,start),t));root=add(root,(0,-.06,.025))
                length=(.98+.28*sin(pi*t)) if label=='secondary' else (1.2+.50*sin(pi*t*.8))*(1-.35*t)
                dx=(.05+.21*t) if label=='secondary' else (.17+.67*t)
                dy=-length*self.spread*(1-.34*t if label=='primary' else 1)
                delta=(dx,dy,-.08-.12*t)
                width=(.14+.035*sin(pi*t))*(1-.38*t if label=='primary' else 1)
                pts=[(0,.04,.038),(.21,width,.036),(.57,width*.93,.026),(.86,width*.53,.016),(1,0,0)]
                rows=[(mirror(add(root,mul(delta,u))),h,w) for u,w,h in pts]
                m.loft(f'{label}_{tag}_{i}',rows,'flight_dark' if i%3==0 else 'flight',12,reference=(0,0,1))
                # Shorter covert rooted near the leading edge, hiding feather bases.
                rows=[(mirror(add(root,mul(delta,u))),h,w) for u,w,h in [(0,.05,.03),(.13,width*.88,.046),(.34,width*.55,.028),(.47,0,0)]]
                m.loft(f'covert_{tag}_{label}_{i}',rows,'covert',10,reference=(0,0,1))

def wing_study(feathers=True):
    m=Surface()
    for k,c in {'wing':(.34,.40,.48),'flight':(.32,.47,.63),'flight_dark':(.23,.34,.50),'covert':(.59,.68,.76),'body':(.42,.47,.55)}.items():m.material(k,c)
    m.curve_loft('body',[((0,-1.05,0),.10,.13),((0,-.52,.06),.41,.42),((0,.12,.12),.51,.55),((0,.65,.23),.28,.31),((0,.94,.44),.22,.23),((0,1.22,.44),.05,.08)],'body',24,4)
    w=FeatherWing((.22,.15,.22),(1.00,.24,.29),(1.86,.09,.34),(3.09,-.37,.37))
    for s in (-1,1):w.emit(m,s,feathers)
    return m
