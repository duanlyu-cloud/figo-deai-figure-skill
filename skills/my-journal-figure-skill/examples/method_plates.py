"""Four original method plates. All values come from algorithm_cases.py."""
from pathlib import Path
import sys
import tempfile
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/"scripts"), str(HERE)]
from journal_svg_kit import JournalCanvas, sub_element
from algorithm_cases import field, scene, control

INK, BLUE, TEAL, RED = "#162936", "#15569A", "#006F65", "#A5351A"
EDGE, PAPER, GRAY = "#668593", "#FFFFFF", "#DFE9EC"


class Plate(JournalCanvas):
    def __init__(self, height):
        super().__init__(height=height, venue="ieee_double")
        self._ids = 0

    def text(self, x, y, label, size=23, color=INK, anchor="middle"):
        self._ids += 1
        self.label(f"t{self._ids}", x, y, label, fs=size, color=color, anchor=anchor)

    def line(self, pts, color, width=2, dash=None, foreground=True):
        sub_element(self.layer_edges if foreground else self.layer_bg, "polyline",
                    points=" ".join(f"{x:.2f},{y:.2f}" for x,y in pts), stroke=color, stroke_width=width,
                    stroke_dasharray=dash or "none", fill="none", stroke_linejoin="round")

    def rect(self, x, y, w, h, fill, stroke="none", radius=0, dash=None):
        sub_element(self.layer_bg, "rect", x=x, y=y, width=w, height=h, fill=fill, stroke=stroke,
                    rx=radius, stroke_width=1.8, stroke_dasharray=dash or "none")

    def dot(self, x, y, r, fill, stroke=INK):
        sub_element(self.layer_edges, "circle", cx=x, cy=y, r=r, fill=fill, stroke=stroke, stroke_width=2.4)

    def arrow(self, points, color=INK, back=False):
        self.free_arrow(self.layer_edges, points, width=2.6, dash=(7,5) if back else None,
                        color=color, head_size=(12,9))


def terrain(z, expanded=None, shade=True):
    """RGB numerical plot of a synthetic field. Iso-lines at 0.1 and optional explored cells."""
    levels = [0,.17,.36,.57,.75,1]
    ramp = [[34,95,121],[69,151,164],[164,207,182],[232,223,161],[208,144,94],[124,70,76]]
    rgb = np.stack([np.interp(z,levels,c) for c in zip(*ramp)],axis=2)
    dy, dx = np.gradient(z)
    rgb *= np.clip(1+48*dx+26*dy,.68,1.21)[:,:,None]
    if shade:
        rgb[np.abs(z*10-np.round(z*10))<.033] *= .78
    if expanded is not None:
        mask = np.zeros((80,120),dtype=bool)
        for x,y in expanded:
            mask[y,x] = True
        shade = np.repeat(np.repeat(mask, z.shape[0]//80, axis=0),z.shape[1]//120,axis=1)
        rgb[~shade] = [236,238,235]
    return np.uint8(np.clip(rgb,0,255))


def build_scene():
    data = scene()
    c = Plate(718)
    # Lifetime extends through the gate-export copy step.
    c._plot_dir = tempfile.TemporaryDirectory(prefix="method-field-")
    folder = Path(c._plot_dir.name)
    u,v = np.meshgrid((np.arange(1080)+.5)/1080,(np.arange(720)+.5)/720)
    z = field(u,v)

    def plot(name, x, y, w, expanded=None):
        path = folder/(name+".png")
        Image.fromarray(terrain(z,expanded)).save(path)
        c.vignette(name,path,x,y,w=w,origin="simulation",source_ref="algorithm_cases.py#scene",
                   prompt="Dimensionless scalar field. A* visits projected onto the same grid.")
        return lambda node:(x+(node[0]+.5)*w/120, y+(node[1]+.5)*w/120)

    c.text(17,25,"{b:(a)  Synthetic terrain}",26,INK,"start")
    c.text(548,25,"{b:(b)  Expanded cells}",26,INK,"start")
    c.text(931,25,"{b:(c)  A* route}",26,INK,"start")
    c.text(1279,25,"120 × 80",21,EDGE,"end")
    plot("relief",17,58,456)
    c.macro_arrow(484,169,539,169)
    c.text(247,400,"{i:c} = 1 + 9{i:z}^{2}",30)
    c.text(17,400,"{i:z} = 0",21,TEAL,"start")
    c.text(472,400,"{i:z} = 1",21,RED,"end")
    # The same height ramp with no slope-dependent shading.
    for j in range(60):
        val = np.full((3,3),.001+j/59*.998)
        color = "#%02x%02x%02x" % tuple(terrain(val,shade=False)[1,1])
        c.rect(17+j*7.6,369,7.8,9,color)
    c.text(17,465,"{b:(d)  Accumulated cost}",25,INK,"start")
    c.text(470,465,"Grid units",20,EDGE,"end")
    for k in [0,100,200]:
        y = 649-k*.63
        c.line([(70,y),(463,y)],GRAY,1.6,foreground=False)
        c.text(55,y,str(k),19,INK,"end")
    c.line([(70,493),(70,649),(463,649)],INK,1.7)
    c.text(70,673,"0",20)
    c.text(266,673,"Path length",21)
    c.text(463,673,"150",20)
    cx,cy,r = data["disk"]
    c.rect(905,44,384,621,"none",EDGE,17,"8 6")
    for j,(name,col,tag) in enumerate([("before",BLUE,"Initial"),("after",RED,"Replanned")]):
        y = 60+j*337
        d = data[name]
        pos = plot("visited-"+name,548,y,311,d["expanded"])
        view = plot("route-"+name,923,y,348)
        c.macro_arrow(865,y+106,913,y+106,shaft_w=11,head_w=24)
        if j:
            for func,w in [(view,348),(pos,311)]:
                x0,y0=func((cx,cy))
                c.dot(x0,y0,r*w/120,"#FFDEBC",RED)
                for sign in [-1,1]:
                    c.line([(x0-8,y0-sign*8),(x0+8,y0+sign*8)],RED,3)
            c.line([view(p) for p in data["before"]["path"]],BLUE,2.8,"6 5")
        pts = [view(p) for p in d["path"]]
        c.line(pts,PAPER,8.1)
        c.line(pts,col,4.6)
        c.dot(*pts[0],6,PAPER,INK)
        c.dot(*pts[-1],6,INK,PAPER)
        c.text(703,y+233,f"{len(d['expanded']):,} cells",22,TEAL)
        c.text(1097,y+251,f"{{b:{tag}}}     {d['cost']:.1f}",24,col)
        ix,iy = np.array(d["path"]).T
        steps = np.hypot(np.diff(ix),np.diff(iy))
        cost = data["cost_grid"][iy,ix]
        acc = np.r_[0,np.cumsum(.5*(cost[:-1]+cost[1:])*steps)]
        dist = np.r_[0,np.cumsum(steps)]
        c.line(list(zip(70+dist*2.62,649-acc*.63)),col,3.6,"8 4" if j else None)
        c.line([(97,513+j*28),(137,513+j*28)],col,3,"8 4" if j else None)
        c.text(147,513+j*28,tag,20,col,"start")
    c.arrow([(703,315),(703,385)],RED)
    c.text(716,349,"New obstacle",21,RED,"start")
    c.arrow([(1097,332),(1097,382)],TEAL,True)
    c.text(1111,354,"Update",21,TEAL,"start")
    c.dot(608,691,6,PAPER,INK)
    c.text(626,691,"Start",21,INK,"start")
    c.dot(750,691,6,INK,INK)
    c.text(769,691,"Goal",21,INK,"start")
    c.dot(926,691,9,"#FFDEBC",RED)
    c.text(943,691,"Exclusion",21,RED,"start")
    c.rect(1107,681,24,19,"#ECEEEB",EDGE)
    c.text(1141,691,"Unexpanded",21,INK,"start")
    return c



def build_control():
    data = control()
    c = Plate(510)
    states, fan = data["history"], data["fan"]
    c.rect(14,78,243,294,"#E1F2FB",INK,15)
    c.rect(332,13,439,430,"#FFDBAC",INK,15)
    c.rect(887,14,394,177,"#E4F4E3",TEAL,15)
    c.rect(887,254,394,189,"#F8FAFC",INK,14)
    c.text(135,109,"{b:Reference}",26)
    c.text(551,43,"{b:Receding horizon}",28)
    c.text(1086,42,"{b:Residual update}",25)
    c.text(1086,280,"{b:Simulated response}",25)
    c.text(135,151,"{i:r}({i:k})",26,BLUE)
    c.text(550,86,"{i:x}⁺ = 0.88{i:x} + 0.2{i:u} + {i:d}",27)
    c.text(550,127,"{i:J} = ∑ [({i:x} − {i:r})² + 0.06{i:u}²]",26)
    c.text(550,163,"{i:H} = 8     ·     −1 ≤ {i:u} ≤ 1",22)
    c.text(1085,78,"{i:d}⁺ = {i:d} + 0.48 ({i:e} − {i:d})",25,TEAL)
    c.text(135,336,"Step at {i:k} = 34",22)
    c.text(551,415,"{i:u}* = arg min {i:J}({i:u})",28)
    c.arrow([(257,222),(332,222)])
    c.text(295,197,"{i:r}",24,BLUE)
    c.arrow([(771,341),(887,341)])
    c.text(829,319,"{i:u}*",26)
    c.arrow([(887,99),(771,99)],TEAL,True)
    c.text(829,78,"{i:d}",25,TEAL)
    c.arrow([(1086,254),(1086,191)],TEAL)
    c.text(1107,220,"{i:e}",26,TEAL)
    c.arrow([(1189,443),(1189,483),(551,483),(551,443)],BLUE)
    c.text(863,463,"{i:x}⁺",24,BLUE)
    c.text(16,482,"Dimensionless simulation",21,EDGE,"start")
    # Both step and state use one time axis. The lower feedback line carries the measured state.
    def trace(x,y,w,h,key,col,scale=1.,dash=None,step=False):
        seq = [(x+w*r["k"]/61,y-h*r[key]*scale) for r in states]
        if step:
            seq = [seq[0]]+[p for a,b in zip(seq,seq[1:]) for p in ((b[0],a[1]),b)]
        c.line(seq,col,3.5,dash)
    for x,y,w,h in [(51,290,180,119),(926,397,330,91)]:
        c.line([(x,y-h),(x,y),(x+w,y)],INK,1.65)
        trace(x,y,w,h,"target",BLUE,dash="8 5",step=True)
        for dx,txt in [(0,"0"),(w*34/61,"34"),(w,"61")]:
            c.text(x+dx,y+16,txt,18)
        c.text(x-15,y-h,"1",18)
    trace(926,397,330,91,"x",TEAL)
    c.text(1073,423,"{i:k}",21)
    c.text(1001,374,"{i:x}",22,TEAL)
    c.text(967,303,"{i:r}",21,BLUE)
    c.line([(929,111),(1256,111)],EDGE,1.4,"4 5")
    trace(929,111,327,58,"residual",INK,10,"6 5",True)
    trace(929,111,327,58,"d",TEAL,10)
    c.line([(906,140),(933,140)],INK,2.5,"6 4")
    c.text(945,140,"{i:e}",20,INK)
    c.line([(906,165),(933,165)],TEAL,3)
    c.text(945,165,"{i:d}",21,TEAL)
    # Fan at the drop in the reference. Show a subset of trials plus the exact selected sequence.
    c.rect(352,190,400,198,"#FFF6E7","none",10)
    def points(seq):
        return [(383+42*j,278-82*p) for j,p in enumerate(seq)]
    c.line([(383,278),(719,278)],EDGE,1.4,"4 5")
    c.line([(383,278-82*.24),(719,278-82*.24)],BLUE,2.25,"8 5")
    for trial in fan["candidates"][::4]:
        c.line(points(trial),"#CB9462",1.8)
    best = points(fan["candidates"][fan["chosen"]])
    c.line(best,TEAL,4)
    for x,y in best:
        c.dot(x,y,3.7,PAPER,TEAL)
    c.text(453,358,"{i:k} = 34 → 42",21)
    return c



def build_evidence():
    """Photo and actual feature response. The second placement adds only vector overlays."""
    from algorithm_cases import harris
    result = harris()
    candidates = result["peaks"]
    k = result["shown"]
    photo = HERE/result["frame"]
    c = Plate(537)
    credit = "https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.camera"
    c.text(17,28,"{b:(a)  Camera}",26,INK,"start")
    c.text(651,28,"{b:(b)  Harris response}",26)
    c.text(857,28,"{b:(c)  Local maxima}",26,INK,"start")
    for x,key in [(17,"input"),(857,"output")]:
        c.vignette(key,photo,x,56,w=426,origin="photo",source_ref=credit,
                   prompt="Camera, Lav Varshney, CC0. Unmodified grayscale frame.")
    c.rect(487,65,326,152,"#E0F1FB",BLUE,13)
    c.text(650,99,"{i:M} = ⟨∇{i:I} ∇{i:I}ᵀ⟩",29)
    c.text(650,147,"{i:R} = det {i:M} − 0.04 tr² {i:M}",26)
    c.text(650,188,"5 × 5 window",24)
    c.macro_arrow(447,140,483,140,shaft_w=10,head_w=24)
    c.arrow([(650,217),(650,250)])
    # Plot actual peak magnitudes in descending order. Highlight only the reported subset.
    c.text(650,273,"Peak rank",24)
    c.line([(513,300),(513,436),(798,436)],INK,1.8)
    pts = [(517+278*i/(len(candidates)-1),434-124*v/candidates[0][2])
           for i,(_,_,v) in enumerate(candidates)]
    c.line(pts,EDGE,2.4)
    c.line(pts[:k],RED,3.6)
    c.line([(pts[k-1][0],309),(pts[k-1][0],436)],RED,2,"5 4")
    c.text(570,310,"24",24,RED,"start")
    c.text(498,303,"1",24)
    c.text(498,436,"0",24)
    c.text(516,456,"1",24)
    c.text(792,456,str(len(candidates)),24)
    c.text(687,337,"{i:R} / {i:R}_{max}",32,INK)
    c.macro_arrow(807,359,851,359,shaft_w=11,head_w=25)
    for u,v,_ in candidates[:k]:
        x,y=857+426*(u+.5)/512,56+426*(v+.5)/512
        c.dot(x,y,5.4,"none","#122133")
        c.dot(x,y,4.2,"none","#FFB029")
    c.text(17,510,"Lav Varshney   ·   CC0",24,INK,"start")
    c.text(652,510,"13 × 13 peak window",24,EDGE)
    c.text(1070,510,"Top 24 responses",24,INK)
    return c


def build_lora():
    """Synthetic rank-two adaptation. Both paths use the same held-out vector."""
    from algorithm_cases import lora
    d = lora()
    c = Plate(527)
    c.text(87,34,"{b:Input}   {i:x}",26)
    c.text(469,34,"{b:Frozen}   {i:W}_{0}    8 × 12",25)
    c.text(1095,34,"{b:Output channels}",26)
    c.rect(205,257,532,209,"#F0F7F5",TEAL,15)
    c.text(221,283,"{b:LoRA}     {i:r} = 2",25,TEAL,"start")
    c.text(720,283,"{i:α} / {i:r} = 1",23,TEAL,"end")
    c.line([(87,76),(87,431)],EDGE,1.6)
    for j,value in enumerate(d["x"]):
        y=84+30*j
        c.line([(87,y),(87+34*value,y)],INK,3)
        c.dot(87+34*value,y,4,INK,INK)
    for x,lab in [(19,"−2"),(87,"0"),(155,"2")]:
        c.text(x,450,lab,21)
    c.line([(19,431),(155,431)],EDGE,1.6)
    c.line([(178,147),(178,374)],INK,2.6)
    c.arrow([(144,243),(178,243)])
    c.dot(178,243,4,INK)
    c.arrow([(178,147),(319,147)])
    c.arrow([(178,374),(246,374)])
    c.arrow([(617,147),(795,147)])
    c.arrow([(531,374),(611,374)],TEAL)
    c.text(568,354,"{i:Ax}",23,TEAL)
    c.arrow([(666,374),(817,374),(817,169)],TEAL)
    c.text(710,124,"{i:W}_{0}{i:x}",25)
    c.text(795,332,"{i:BAx}",23,TEAL,"end")
    c.dot(817,147,21,PAPER)
    for dx,dy in [(11,0),(0,11)]:
        c.line([(817-dx,147-dy),(817+dx,147+dy)],INK,2.7)
    c.arrow([(838,147),(901,147)])
    c.text(868,124,"{i:y}",26)
    c.text(387,324,"{i:A}    2 × 12",23)
    c.text(640,447,"{i:B}    8 × 2",23)
    def color(value):
        end = np.array([22,85,147] if value < 0 else [180,68,20])
        start = np.array([249,248,239])
        return "#%02X%02X%02X" % tuple(np.rint(start+(end-start)*abs(value)/.75).astype(int))
    def matrix(x,y,m,dx,dy):
        rows,cols=m.shape
        c.rect(x-1,y-1,dx*cols+2,dy*rows+2,PAPER,INK)
        for (r,j),v in np.ndenumerate(m):
            c.rect(x+j*dx+.4,y+r*dy+.4,dx-.8,dy-.8,color(v))
    matrix(324,55,d["W0"],24,23)
    matrix(249,348,d["A"],23,26)
    matrix(615,304,d["B"],24,15)
    c.text(23,499,"Synthetic weights",23,INK,"start")
    c.text(229,499,"−0.75",21)
    for j,v in enumerate(np.linspace(-.75,.75,65)):
        c.rect(271+j*4.5,492,4.8,14,color(v))
    c.text(602,499,"0.75",21)
    c.line([(417,486),(417,510)],INK,1.5)
    c.text(798,499,"{i:y} = {i:W}_{0}{i:x} + {i:BAx}",27)
    c.dot(967,82,6,PAPER,BLUE)
    c.text(986,82,"Frozen",22,BLUE,"start")
    c.dot(1108,82,6,TEAL,TEAL)
    c.text(1126,82,"Adapted",22,TEAL,"start")
    for x,txt in [(949,"−1"),(1108,"0"),(1267,"1")]:
        c.line([(x,110),(x,436)],EDGE if txt=="0" else GRAY,1.5,"5 5")
        c.text(x,456,txt,22)
    for k,(a,b) in enumerate(zip(d["base_y"],d["y"])):
        y=126+42*k
        c.text(926,y,str(k+1),21)
        c.line([(949,y),(1267,y)],GRAY,1.4,foreground=False)
        u,v = 1108+159*a,1108+159*b
        c.line([(u,y),(v,y)],INK,2.7)
        c.dot(u,y,7.6,PAPER,BLUE)
        c.dot(v,y,4.8,TEAL,TEAL)
    c.text(1108,499,"One held-out vector",22,EDGE)
    return c
