"""Kiyone • snow dream. Rigged board or skis. Blender 4.3.2, portrait texture in model/.
blender --background --factory-startup --python-exit-code 1 --python build_kiyone.py -- --out out [--skis]
Optional JSON overrides: --profile alternate.json. Run in a fresh background process.
Blender coordinates in metres: +Z up, -Y downhill, +X character left.
"""
import argparse, json, math, sys, re
from pathlib import Path
from math import sin, cos, pi, radians as rad
import bpy, bmesh
from mathutils import Vector as V, Quaternion

DEFAULT = dict(name="Kiyone", bow=True, cat=True, poles=True, colors={})
COLORS = dict(Ink="171524", Hair="282333", Silk="49415a", Coat="202139",
              Espresso="302837", Glaze="655569", Lash="221928", IrisGold="ffc16a",
              SkinShade="ffc9ae", BlushShade="ffb9a5", EyeLight="fffefb",
              Cherry="db163a", Wine="8c1030", Coral="ff5560", Brass="ffbf56",
              Snow="ffedd5", Skin="ffdabd", Blush="ffa7a2", Iris="673540", Honey="c56f3c", Indigo="221d2c",
              Onyx="10101a", Steel="a1baca", Ice="fffdfa")

# The portrait map ships beside the build script.
COLORS.update({'Hair': '241E21', 'HairShade': '1A171B', 'HairSable': '30272A', 'Ribbon': 'B90E2B', 'RibbonEdge': 'E52B3C', 'RibbonWine': '7D0A23', 'Wool': '242537', 'WoolShade': '181a2a', 'Hakama': '353750', 'PlumSilk': '740f28', 'Vermilion': 'bb192f', 'Pollen': 'd69a53', 'Pearl': 'ffe2c4', 'Graphite': '171420', 'PackRed': 'be1739', 'PackInk': '631127', 'OnyxLight': '282535', 'OnyxDark': '090913', 'IrisAmber': 'e17b2e', 'EarFelt': '9b5c64', 'Whisker': '998796', 'Twill': '262538', 'Skin': 'ffcead', 'Ear': 'd78d7c', 'Complexion': 'ffffff', 'PearlLight': 'ffe9cd', 'Lash': '2e1729'})

portrait_file=Path(__file__).resolve().parent/'model'/'Kiyone-Skin.jpg'
parser = argparse.ArgumentParser()
parser.add_argument("--out",type=Path,default=Path("out"))
parser.add_argument("--profile",type=Path)
parser.add_argument("--skis",action="store_true")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
if not bpy.app.background:
    raise RuntimeError("Run in a separate Blender background process (see README).")
profile=DEFAULT.copy()
if args.profile:
    change=json.loads(args.profile.read_text(encoding="utf-8"))
    if set(change)-set(DEFAULT) or set(change.get('colors',{}))-set(COLORS):
        raise ValueError("Unknown profile or palette key")
    profile.update(change)
BOARD=not args.skis
if BOARD: profile["poles"]=False
name=profile["name"]+("-Board" if BOARD else "-Skis")
if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,48}",name):
    raise ValueError("Use an ASCII asset name")
for key in ("bow","cat","poles"):
    if type(profile[key]) is not bool: raise ValueError(key)
COLORS.update(profile["colors"])
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.render.fps=24
sc.frame_start=0
sc.frame_end=48
sc.view_settings.view_transform="Standard"

def linear(s):
    n=int(s,16)/255
    return n/12.92 if n<=.04045 else ((n+.055)/1.055)**2.4

mats={}
for k,h in COLORS.items():
    if not re.fullmatch("[0-9A-Fa-f]{6}",h): raise ValueError(h)
    m=bpy.data.materials.new(k)
    m.diffuse_color=tuple(linear(h[i:i+2]) for i in [0,2,4])+(1,)
    m.use_nodes=True
    shader=m.node_tree.nodes.get("Principled BSDF")
    shader.inputs['Base Color'].default_value=m.diffuse_color
    shader.inputs['Roughness'].default_value=.38 if k in ('Brass','Steel','Iris') else .78
    shader.inputs['Metallic'].default_value=.42 if k in ('Brass','Steel') else 0
    m.use_backface_culling=True
    mats[k]=m

# Independent closed pieces batched into a few skinned meshes.
batches={}
part="Body"
def shape(bone,mat,verts,faces):
    xyz,polys,ids,weights,slots=batches.setdefault(part,([],[],[],{},[]))
    start=len(xyz)
    xyz.extend(verts)
    polys.extend([tuple(start+i for i in f) for f in faces])
    if mat not in slots: slots.append(mat)
    ids.extend([slots.index(mat)]*len(faces))
    weights.setdefault(bone,[]).extend(range(start,len(xyz)))

def loft(b,m,rings):
    n=len(rings[0])
    assert n>=3 and all(len(r)==n for r in rings)
    t=(len(rings)-1)*n
    faces=[tuple(reversed(range(n))),tuple(range(t,t+n))]
    for j in range(0,t,n):
        for i in range(n):
            a=j+i
            d=j+(i+1)%n
            faces.append((a,d,d+n,a+n))
    shape(b,m,[v for r in rings for v in r],faces)

def oval(b,m,levels,n=12):
    # levels: z, centre x/y, half width, half depth
    loft(b,m,[[(x+w*sin(i*2*pi/n),y-d*cos(i*2*pi/n),z) for i in range(n)]
              for z,x,y,w,d in levels])

def gem(b,m,p,r,n=10,k=6):
    x,y,z=p
    a,d,h=r
    oval(b,m,[(z+h*sin(t),x,y,a*cos(t),d*cos(t))
              for t in [rad(-80+160*j/k) for j in range(k+1)]],n)

def bar(b,m,a,e,ra,rb=None,n=8):
    a,e=V(a),V(e)
    normal=(e-a).normalized()
    u=normal.orthogonal().normalized()
    v=normal.cross(u)
    loft(b,m,[[p+r*(u*cos(2*pi*i/n)+v*sin(2*pi*i/n)) for i in range(n)]
              for p,r in [(a,ra),(e,ra if rb is None else rb)]])

def slab(b,m,outline,delta):
    loft(b,m,[outline,[V(p)+V(delta) for p in outline]])

def box(b,m,p,r,c=.22):
    x,y,z=p
    a,d,h=r
    ring=[(x+a*i,y+d*j,z-h) for i,j in [(-1+c,-1),(1-c,-1),(1,-1+c),
          (1,1-c),(1-c,1),(-1+c,1),(-1,1-c),(-1,-1+c)]]
    slab(b,m,ring,(0,0,2*h))

def star(b,m,p,w,h,face=-1):
    x,y,z=p
    slab(b,m,[(x+w*i,y,z+h*j) for i,j in [(0,1),(.28,.25),(1,0),(.28,-.25),
        (0,-1),(-.28,-.25),(-1,0),(-.28,.25)]],(0,face*.003,0))

def along(b,m,p,q,t1,t2,r1,r2=None,n=10):
    bar(b,m,V(p).lerp(V(q),t1),V(p).lerp(V(q),t2),r1,r2,n)


face_image=bpy.data.images.load(str(portrait_file))
face_image.pack()
face_image.filepath='//Kiyone-Skin.jpg'
face_nodes=mats['Complexion'].node_tree
pigment=face_nodes.nodes.new('ShaderNodeTexImage')
pigment.image=face_image
face_nodes.nodes.active=pigment
for label,material in mats.items():
    if label.startswith(('Hair','Ribbon')):
        shader=material.node_tree.nodes.get('Principled BSDF')
        silk=label.startswith('Ribbon')
        shader.inputs['Roughness'].default_value=.35 if silk else .47
        shader.inputs['Specular IOR Level'].default_value=.37 if silk else .29
pigment.location=(-420,310)
face_nodes.links.new(pigment.outputs['Color'],face_nodes.nodes.get('Principled BSDF').inputs['Base Color'])
bones={}
def joint(k,p,a,e):
    bones[k]=(p,a,e)
joint("Root",None,(0,0,0),(0,0,.14))
def arc_value(nodes,f):
    # Interpolating spline through the control points.
    p=min(1.,max(0.,f))*(len(nodes)-1)
    i=min(len(nodes)-2,int(p))
    r=p-i
    a,b,c,d=(nodes[min(len(nodes)-1,max(0,j))] for j in [i-1,i,i+1,i+2])
    return [b0+.5*r*((c0-a0)+r*((2*a0-5*b0+4*c0-d0)+r*(3*(b0-c0)+d0-a0)))
            for a0,b0,c0,d0 in zip(a,b,c,d)]

def blossom(b,p,r,normal,mat='Cherry',center='Brass'):
    p=V(p); n=V(normal).normalized()
    u=V((0,0,1)).cross(n).normalized();v=n.cross(u)
    for i in range(5):
        a=(i/5)*2*pi+.27
        e=cos(a)*u+sin(a)*v
        t=n.cross(e)
        petal=[p+r*(e*x+t*y) for x,y in [(.08,0),(.45,.30),(.78,.31),(.96,.20),
                (1,.085),(.86,0),(1,-.085),(.96,-.2),(.78,-.31),(.45,-.3)]]
        slab(b,mat,petal,-n*r*.22)
    bar(b,center,p-n*.004,p+r*n*.085,r*.235,r*.175,10)

# Model data uses metres, with local head measurements in millimetres.
face_uv={}
hair_uv={}
blends={}
H="Head"
sides=[(1,'.L'),(-1,'.R')]
origin=V((0,.055,.870))
eye_level=V((0,-.176,1.422))
head_yaw=10 if BOARD else 0
torso_yaw=30 if BOARD else 0
joint("Hips","Root",origin,(0,.008,1.046))
joint("Spine","Hips",(0,.008,1.046),(0,-.117,1.398))
joint(H,"Spine",(0,.019,-.097),(0,0,.105))

for s,f in sides:
    hip=(s*.094,.055,.87)
    knee=(s*.188,-.135,.509) if BOARD else (s*.152,-.157,.510)
    # World-space lower body stance, with toes splayed on the board.
    if BOARD:
        q=Quaternion((0,0,1),rad(64))
        hip=origin+q@(V(hip)-origin)
        knee=origin+q@(V(knee)-origin)
    ankle=(-.028,s*.267,.131) if BOARD else (s*.151,0,.131)
    shoulder=(s*.18,-.093,1.347)
    if BOARD:
        elbow=(s*.414,-.069,1.156 if s>0 else 1.168)
        wrist=(s*.638,-.174,1.074 if s>0 else 1.063)
        grip=V(wrist)+V((s*.079,-.037,-.039))
    else:
        elbow=(s*.321,-.008,1.087)
        wrist=(s*.398,-.232,1.005)
        grip=V(wrist)+V((s*.033,-.077,-.032))
    joint("Thigh"+f,"Hips",hip,knee)
    joint("Shin"+f,"Thigh"+f,knee,ankle)
    yaw=Quaternion((0,0,1),rad((77 if s<0 else 98) if BOARD else 0))
    joint("Foot"+f,"Shin"+f,ankle,V(ankle)+yaw@V((0,-.16,-.02)))
    if not BOARD:joint("Ski"+f,"Foot"+f,(s*.151,0,.034),(s*.151,-.42,.034))
    joint("Arm"+f,"Spine",shoulder,elbow)
    joint("Forearm"+f,"Arm"+f,elbow,wrist)
    joint("Hand"+f,"Forearm"+f,wrist,grip)
    if profile["poles"]:joint("Pole"+f,"Hand"+f,grip,(s*.537,.514,.059))

def smooth(a,b,x):
    q=max(0.,min(1.,(x-a)/(b-a)))
    return q*q*(3-2*q)

# Head. Construct a continuous surface from anatomical cross sections.
# (elevation, half width, front depth, side offset, occipital limit), mm.
sections=[
 (-111,4.4,-77,-72,-68),(-109,13,-83,-71,-55),(-105,23,-87,-60,-37),
 (-98,33.6,-89,-42,-15),(-90,44.5,-88,-26,3),(-84,50,-87,-15,15),
 (-76,56.6,-89,-7,30),(-69,61,-90,-1,45),(-59,65,-90,1,59),
 (-51,68,-90,2,72),(-43,70,-89,3,84),(-33,72.4,-88,4,93),
 (-22,74.5,-87,6,100),(-12,75,-86,7,105),(-3,75.6,-86,8,108),
 (6,75.2,-86,8,109),(17,75,-88,9,111),(29,75.5,-90,8,111),
 (44,76.6,-90,8,109),(58,76.4,-88,8,105),(72,74,-85,7,99),
 (88,69,-78,6,93),(103,59,-64,6,77),(116,41,-45,4,56),
 (123,23,-27,3,35),(126,5,-5,2,8)]
# The surface, eyelids and painted albedo share this local coordinate system.
# Origin at the centre of the skull, +Z up. Measurements are in millimetres.
look=json.loads((portrait_file.parent/'face.json').read_text())
lid_height=-(look['cy']+look['ry']*.26)*.001
joint('Lids',H,(0,-.084,lid_height),(0,-.084,lid_height+.021))
def section(z):
    i=next((i for i in range(len(sections)-1) if sections[i+1][0]>=z),len(sections)-2)
    w,front,mid,rear=arc_value(sections,(i+(z-sections[i][0])/(sections[i+1][0]-sections[i][0]))/(len(sections)-1))[1:]
    w+=look['cheek']*math.exp(-((z+54)/29)**2)+look['jaw']*math.exp(-((z+87)/20)**2)
    # Interpolate from full cheeks to the smaller chin without a sharp jaw angle.
    if z < -39:
        arc=76.3*math.sqrt(max(0.004,1-((z+7)/104.3)**2))
        w+=smooth(-41,-79,z)*.72*(arc-w+look['jaw']*.83)
    return w,front,mid,rear

def sculpt(x,z,w,front,center):
    x,y=abs(x),-z
    def g(dx,dy,sx,sy):
        return math.exp(-(((x-dx)/sx)**2+((y-dy)/sy)**2))
    t=min(1,x/w)
    depth=(center-front)*math.sqrt(1-t*t)
    coat=smooth(.97,.77,t)
    # Keep a broad, gently curved eye plane and a rounded, continuous cheek.
    depth+=coat*(4.2*g(35,27,30,19)+2.65*g(26,40,31,28)+
                 3.3*g(48,54,17,20)+2.4*g(42,-13,25,16)+
                 2.7*g(13,-16,21,15)+2.15*g(51,0,22,24))
    cx,cy,rx,ry=[look[k] for k in ('cx','cy','rx','ry')]
    depth+=coat*(-3.55*g(cx,cy,rx*1.37,ry*1.31)+
                 7.1*g(cx,cy,rx*.94,ry*1.06)+
                 1.7*g(cx+3,cy-ry-2,rx,5.1)+1.25*g(cx+4,cy+ry,rx,4.9)+
                 2.9*g(50,cy,13,ry))
    # A single curved ridge and round tip. The alar groove fades in cel light.
    n=look['nose']
    depth+=look['bridge']*(4.65*g(0,n-30,10,21)+8.25*g(0,n-11,9.2,17)+
                           10.0*g(0,n,8.2,8.7)+3.*g(7,n+3,5.6,5.4)-
                           .54*g(7,n+5,3.1,2.6)+1.4*g(0,n+6.2,3.9,3.9))
    # Small mouth, upturned corners and a soft chin, with the same smile in profile.
    l,sw=look['lip'],look['smile']
    curve=y-l+3.3*(x/sw)**2
    depth+=look['lipVolume']*(1.4*g(0,l-2,25,12)+1.71*g(4,l-3,sw*.68,3.2)
             +2.18*g(0,l+4,sw*.74,4.1)-1.1*math.exp(-((curve/1.45)**2+(x/sw)**2))
             -1.43*g(sw,l-3,4.1,4.5)-1.56*g(0,l+12,15,6.7))
    depth+=1.1*g(0,96,19,9)
    return center-depth

def portrait(x,z,w):
    # The texture extends well past the bridge of the ear. Hold the skin
    # tone constant past the fringe and keep the cheeks clear of the back.
    return (.5+x/200,1-(89-max(-87,min(87,z)))/200)

def blink_weight(x,z):
    xp=abs(x)
    cx,cy,rx,ry=[look[k] for k in ('cx','cy','rx','ry')]
    distance=abs(z+cy)
    # Keep the brow fixed and reserve a few millimetres of motion for the
    # crease. The closed lash retains a printable width in unlit GLB views.
    limit=ry+5.4 if z+cy>0 else ry+11
    return (.953*smooth(cx-rx-9,cx-rx-1,xp)*smooth(cx+rx+11,cx+rx+4.7,xp)*
            smooth(limit,ry+1.1,distance))

def contour(z):
    if z>=-28:return z
    # The original head transform shortens the lower face. Invert its scale
    # here to give the jaw an even slope from the cheek to the chin.
    y=-z
    q=(y-28.)/83.
    goal=y*(1.488-.263*smooth(8,92,y))
    target=40.61+(136.*look['height']-40.61)*q
    target+=1.6*math.sin(q*math.pi)
    goal+=(target-goal)*smooth(28.,47.,y)
    a,b=0.,113.
    for _ in range(12):
        t=(a+b)/2
        if t*(1.488-.263*smooth(8,92,t))<goal:a=t
        else:b=t
    return -(a+b)/2

# Denser tessellation at the eye line and vermilion border. Sample the
# back more sparingly. Keep both poles small, capped and manifold.
zs=[-111,-109,-107,-105,-102,-99,-96,-93,-90,-88,-86,-84]+list(range(-82,-62,1))+list(range(-62,-52,2))+list(range(-52,-36))+list(range(-36,-13,2))+list(range(-13,14))+[15,17,19,22,25,29,33,38,44,51,58,65,72,80,88,96,103,110,116,120,123,126]
half=[0]+[i*1.45 for i in range(1,33)]+[49,52,56,60,65,70,75,80,85,90,98,106,114,122,130,140,150,160,170,180]
angles=[rad(a) for a in half+[-a for a in half[-2:0:-1]]]
rows=[]
start=len(batches.get(part,[[]])[0])
for z in zs:
    w,front,mid,rear=section(z)
    jaw=contour(z)
    # Narrow the outer cheeks below the eyelids, tapering away before
    # the chin. Leave the nose, mouth and their texture coordinates intact.
    inset=look['cheekInset']*smooth(-22,-63,z)*smooth(-108,-63,z)
    row=[]
    for a in angles:
        x=w*sin(a)
        y=sculpt(x,z,w,front,mid) if cos(a)>0 else mid-(rear-mid)*cos(a)
        # Local coordinates stay in metres throughout skinning and posing.
        key=(part,start+len(rows)*len(angles)+len(row))
        edge=smooth(23,max(24,w),abs(x))
        cheek_x=x-math.copysign(inset*edge,x)
        row.append((cheek_x*.001,y*.001,jaw*.001))
        face_uv[key]=portrait(x,z,w) if cos(a)>=0 else portrait(math.copysign(w,x),z,w)
        # Use a quiet area on the cheek at the hairline and behind the ear.
        transition=smooth(.477,.1,cos(a))*smooth(-104,-68,z)
        if transition:
            uv=face_uv[key]
            patch=portrait(math.copysign(74.0,x),-24+z*.113,75)
            face_uv[key]=tuple(u+(v-u)*transition for u,v in zip(uv,patch))
        f=blink_weight(x,z) if cos(a)>0 else 0
        if f>.0001:blends[key]=('Lids',min(1.,f))
    rows.append(row)
loft(H,'Complexion',rows)

# Auricles. Work in mm around the auditory canal. The outline is fuller
# at the upper rim and narrows into a free, forward-tilted lobule.
def auricle(side):
    outline=[(-2,29.6),(4,29.1),(9.7,26),(13.2,20.5),(14.9,13.7),
             (15.3,7.1),(14.6,.4),(12.9,-6.3),(10.6,-12.9),
             (8.4,-18.9),(6.5,-24.5),(2.3,-29),(-3,-29.8),(-7.5,-27.7),
             (-10,-23.2),(-10.1,-17.8),(-9.3,-12.4),(-11.8,-7.6),
             (-13.4,-2),(-13.2,4.1),(-13.7,10.4),(-14,17.2),
             (-12.6,23.3),(-8.6,27.6)]
    def xyz(u,v,w):
        return V((side*(78.5+.389*u+.045*v+w),.945*u+.138*v-3.31,v-14.5))*.001
    def relief(u,v,d):
        def swell(a,b,ru,rv,tilt=0):
            return math.exp(-(((u-a-tilt*(v-b))/ru)**2+((v-b)/rv)**2))
        # Rounded helix with a shallow scapha beneath its turned edge.
        rim=max(smooth(1,13,v),smooth(-6,8,u)*smooth(-23,-13,v))
        w=3.7-2.8*math.exp(-d/.95)
        w+=rim*(4.45*math.exp(-((d-2.5)/2.05)**2)-1.5*math.exp(-((d-5.9)/2.2)**2))
        # A fork of cartilage above the concha splits around the triangular fossa.
        fold=(3.75*swell(5.39,-4.8,2.55,9.3,.23)+3.65*swell(6.3,4.6,2.68,8,-.23)
              +3.9*swell(1.7,13.3,2.54,8.5,-.53)+2.5*swell(-2.2,19.1,3.4,4.9,-.6)
              +3.62*swell(-.4,8.7,6,1.9,-.54)-2.43*swell(-4.3,13,4.8,3.3))
        # Root of the helix, conchal bowl, tragus, antitragus and intertragic notch.
        fold+=(-3.65*swell(-1,-3,6.7,8.9,-.2)-1.72*swell(-4,-5,3.35,4.0)
               +4.75*swell(-5.94,3.2,5.2,2.72,-1.32)
               +5.6*swell(-8.85,-4.2,3.36,5.45,-.15)+4.13*swell(1.8,-11.76,3.92,3.37,.37)
               -2.3*swell(-5.6,-11.2,3.25,4.3)+2.17*swell(-1.5,-21.2,8.1,8.5))
        return w+fold*smooth(0,2.9,d)
    # A single closed skin from the inner bowl over the rim and down the back.
    n=56
    fractions=[.075,.155,.24,.324,.405,.481,.552,.619,.68,.736,.785,
               .832,.874,.913,.948,.978,1.,.983,.923,.807,.612,.376,.135]
    cu,cv=-3.2,-5.32
    verts=[xyz(cu,cv,relief(cu,cv,22))]
    faces=[]
    for k,t in enumerate(fractions):
        for i in range(n):
            a,b=arc_value(outline[-1:]+outline+outline[:2],(1+i*len(outline)/n)/(len(outline)+2))
            u=cu+(a-cu)*t
            v=cv+(b-cv)*t
            d=(1-t)*math.hypot(a-cu,b-cv)
            if k<=16:
                w=relief(u,v,d)
            else:
                w=.9-(7.9+.8*cos(v*.13))*math.sqrt(1-t*t)
            verts.append(xyz(u,v,w))
            p=1+k*n+i
            q=1+k*n+(i+1)%n
            faces.append((0,q,p) if k==0 else (p-n,q-n,q,p))
    verts.append(xyz(cu,cv,-7.8))
    for i in range(n):
        p=1+(len(fractions)-1)*n
        faces.append((p+i,p+(i+1)%n,len(verts)-1))
    # Soften the transition along high-curvature folds.
    source=[p.copy() for p in verts]
    for k in range(1,16):
        for i in range(n):
            p=1+k*n+i
            about=[1+k*n+(i+j)%n for j in (-1,1)]
            a,b=about
            verts[p].x=source[p].x*.62+.095*(source[a].x+source[b].x+source[p+n].x+source[p-n].x)
    shape(H,'Skin',verts,faces)
    # Darken only the canal floor. Its material shares vertices with the concha.
    xyzs,polys,indices,weights,slots=batches[part]
    if 'Ear' not in slots:slots.append('Ear')
    first=len(polys)-len(faces)
    indices[first:first+n]=[slots.index('Ear')]*n

    # Gold cup and domed seed pearl on the forward part of each lobe.
    normal=V((side*.768,-.635,-.083)).normalized()
    x=V((side*.635,.768,0)).normalized()
    z=x.cross(normal).normalized()
    centre=xyz(-3.25,-22.3,5.93)
    def setting(mat,levels):
        loft(H,mat,[[centre+.001*(normal*d+(x*cos(a)+z*sin(a))*r)
                     for a in [j*pi/8 for j in range(16)]] for d,r in levels])
    setting('Brass',[(-2.8,1.65),(-1,2.65),(-.15,3.24),(.45,3.27),
                     (.95,3.03),(1.1,2.66),(1.02,2.46)])
    setting('PearlLight',[(.39,2.34),(1.19,2.59),(1.97,2.47),(2.7,2.04),
                          (3.25,1.45),(3.57,.76),(3.66,.35)])

for ear_side in (-1,1):
    auricle(ear_side)

# Tapered upper lash, modelled to the same two cubic arcs as the liner.
def lash_line(sign):
    rx,ry,rise=[look[k] for k in ('rx','ry','rise')]
    guides=[(-rx,.29*ry+rise),(-.8*rx,-1.08*ry+rise),(-.08*rx,-1.25*ry),
            (.45*rx,-ry-.44*rise),(.85*rx,-.8*ry-.76*rise),
            (rx,-.42*ry-rise),(rx,-rise)]
    def edge(t):
        index=0 if t<.64 else 3
        f=t/.64 if index==0 else (t-.64)/.36
        weights=((1-f)**3,3*(1-f)**2*f,3*(1-f)*f*f,f**3)
        def component(i):return sum(a*b[i] for a,b in zip(weights,guides[index:]))
        return look['cx']+component(0),-look['cy']-component(1)
    def curve(x,z,depth):
        w,front,mid,rear=section(z)
        return V((sign*x,sculpt(x,z,w,front,mid)-depth,z))*.001
    def grow(rings,weights):
        begin=len(batches[part][0])
        loft(H,'Lash',rings)
        for i,weight in enumerate(weights):
            if weight<.00001:continue
            for j in range(len(rings[i])):
                blends[part,begin+i*len(rings[0])+j]=('Lids',weight)
    rows=[];weights=[]
    for i in range(53):
        t=.016+.966*i/52
        x,z=edge(t)
        v=math.sin(pi*t)**.65
        r=.053+.64*v*look['lash']/3.
        p=curve(x,z+r*.38,.12)
        rows.append([p+V((0,(.3+r*1.6)*cos(j*pi/4)*.001,r*sin(j*pi/4)*.001))
                     for j in range(8)])
        weights.append(blink_weight(x,z))
    grow(rows,weights)
    # Only three short flicks break the silhouette in profile.
    for t,size in [(.688,2.05),(.782,3.6),(.891,2.53)]:
        x,z=edge(t)
        rows=[]
        for u in [0,.32,.64,.86,1.]:
            point=curve(x,z+.5,.53)+.001*V((sign*size*u*.88,-size*1.08*u,size*.57*u*u))
            r=(.044+.51*(1-u))*.001
            rows.append([point+V((r*cos(j*pi/3),0,r*sin(j*pi/3))) for j in range(6)])
        grow(rows,[blink_weight(x,z)]*len(rows))

for sign in [-1,1]:lash_line(sign)

# Hair guide coordinates use degrees around and down the skull, offsets in mm.
# Independent strips keep their transverse UV even when they turn into the tie.
def kiyone_bob():
    shape_guide=[
        ( .16,13, .23,137), (29,11,36,130), (54,10,65,114), (70,10,87,92),
        (81,10,100,65), (85,10,105,35), (85,10,107,0), (86,11,105,-34),
        (88,13,101,-68), (87,15,94,-103), (76,15,80,-135)]
    def head(a,q,h=0):
        # The asymmetric part fades into a loose, slightly undercurled nape.
        w,y,d,z=arc_value(shape_guide,q/150)
        r=rad(a)
        lean=rad(min(q,90))
        crown=max(0,1-q/64)**2
        lift=h*sin(lean)
        return V(((w+lift)*sin(r)-5*crown,y-(d+lift)*cos(r),
                  z+(h*(.28+.72*min(1,q/27))+2.1*crown)*cos(lean))) * .001

    def shell(mat,rings,u):
        start=len(batches[part][0]) if part in batches else 0
        loft(H,mat,rings)
        for j in range(len(rings)):
            for i,a in enumerate(u):
                hair_uv[part,start+j*len(u)+i]=(a,j/(len(rings)-1))

    def lock(nodes,mat="Hair",swept=False,count=16,fine=False):
        # A shallow lens with a softly rolled edge and a tucked underside.
        across=([-1,-.12,1] if fine else [-1,-.81,-.47,.02,.51,.83,1])
        under=([.48,-.48] if fine else [.75,0,-.75])
        rings=[]
        for k in range(count+1):
            a,q,w,h=arc_value(nodes,k/count)
            w=max(.042,w)
            depth=min(1 if fine else 5.0,max(.10,w*(.72 if fine else .43)))
            def pt(s,inside=False):
                lift=h-depth*(.62*s*s+.10*sin(s*pi)+(1.18 if inside else 0))
                return head(a if swept else a+w*s,q+w*s if swept else q,lift)
            rings.append([pt(u) for u in across]+[pt(u,True) for u in under])
        shell(mat,rings,[(v+1)/2 for v in across+under])

    # Underlying mass. Over the ears sweep the lower border up into the tie.
    def hem(a):
        return arc_value([(v,) for v in (54,54,55,56,63,76,83,83,82,82,87,
                                          122,137,139,141,139,141,140,141)],abs(a)/180)[0]
    angles=list(range(-180,180,5))
    cap=[[head(a,1+(hem(a)-1)*k/16,.35) for a in angles] for k in range(17)]
    cap+=[[head(a,1+(hem(a)-1)*(1-k/10),-14 if k==0 else -9) for a in angles] for k in range(11)]
    shell('HairShade',cap,[i/len(angles)*16 for i,_ in enumerate(angles)])
    # Trailing layer, with broken tips and narrower strands across the outline.
    for i in range(21):
        a=96+8.4*i
        s=1 if a<180 else -1
        q=143+2.8*sin(i*6.92)+2.05*cos(i*4.25)
        w=6.5+1.57*cos(i*7.21)
        shift=3.6*sin(i*2.65)-s*(5+9*(abs(i-10)/10)**3)
        wave=2.3*sin(7*i)
        lift=6.6+1.7*sin(i*4.81)
        lock([(a+6*s,54,w,.2),(a+5*s,81,w,3.7),(a+2*s,106,w+1.1,lift),
              (a+shift*.17,123,w+.7,lift+wave),(a+shift*.66,q-8,w*.73,lift+2),
              (a+shift,q,w*.27,lift-1.1),(a+shift*.96,q+1.4,.13,lift-1.5)],
             ['Hair','HairShade','Hair','HairSable','Hair'][i%5],count=15)
        # Slender strands lifted off the underlying hair.
        for j in range(2 if i%4==0 else 1):
            c=a-1+j*3.7; end=q+4.5*sin(i*1.36+j*3)
            lock([(c+3*s,85,.5,lift),(c,109,1.2-j*.69,lift+2.3+wave),
                  (c+shift*.55,126,1.15-j*.63,lift+3.2+wave),
                  (c+shift*.8,end-5,.59,lift+4.4+j*3),
                  (c+shift-1.3*s,end,.045,lift+2.1+j*5)],
                 ['Hair','HairSable','Hair','HairShade'][i%4],count=10,fine=True)

    # The crown and gathered half-ponytail share a continuous line of growth.
    for s in (-1,1):
        tie=157 if s>0 else 203
        for i in range(9):
            if i==8 and s<0:continue
            a=64+i*14.4
            lift=3.3+.88*cos(i*4+2*s)
            lock([(s*a,1,11,.9),(s*a,20,12,lift),(s*(a+5),41,11,lift+1),
                  (s*(a+7),60,9,lift),(s*(a+9),73,1,.42)],
                  ['Hair','HairSable','Hair','HairShade'][i%4],count=12)
        for i in range(8):
            h=4.6+.91*i+.55*sin(i*5+s)
            start=10+8.35*i+1.4*cos(3.32*i+s)
            # The upper locks run from the part to the bow; the lower locks
            # hug the upper ear. Their last sections are squeezed by the knot.
            rows=[(22+4.2*i,start-5,4.7,1.8),
                  (49+2.67*i,start+2.3,6.1,h-.95),
                  (79+2.55*i,start+9+1.32*sin(i*3.44),6.1,h+.53),
                  (113+1.2*i,start*.84+17+1.1*cos(i*5.63),6.2,h+.3),
                  (129+.3*i+(tie-157)*.39,start*.59+29,5.75,h+1.5),
                  (tie-8,start*.24+55,4.2,h+3.4),
                  (tie,62+2*i,1.45,8.2+sin(i))]
            lock([(s*a,q,w,d) for a,q,w,d in rows],
                 ['Hair','HairShade','Hair','HairSable','Hair'][i%5],True,count=19)
            for k in range(1 if i%3 else 2):
                offset=1.4*sin(7*i+s)+(-2.1 if k else 2.37)
                lock([(s*(a+1),q+offset-.7*sin(idx*1.23+i),
                       (.71 if k==0 else .35) if idx!=len(rows)-1 else .06,d+1.13+.52*cos(3*idx+i))
                      for idx,(a,q,w,d) in enumerate(rows)],
                     ['HairShade','Hair','HairSable','Hair'][i%4],True,count=17,fine=True)
        # Wisps behind each ear, kept distinct at grazing angles.
        for i in range(5):
            a=99+i*2.4; w=1.12+.8*(i%2); q=134+6.3*cos(i*3+s)
            lock([(s*a,76,.3,4),(s*(a+3),89,w,6.5+i*.39),
                  (s*(a+2),108,w,8+i*.67),(s*(a-3),123,w*.66,10+i*1.5),
                  (s*(a-8-2.9*cos(i*3)),q,.08,9+3*sin(i*2)+i)],
                  'Hair' if i%2 else 'HairSable',count=13,fine=True)
        # Two longer pieces framing the cheek and tiny flyaways in front of the ear.
        for i,(a,q,w,lift) in enumerate([(52,131,3.6,6),(61,117,4.2,4.7),(72,98,4.3,1.3)]):
            q+=s*1.7+i*s*1.25
            rows=[(a-28,32,w+3,4.5),(a-14,54,w+3,lift+3),(a-4,73,w+1.7,lift+4),
                  (a+2+s,87,w*.92,lift+1),(a+1,95,w*.65,lift-2),
                  (a-3+s,q-7,w*.28,lift-7.5-i*2),(a-6+s,q,.07,lift-10-i*2)]
            lock([(s*u,t,v,h) for u,t,v,h in rows],['Hair','HairSable','Hair'][i],count=18)
            for j in (-1,1):
                lock([(s*(u+j*(2+k*.3)),t+k*.54*j,max(.044,v*.105),h+2.3*sin(k*.54)+2*j)
                      for k,(u,t,v,h) in enumerate(rows)],'HairSable' if j<0 else 'HairShade',
                     count=13,fine=True)
        lock([(s*66,74,3.1,4),(s*69,83,3.1,1.4),(s*70,92,2.2,-3),
              (s*70,101,.85,-5),(s*69,107,.03,-6)],'HairShade',count=11)
        for i in range(4):
            lock([(s*67,79,.32,4),(s*(68+1.8*i),86,.62,.14*i+1.4),
                  (s*(69+1.7*i),93,.52,1.2-i*.36),(s*(70+1.5*i),99+1.94*i,.045,-4.1)],
                 'Hair' if i%2 else 'HairSable',count=8,fine=True)

        # Flyaways curve across the temple in front of the swept locks.
        for j in range(5):
            w=.19+.13*(j%3)
            x=47+5.1*j+2.8*s
            h=13.5+1.6*cos(j*5+s)
            rows=[(x-21,24,.14,4),(x-6,45,w,10),
                  (x+6,61,w,h),(x+11,73+2.4*j,w,h+1),
                  (x+7,86+1.5*j,w,h*.45),(x+4,99-j*1.5,.08,0)]
            lock([(s*a,q,width,d) for a,q,width,d in rows],
                 'HairSable' if j%2 else 'Hair',count=13,fine=True)
        # A few longer wisps break the outline at the cheek and behind the ear.
        for j in range(4):
            a=48+3.6*j+1.8*s
            h=(11.4 if j<2 else 13.4)
            w=.22+.094*j
            q=121+8.6*sin(4*j+s)
            lock([(s*(a-9),50,.24,5),(s*(a-2),70,w,h),
                  (s*(a+1),84,w,h),(s*(a+1+j),99,w,h-2.4),
                  (s*(a-.3),q-6,w*.6,h-10),(s*(a-6),q,.05,h-17)],
                  'Hair' if j%2 else 'HairSable',count=12,fine=True)
        for j in range(5):
            a=96+13*j+2.2*s
            h=12.8+1.8*cos(j*5+s)
            w=.28+.09*(j%2)
            lock([(s*a,81,.25,4),(s*(a+3),101,w,h-.84),
                  (s*(a+4),118,w,h+1.6),(s*(a+1),133,w*.78,h+3.1),
                  (s*(a-3),142+4*sin(j+s),.04,h+2.4)],
                  'HairSable' if j%2 else 'Hair',count=13,fine=True)

    # Feathered fringe: broad at the crown, with a few narrow windows at the brows.
    fringe=[(-57,-49,10,99,-6),(-48,-41,8,93,-6),(-37,-32,7,87,-5),
            (-27,-24,6,83,-5),(-18,-16,5,85,-2),(-10,-11,4.2,82,-3),
            (-3,-4,3.4,84,1),(4,3,3.7,85,2),(13,16,5,85,7),
            (25,23,7.2,81,6),(34,31,6,85,6),(44,40,8,91,7),(57,49,9,101,6)]
    for i,(a,b,w,q,drift) in enumerate(fringe):
        q-=1.74+3.6*sin(i*2.31)**2
        if 30<=abs(a)<=49:q-=2.3
        h=7.4+1.86*sin(i*5.85)
        rows=[(a,1,w+4,1.2),(a*.91,22,w+4,h*.74),(a*.88,41,w+2,h),
              (b-.65*drift,57,w+.4,h+1.6),(b-.42*drift,68,w*(.72 if abs(a)>29 else .60),h+1.32),
              (b,q-4.6,w*(.37 if abs(a)>34 else .25),h*.66),(b+.55*drift,q,.043,h*.13)]
        lock(rows,['Hair','HairSable','Hair','HairShade','Hair'][i%5],count=20)
        for j in [-1,1]:
            off=j*(w*.54+.42)
            lock([(a*.94+off,39,.47,h),(b-.52*drift+off,57,.48,h+2.2),
                  (b-.45*drift+off,68,.43,h+1.9),(b+off,q-2.5,.29,h*.61+1.45),
                  (b+.66*drift+off,q+1+2.45*cos(i*5+j),.036,h*.23+1)],
                 'HairShade' if j<0 else 'HairSable',count=11,fine=True)

kiyone_bob()

def kiyone_silk():
    # The local crosshair of the backing comb tilts towards her left ear.
    pivot=V((47,132,45))
    angle=rad(22)
    normal=V((sin(angle),cos(angle),0))
    side=V((cos(angle),-sin(angle),0))
    up=V((0,0,1))
    def local(x,y,z):
        return (pivot+side*x+normal*y+up*z)*.001
    anchor=local(0,-13,0)
    joint("Bow","Head",anchor,anchor+up*.041)
    def pleat(mat,point,count=22,width=13):
        rings=[]
        across=[i/width*2-1 for i in range(width+1)]
        for i in range(count+1):
            t=i/count
            rings.append([point(t,v,.43) for v in across]+
                         [point(t,v,-.43) for v in reversed(across)])
        loft('Bow',mat,rings)
    def piping(mat,point,edge=1):
        def trim(t,v,h):
            return point(t,edge*(.967+.027*v),h*1.44)
        pleat(mat,trim,width=1)

    for sign in (1,-1):
        # Each loop is one continuous piece that turns back into the knot.
        profile_rows=[ # reach, outward depth, rise, half-width, angle of roll
           (5,8,0,13,0),(22,13,3,20,0),(49,17,9,28,0),
           (74,14,12,35,8),(88,10,14,36,29),(93,1,14,35,77),
           (91,-8,12,34,121),(82,-14,10,34,155),(65,-13,6,31,178),
           (43,-11,3,25,180),(22,-9,1,18,180),(5,-6,0,12,180)]
        def wing(t,v,thickness):
            x,y,z,h,turn=arc_value(profile_rows,t)
            u=x/93
            turn=rad(turn)
            fold=sin(5.2*v+.6+t)-.65*cos(5.5*v+.12*sign)-.14*sin(9*v+3*t)
            dr=thickness+fold*(5.4-2.9*u)-2*v*v
            return local(sign*(x*(.98+.035*sign)+(6.3*v-5*v*v)*u+dr*sin(turn)),
                         y+dr*cos(turn)-.04*x*u+5.2*sign*u*v,
                         z+v*h+u*(2.6-5*sign)+.75*sin(3.4*v+2*t))
        pleat('Ribbon',wing)
        piping('RibbonEdge',wing,1)
        piping('RibbonWine',wing,-1)
        # Below the knot the longer streamer turns towards the shoulder.
        path=([(5,4,-4,12,0),(29,4,-29,20,-15),(49,-6,-53,22,-38),
               (67,-27,-84,26,-26),(89,-45,-119,28,-38),
               (96,-56,-148,31,-41)] if sign>0 else
              [(5,3,-6,10,0),(27,9,-26,17,2),(42,9,-49,22,3),
               (52,13,-65,24,6),(56,10,-80,27,21),
               (62,6,-102,28,25)])
        def end(t,v,thickness):
            x,y,z,w,twist=arc_value(path,t)
            b=rad(twist)
            dr=thickness+sin(5*v+2*t-.62*sign)*(3.8+t)+.97*cos(7*v-t)+t*2*v
            return local(sign*(x+v*w*cos(b)-dr*sin(b)),y+v*w*sin(b)+dr*cos(b),
                         z+v*w*(.4-.24*t)+3.1*v*v-4.2*sin(3*v+1.3)*t**4)
        pleat('Ribbon',end,count=16,width=11)
        piping('RibbonEdge',end,1)
        piping('RibbonWine',end,-1)

    # Velvet backing, gathered knot and small gold four-point pin.
    gem('Bow','RibbonWine',local(0,-14,0),(.016,.012,.016),16,8)
    rings=[]
    for i,(z,w,h) in enumerate([(-17,9,9),(-15,13,14),(-9,15,16),(1,14,17),
                                 (8,14,16),(13,15,13),(17,11,10)]):
        rings.append([local(sin(a+.3)*w+z*.093,4+cos(a+.3)*h,z+.9*sin(a))
                      for a in [k*pi/10 for k in range(20)]])
    loft('Bow','Ribbon',rings)
    bar('Bow','Brass',local(0,19,.6),local(0,22,.6),.0103,.0097,20)
    bar('Bow','RibbonWine',local(0,22,.6),local(0,22.5,.6),.0084,.0081,20)
    slab('Bow','Brass',[local(x,22.3,.6+z) for x,z in
         [(0,7.9),(1.75,1.72),(6.1,0),(1.75,-1.72),
          (0,-7.9),(-1.75,-1.72),(-6.1,0),(-1.75,1.72)]],normal*.0012)

if profile["bow"]:
    part="Ribbon"
    kiyone_silk()
    part="Body"

# The tailored shell. Horizontal sections run from the flared skirt to the collar.
# Units are metres. Angle zero faces the chest, +pi/2 faces the left sleeve.
part='Body'
def cloth_value(table,t):
    if t<=table[0][0]:return table[0][1:]
    if t>=table[-1][0]:return table[-1][1:]
    for a,b in zip(table,table[1:]):
        if a[0]<=t<=b[0]:
            f=(t-a[0])/(b[0]-a[0])
            return tuple(x+(y-x)*f for x,y in zip(a[1:],b[1:]))

# A little extra ease over the ribs, then a long slope to the armhole.
# Values are height, offset of the spine, half width and half depth.
jacket_sections=[
    (.775,.040,.253,.192),(.804,.042,.243,.185),(.853,.051,.224,.163),
    (.870,.052,.217,.156),(.917,.041,.199,.146),(.980,.028,.170,.126),
    (1.017,.014,.148,.111),(1.050,.002,.138,.103),(1.077,-.008,.138,.105),
    (1.092,-.012,.144,.110),(1.106,-.017,.149,.114),(1.119,-.022,.152,.116),
    (1.146,-.033,.156,.120),(1.174,-.045,.162,.127),(1.202,-.057,.169,.133),
    (1.227,-.066,.173,.135),(1.246,-.072,.174,.132),(1.263,-.077,.175,.125),
    (1.282,-.083,.180,.116),(1.298,-.088,.180,.109),(1.313,-.093,.174,.102),
    (1.327,-.098,.160,.096),(1.340,-.103,.144,.088),(1.353,-.108,.120,.080),
    (1.361,-.111,.098,.073),(1.368,-.114,.077,.066),(1.374,-.116,.060,.058),
    (1.378,-.117,.049,.050)]
def dress(z,a,offset=0):
    y,w,d=cloth_value(jacket_sections,z)
    u,v=sin(a),cos(a)
    low=smooth(1.013,.754,z)
    pleat=low*(.006*sin(11*a+.8*low)+.003*cos(16*a-1.2*low))
    # The wrap is pulled from the left shoulder to the opposite hip.
    # Cut shallow compression folds above the belt and tension darts from
    # the armholes. Ease the face of the cloth over a soft winter lining.
    def bell(x):return math.exp(-x*x)
    front=max(0,v)
    h=z-1.128-.046*u-.012*sin(3*a)
    gather=(.0043*bell(h/.014)-.0029*bell((h+.016)/.009)
            +.0025*bell((h-.023)/.011))*front**2
    gather+=.0035*bell((z-1.117+.017*sin(4*a))/.018)*u*u
    h=z-1.201-.029*u*u-.008*sin(5*a)
    dart=front**2*(.008*bell((abs(u)-.42)/.33)*bell((z-1.227)/.057)
                    -.0035*bell((z-1.165-.028*u)/.017))
    dart+=u*u*front*(.009*bell(h/.018)-.005*bell((h+.019)/.011))
    p=offset+pleat+(dart+gather)*smooth(1.075,1.112,z)
    point=V(((w+p+.021*low*v*v)*u,y-(d+p+.021*low*u*u)*v,z))
    if BOARD and z<1.0:
        turn=Quaternion((0,0,1),rad(64-torso_yaw)*smooth(1.0,.873,z))
        point=origin+turn@(point-origin)
    return point

def tailored_coat():
    # A continuous ribbon between two edges of a curved panel.
    def band(b,m,fn,n=24,wrap=False):
        loops=range(n if wrap else n+1)
        rows=[[fn(i/n,u,v) for u,v in ((0,0),(1,0),(1,1),(0,1))] for i in loops]
        if not wrap:
            loft(b,m,rows)
            return
        shape(b,m,[p for row in rows for p in row],
            [(4*i+j,4*i+(j+1)%4,4*((i+1)%n)+(j+1)%4,4*((i+1)%n)+j)
             for i in loops for j in range(4)])

    def stitch(b,m,points,r=.00145,k=5):
        rows=[]
        for i,p in enumerate(points):
            n=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
            if not i: prev=n.orthogonal().normalized()
            q=(prev-n*prev.dot(n)).normalized()
            v=n.cross(q)
            rows.append([p+r*(q*cos(2*pi*j/k)+v*sin(2*pi*j/k)) for j in range(k)])
            prev=q
        loft(b,m,rows)

    S='Spine'
    start_shell=len(batches.get(part,[[]])[0])
    sections=68
    def hem(a):
        return .793+.055*max(0,cos(a))**2+.013*sin(a-.23)+.013*cos(3*a)
    def lower(a,t):
        return hem(a)+(.98-hem(a))*t
    def closed_row(fn):
        return [fn(2*pi*i/sections) for i in range(sections)]
    body=[closed_row(lambda a:dress(lower(a,t),a)) for t in (0,.08,.22,.42,.61,.8)]
    body+=[closed_row(lambda a:dress(z,a)) for z in sorted(
        {r[0] for r in jacket_sections if r[0]>=.98} |
        {1.088+i*.008 for i in range(26)})]
    loft(S,'Wool',body)
    for m,h0,h1,r in [('WoolShade',-.005,.005,.003),('PlumSilk',.004,.022,.0025),
                       ('Pollen',.024,.0265,.0028)]:
        def edge(t,u,v):
            a=t*2*pi
            return dress(hem(a)+h0+(h1-h0)*u,a,r-.007*v)
        band(S,m,edge,sections,True)
    # Inset side seams and the continuation of the crossing below the belt.
    for s in (-1,1):
        for m,d0,d1,r in [('WoolShade',-.036,.015,.0019),('Hakama',.015,.028,.0018)]:
            def dart(t,u,v):
                a=s*(.91-.19*sin(pi*t)+.18*t+d0+(d1-d0)*u)
                z=.986+.218*t
                return dress(z,a,r-.005*v)
            band(S,m,dart,39)
        a=1.44*s
        band(S,'Hakama',lambda t,u,v:dress(lower(a,t),a+u*.032,.002-.008*v),10)
    for m,k,w,r in [('WoolShade',0,.063,.005),('Pollen',.062,.011,.0054)]:
        def overlap(t,u,v):
            a=-.68+.038*t+k+u*w
            return dress(hem(a)+t*(1.032-hem(a)),a,r-.009*v)
        band(S,m,overlap,16)

    # Fitted knit underlayer and a tiny embroidered moon over the sternum.
    def knit(a,t,o):
        d=.007*max(0,cos(a))**2
        p=dress(1.371-d*.8,a)
        p.z-=.0006
        q=V((.052*sin(a),-.120-.053*cos(a),1.388-d))
        return p.lerp(q,t)+V((sin(a),-cos(a),0))*(o+.0017*sin(pi*t))
    for m,lo,hi,k in [('WoolShade',0,1,.0014),('Hakama',.862,.923,.0026)]:
        band(S,m,lambda f,u,v:knit(2*pi*f,lo+u*(hi-lo),k-.004*v),56,True)
    def chest(x,z,r):
        w=cloth_value(jacket_sections,z)[1]
        return dress(z,math.asin(x/w),r)
    def moon(th,width):
        a=rad(75+th*294)
        r=.016+.0036*width*sin(th*pi)**1.1
        return (.002+r*cos(a),1.313+r*sin(a))
    def crescent(t,u,v):
        x,z=moon(t*.952+.024,u)
        return chest(x,z,.0028-.004*v)
    band(S,'Pollen',crescent,24)
    def twinkle(x,z,r):
        outline=[chest(x+r*i,z+r*1.25*j,.0035) for i,j in [(0,1),(.25,.24),
            (1,0),(.25,-.24),(0,-1),(-.25,-.24),(-1,0),(-.25,.24)]]
        slab(S,'PearlLight',outline,(0,.0036,0))
    def orbit(t,u,v):
        a=rad(232-263*t)
        x=.029*cos(a)
        z=1.309+.008*cos(a)+.0039*sin(a)
        return chest(x,z+u*.0016,.0040-v*.005)
    band(S,'Pollen',orbit,32)
    twinkle(.007,1.323,.0072)
    twinkle(.024,1.331,.0035)
    # One folded strip runs from the obi up the chest, around the neck
    # and under the crossing. The inner edge hugs the nape. The outer
    # edge follows the decreasing shoulder slope, rolling over the yoke.
    # Stations: height, azimuth, width in radians, fall towards the sleeve.
    roll=[(1.066,-.860,.377,-.004),(1.102,-.666,.356,-.003),
          (1.145,-.440,.330,-.004),(1.188,-.245,.309,-.006),
          (1.228,-.080,.303,-.008),(1.265,.074,.300,-.010),
          (1.300,.193,.306,-.011),(1.329,.302,.267,-.014),
          (1.349,.397,.166,-.0175),(1.363,.590,.062,-.0205),
          (1.373,1.076,.038,-.014),(1.379,1.753,.01,-.017),
          (1.381,2.48,0,-.019),(1.382,pi,0,-.020)]
    # Preserve a fair line in the front view even where the section
    # radii taper quickly. Each pair describes the inside and outside
    # edges on one horizontal station from the bust to the nape.
    widths=[(.013,.068),(.032,.085),(.0445,.090),(.052,.0915),
            (.056,.093),(.058,.093),(.060,.095)]
    def facing(t,u,r):
        s=1 if t<=1 else -1
        q=1-abs(1-t)
        z,a,w,h=arc_value(roll,q)
        z+=h*u
        # The opposite end lies beneath the outer placket at the sternum.
        a=s*(a+w*u)
        lap=(.003+.0056*(s>0)*(1-smooth(.47,.57,q)))*smooth(.005,.065,q)
        turn=smooth(.59,.794,q)
        cushion=.0031*sin(pi*u)+.0013*sin(2*pi*u)**2
        level=(r+cushion+lap)*(.24+.76*smooth(1.087,1.113,z))
        p0=min(1.374,z)
        radial=level*(1-.40*turn)
        station=q*(len(roll)-1)
        if 5<station<11:
            inner,outer=arc_value(widths,(station-5)/6)
            width=cloth_value(jacket_sections,p0)[1]+radial
            fair=math.asin(min(.996,(inner+(outer-inner)*u)/width))
            k=smooth(5,6,station)*smooth(10.99,9.8,station)
            a=a*(1-k)+s*fair*k
        p=dress(p0,a,radial)
        p.z=z+turn*level*.76
        return p
    # Each ply has a turned edge. Around the neck the lining is visible
    # as a narrow pale crescent, bordered with silk and two threads.
    def binding(m,u0,u1,h):
        def point(t,u,v):
            layer=u0+(u1-u0)*u
            end=1.698+.056*layer
            return facing(t*end,layer,h-v*.006)
        band(S,m,point,102)
    for row in [('Pearl',.0,.19,.0007),('PlumSilk',.185,.242,.0008),
                ('Vermilion',.238,.483,.0009),('Pollen',.48,.528,.001),
                ('Hakama',.525,.765,.0006),('Wool',.764,.945,.0007),
                ('WoolShade',.944,1.,.0003)]:
        binding(*row)
    # Walk one closed section round the waist so every silk stripe and
    # gold thread shares vertices with the cloth that supports it.
    # u is measured across the width of the sash, h from the dress form.
    def obi(a,u,r):
        z=1.015+u*.077+.0045*sin(a-.36)+.003*cos(2*a+.4)
        return dress(z,a,r+.0016*sin(pi*u)**2)
    stripe=[(-.054,.006,'PlumSilk'),(-.046,.010,'PlumSilk'),(.016,.011,'Vermilion'),
            (.051,.012,'Vermilion'),(.104,.0125,'Pollen'),(.132,.01255,'Vermilion'),
            (.206,.013,'Vermilion'),(.245,.013,'PlumSilk'),(.287,.012,'PlumSilk'),
            (.385,.012,'PlumSilk'),(.475,.0135,'Pollen'),(.538,.0135,'PlumSilk'),
            (.623,.012,'PlumSilk'),(.711,.012,'PlumSilk'),(.758,.013,'Vermilion'),
            (.797,.013,'Vermilion'),(.866,.0125,'Pollen'),(.894,.0125,'Vermilion'),
            (.949,.012,'Vermilion'),(.983,.011,'PlumSilk'),(1.04,.010,'PlumSilk'),
            (1.051,.006,'PlumSilk'),(1.027,-.003,'PlumSilk'),(.775,-.003,'PlumSilk'),
            (.51,-.003,'PlumSilk'),(.22,-.003,'PlumSilk'),(-.035,-.003,'PlumSilk')]
    N=len(stripe)
    surface=[obi(i*2*pi/sections,u,h) for i in range(sections) for u,h,m in stripe]
    faces=[(i*N+j,i*N+(j+1)%N,((i+1)%sections)*N+(j+1)%N,((i+1)%sections)*N+j)
           for i in range(sections) for j in range(N)]
    shape(S,'PlumSilk',surface,faces)
    ids,_,slots=batches[part][2:]
    ids[-len(faces):]=[slots.index(m) for u,h,m in stripe]*sections
    q=obi(0,.51,.0155)
    axis=V((0,-1,-.417))
    for s in (-1,1):
        for side in (-1,1):
            stitch(S,'Pollen',[obi(s*.71*i/16,.51+side*.100*sin(pi*i/16),.0148)
                                for i in range(17)],.0016)
    bar(S,'WoolShade',q-axis*.004,q+axis*.004,.026,.025,24)
    bar(S,'Pollen',q+axis*.003,q+axis*.006,.024,.021,24)
    bar(S,'PlumSilk',q+axis*.006,q+axis*.007,.019,.018,24)
    blossom(S,q+axis*.009,.015,axis,'Pearl','Brass')
    # Gold stems, two open plum flowers and a bud along the left hem.
    def sprig(b,at,a0,t0,w,h):
        def leaf(u,v,r=.004):return at(a0+u*w,t0+h*v,r)
        stitch(b,'Pollen',[leaf(u,v) for u,v in [(0,0),(.08,.16),(.35,.32),(.45,.58),
                                                 (.71,.62),(.81,.76),(1,1)]],.00155)
        stitch(b,'Pollen',[leaf(u,v) for u,v in [(.35,.32),(.23,.56),(.08,.69)]],.00125)
        for u,v,size,mat in [(.49,.48,.018,'Vermilion'),(.045,.68,.013,'Pearl'),(.98,.93,.009,'Vermilion')]:
            p=leaf(u,v,.006)
            norm=(p-leaf(u,v,-.002)).normalized()
            blossom(b,p,size,norm,mat,'Pollen')
        for u,v in [(.7,.81),(.25,.09)]:
            gem(b,'Pollen',leaf(u,v),(.0035,.0035,.0035),7,4)
    sprig(S,lambda a,z,r:dress(hem(a)+z,a,r),.39,.035,.55,.112)

    # Let the hem stay on the hips during the torso swing. Markings and
    # embroidery share this same weight field, including the edges of panels.
    for i,p in enumerate(batches[part][0][start_shell:],start_shell):
        k=smooth(1.014,.89,p[2])
        if k>.00001:blends[(part,i)]=('Hips',k)

    for s,f in sides:
        upper,fore,hand='Arm'+f,'Forearm'+f,'Hand'+f
        a,e=map(V,bones[upper][1:])
        w,g=map(V,bones[hand][1:])
        up=V((0,0,1))
        # A single bias-cut sleeve. Start inside the yoke and turn the
        # underarm smoothly down to the elbow, without a separate cap.
        root=V((s*.059,-.095,1.301))
        arm_step=e-V((s*.178,-.089,1.255))
        fore_step=w-e
        bend=.34 if BOARD else .57
        span=1.5-bend
        # Cubic Bézier guides provide a smooth shoulder slope and meet
        # the elbow curve with the same tangent and speed on both sides.
        first=root+V((s*.230,.012,-.066))*span/3
        last=e-bend*arm_step
        second=last-arm_step*span/3
        def centre(t):
            if t<1-bend:
                q=(t+.50)/span
                p=1-q
                return p**3*root+3*p*q*(p*first+q*second)+q**3*last
            if t<1+bend:
                # Quadratic turn around the elbow. A longer bend for the
                # pole grip keeps the rings apart on the inside of the arm.
                q=(t-1+bend)/(2*bend)
                return e+bend*(fore_step*q*q-arm_step*(1-q)**2)
            return e+fore_step*(t-1)

        sections_arm=[(-.50,.034,.044),(-.39,.047,.059),(-.27,.054,.070),
                      (-.15,.059,.075),(0,.062,.075),(.12,.063,.073),
                      (.25,.062,.069),(.46,.058,.063),(.65,.056,.059),
                      (.82,.056,.058),(.98,.057,.058),(1.18,.058,.059),
                      (1.34,.058,.058),(1.50,.055,.056),(1.69,.052,.053),
                      (1.83,.050,.051),(1.86,.049,.050),(1.88,.045,.046),
                      (1.89,.038,.039)]
        lateral=V((s,0,0))
        def sleeve(t,ang,r=0):
            axis=(centre(t+.001)-centre(t-.001)).normalized()
            u=lateral.rotation_difference(axis)@up
            v=s*axis.cross(u)
            ca,sa=cos(ang),sin(ang)
            h,d=cloth_value(sections_arm,t)
            # Soft diagonal folds gather on the inside of the bent elbow.
            wavy=.00085*cos(4*ang+2*t)+.00050*sin(7*ang-2.1*t)
            q=t+.044*sa-.042*ca
            gather=math.exp(-((q-1.01)/.30)**2)
            wavy+=gather*(.65+.33*sa)*(.0031*sin(31*q)+.0013*cos(47*q))
            return centre(t)+u*(h+r+wavy)*ca+v*(d+r+wavy)*sa

        N=28
        stations=sorted(set([t for t,h,d in sections_arm]+[j/25 for j in range(-5,43)]))
        start_arm=len(batches[part][0])
        loft(upper,'Wool',[[sleeve(t,i*2*pi/N) for i in range(N)] for t in stations])
        # The shoulder blends into the spine, then the continuous cloth
        # bends through the elbow. The cuff moves with the whole forearm.
        for i,p in enumerate(batches[part][0][start_arm:],start_arm):
            t=stations[(i-start_arm)//N]
            if t<.50:
                k=smooth(.268,.123,s*p[0])
                if k>.00001:blends[(part,i)]=(S,k)
            else:
                k=smooth(.63,1.37,t)
                if k>.00001:blends[(part,i)]=(fore,k)

        # Follow the taper with woven red silk and two fine gilt borders.
        for m,t0,t1,r in [('WoolShade',1.692,1.849,.0020),
                          ('Vermilion',1.725,1.813,.0030),
                          ('Pollen',1.701,1.713,.0035),('Pollen',1.825,1.835,.0035)]:
            band(fore,m,lambda k,u,v:sleeve(t0+(t1-t0)*u,k*2*pi,r-.005*v),N,True)
        def stitch_point(ang,t,r):return sleeve(t,ang,r)
        sprig(fore,stitch_point,.15,1.368,1.52,.272)
        sprig(fore,stitch_point,-1.54,1.369,1.14,.280)

        # Recessed knit gauntlet tucks under the sleeve and into the glove.
        def tube(mat,lo,hi,r1,r2):
            along(hand,mat,e,w,lo,hi,r1,r2,24)
        tube('WoolShade',.838,1.040,.043,.036)
        tube('Hakama',.887,.917,.043,.042)
        tube('Pearl',.921,.941,.0418,.041)
        tube('Graphite',.945,1.039,.041,.038)
        tube('Pollen',.973,.983,.041,.0408)


        # Anatomical winter gloves. On skis the four finger pads curl around
        # the pole, with an opposed thumb extending across the index knuckle.
        forward=(g-w).normalized()
        grip_length=(g-w).length
        if BOARD:
            dorsal=(up-forward*forward.dot(up)).normalized()
            across=s*forward.cross(dorsal)
        else:
            # Point from little finger toward index finger.
            tip=V(bones['Pole'+f][2]) if profile['poles'] else g+V((s*.11,.5,-.89))
            toward=g-tip
            across=(toward-forward*toward.dot(forward)).normalized()
            dorsal=s*across.cross(forward)
        def local(x,y,z):
            return w+forward*x+across*y+dorsal*z
        knuckle=grip_length+(.002 if BOARD else .008)
        rise=.003 if BOARD else .029
        palm_rows=[(-.008,.039,.031,0),(.021,.041,.031,rise*.26),
                   (.048,.046,.029,rise*.66),(.073,.046,.024,rise*.94),
                   (knuckle,.043,.019,rise),(knuckle+.008,.036,.012,rise-.002)]
        loft(hand,'Graphite',[[local(x,b*cos(i*pi/8),c+d*sin(i*pi/8)) for i in range(16)]
                               for x,b,d,c in palm_rows])
        # Convex contrast leather backed with a skin of dark suede.
        def glove_pad(x,b,d,c):
            def point(i,r):
                t=pi*.16+i*pi*.68/8
                return local(x,(b+r)*cos(t),c+(d+r)*sin(t))
            return [point(i,.003) for i in range(9)]+[point(i,-.004) for i in reversed(range(9))]
        loft(hand,'Vermilion',[glove_pad(*row) for row in palm_rows[1:]])
        for i in [-1,0,1]:
            stitch(hand,'PlumSilk',[local(x,b*i*.31,c+(d+.0033)*(1-.048*abs(i)))
                                      for x,b,d,c in palm_rows[2:-1]],.0011)
        def finger(path,base,r):
            rings=[]
            for j,(x,y,z,scale) in enumerate(path):
                n=V(path[min(j+1,len(path)-1)][:3])-V(path[max(j-1,0)][:3])
                n.normalize()
                n=n.x*forward+n.y*across+n.z*dorsal
                a=(base-n*base.dot(n)).normalized()
                b=n.cross(a)
                rings.append([local(x,y,z)+r*scale*(a*cos(i*pi/4)+b*sin(i*pi/4)) for i in range(8)])
            loft(hand,'Graphite',rings)
        for i,length in enumerate([.066,.077,.082,.075]):
            y=(i-1.5)*.021
            if BOARD:
                path=[(knuckle+t*length,y*(1+t*.16),rise+z,r) for t,z,r in
                      [(-.14,0,1),(.17,0,1.06),(.35,-.003,1.02),(.56,-.009,1.04),
                       (.8,-.019,.95),(.94,-.029,.87),(1,-.033,.64),(1.025,-.036,.2)]]
            else:
                path=[(grip_length+x,y,z,r) for x,z,r in
                      [(-.012,.029,1),(.010,.028,1.02),(.021,.024,1),
                       (.033,.012,1.06),(.034,-.003,.99),(.027,-.018,.94),
                       (.014,-.025,.87),(.004,-.026,.62),(.002,-.026,.29)]]
            finger(path,across,.0114)
        if BOARD:
            path=[(.015,.022,0,1),(.032,.036,-.008,1.13),(.049,.048,-.018,.94),
                  (.068,.052,-.032,.85),(.081,.055,-.042,.66),(.086,.054,-.043,.26)]
        else:
            path=[(.012,.018,.002,1),(.028,.030,-.009,1.1),(.044,.042,-.018,1),
                  (.062,.047,-.024,.88),(.079,.045,-.026,.81),(.091,.036,-.027,.70),
                  (.094,.032,-.027,.31)]
        finger(path,dorsal,.016)
        p=local(.035,0,.034+rise*.52)
        bar(hand,'Pollen',p-dorsal*.004,p+dorsal*.002,.008,.007,10)

tailored_coat()

# A padded travel carrier follows the torso. Only the kitten's head
# turns, leaving the collar, forepaws and tail fastened to the carrier.
def fit_carrier():
    C,S='Cat','Spine'
    origin=V((0,.205,1.337))
    joint(C,S,origin,origin+V((0,0,.061)))
    def stroke(b,m,points,n=6):
        # Tapered cord with a transported frame, also used for fur and whiskers.
        centers=[V(p[:3]) for p in points]
        rings=[]
        for i,p in enumerate(centers):
            t=(centers[min(i+1,len(points)-1)]-centers[max(0,i-1)]).normalized()
            if not i:u=t.orthogonal().normalized()
            else:u=(u-t*t.dot(u)).normalized()
            v=t.cross(u)
            rings.append([p+points[i][3]*(u*cos(k*2*pi/n)+v*sin(k*2*pi/n)) for k in range(n)])
        loft(b,m,rings)

    # The back of the bag follows the wearer's leaning posture.
    def depth(z):return .251-.293*(z-.96)
    def p(x,y,z):return (x,y+depth(z),z)
    def shell(m,sections,n=20):
        def ease(t):return math.copysign(abs(t)**.45,t)
        loft(S,m,[[p(w*ease(sin(i*2*pi/n)),y+d*ease(cos(i*2*pi/n)),z)
                   for i in range(n)] for z,w,d,y in sections])
    shell('PackRed',[(.929,.119,.06,0),(.935,.139,.081,0),(.96,.15,.093,0),
        (1.003,.15,.093,0),(1.05,.147,.09,0),(1.15,.148,.092,0),(1.221,.15,.089,0),
        (1.237,.141,.083,0),(1.239,.123,.07,0)])
    # Padded cuff, dark interior, a reinforced leather heel and twin welts.
    shell('PackInk',[(.926,.109,.057,0),(.929,.128,.071,0),(.941,.145,.087,0),(.966,.152,.095,0),(.97,.146,.087,0)])
    shell('Brass',[(.959,.151,.094,0),(.961,.152,.095,0),(.963,.152,.0955,0)])
    shell('Wine',[(1.186,.146,.091,0),(1.195,.152,.096,0),(1.231,.155,.094,0),
                (1.249,.148,.091,0),(1.252,.128,.08,0)])
    shell('Cherry',[(1.199,.153,.096,0),(1.207,.155,.097,0),
                 (1.238,.156,.096,0),(1.248,.151,.093,0),(1.253,.136,.087,0)])
    shell('Brass',[(1.198,.1535,.097,0),(1.201,.155,.098,0),(1.203,.152,.096,0)])
    shell('Onyx',[(1.249,.133,.083,0),(1.255,.132,.082,0)])
    # Gusseted envelope pocket and folded flap with gold piping.
    shell('Wine',[(.983,.096,.021,.094),(.989,.113,.026,.096),(1.003,.121,.03,.098),
                  (1.106,.122,.031,.099),(1.132,.119,.028,.099),(1.135,.112,.019,.096)])
    shell('PackRed',[(.991,.106,.023,.103),(1.007,.12,.028,.104),(1.103,.122,.029,.104)])
    def flap(m,y,offset):
        stations=[(0,1.047,1.147),(.017,1.049,1.147),(.04,1.0575,1.147),
                  (.07,1.0685,1.147),(.097,1.0785,1.147),(.116,1.085,1.144),(.121,1.094,1.133)]
        sections=[(-x,a,b) for x,a,b in reversed(stations[1:])]+stations
        thickness=.006 if m=='Brass' else .026
        loft(S,m,[[p(x,y-.007*(x/.12)**2-d,z+offset)
                 for d,z in [(0,a),(0,b),(thickness,b),(thickness,a)]] for x,a,b in sections])
    flap('Brass',.139,-.004)
    flap('Cherry',.141,0)
    for sign in [-1,1]:
        for i in range(7):
            x=.034+.0114*i
            bar(S,'Coral',p(sign*x,.1415-.007*(x/.12)**2,1.052+.37*x),
                p(sign*(x+.007),.1415-.007*((x+.007)/.12)**2,1.0546+.37*x),.0009,n=4)
        a=p(sign*.098,.1365,1.118)
        gem(S,'Brass',a,(.005,.003,.005),8,3)
        # Leather side compression straps and brass sliders.
        loft(S,'PackInk',[[p(sign*(x+.0025*u),.017*v,z)
                    for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                    for z,x in [(.949,.146),(.978,.151),(1.045,.148),(1.18,.15),(1.204,.152)]])
        for x,y,z,w,d,h,m in [(.151,0,1.134,.006,.022,.017,'Brass'),
                 (.156,0,1.134,.003,.016,.012,'Wine'),(.159,0,1.133,.002,.018,.002,'Brass')]:
            box(S,m,p(sign*x,y,z),(w,d,h),.18)
        gem(S,'Brass',p(sign*.151,0,.989),(.003,.005,.005),8,4)
        for y in [-1,1]:
            stroke(S,'Cherry',[(*p(sign*x,y*d,z),.002) for x,d,z in [
                   (.12,.071,.948),(.131,.079,.968),(.13,.076,1.06),(.132,.078,1.18),(.132,.078,1.202)]],5)
    # The seal is a recessed four-point star on a dark enamel field.
    t=1.079
    for m,y1,y2,r1,r2 in [('PackInk',.133,.146,.033,.033),
            ('Brass',.146,.15,.032,.031),('Wine',.15,.151,.027,.027)]:
        k=len(batches['Companion'][0])
        bar(S,m,p(0,y1,t),p(0,y2,t),r1,r2,24)
        vertices=batches['Companion'][0]
        for i in range(k,len(vertices)):
            x,y,z=vertices[i]
            vertices[i]=(x,y+depth(z)-depth(t),z)
    loft(S,'Brass',[[p(.022*x,y,t+.024*z) for x,z in [(0,1),(.25,.26),(1,0),(.25,-.26),
                     (0,-1),(-.25,-.26),(-1,0),(-.25,.26)]] for y in (.15,.154)])
    gem(S,'Ice',p(0,.155,t),(.0035,.0015,.0045),8,3)

    # Two quilted pads bridge the small gap between the carrier and
    # Kiyone's curved back, leaving an air channel over the spine.
    for sign in (-1,1):
        def pad_ring(z,r):
            y,w,d=cloth_value(jacket_sections,z)
            rear=depth(z)-.070
            touch=y+d*math.sqrt(1-(.045/w)**2)
            if z<1.100:touch+=.011
            def soft(x):return math.copysign(abs(x)**.67,x)
            mid=(rear+touch)*.5
            return [(sign*(.051+r*.040*soft(cos(a))),
                     mid+(.5*(rear-touch)+.0035)*r*soft(sin(a)),z)
                    for a in [i*2*pi/20 for i in range(20)]]
        loft(S,'OnyxLight',[pad_ring(z,r) for z,r in [
            (1.009,.4),(1.018,.85),(1.036,1),(1.071,1),(1.095,.96),
            (1.11,1),(1.145,1),(1.170,.95),(1.186,1),(1.201,1),
            (1.212,.88),(1.219,.62),(1.222,.4)]])

    # Fit the straps to the sewn shell, including its asymmetrical folds.
    # Weight both to the spine so the webbing stays still as the arms swing.
    from mathutils.bvhtree import BVHTree
    xyz,faces,ids,_,slots=batches['Body']
    wool=BVHTree.FromPolygons(xyz,[f for f,m in zip(faces,ids)
        if slots[m]=='Wool'])
    def sample(p,ray,d=.04):
        q,n,_,_=wool.ray_cast(p+ray*d,-ray,d*2)
        if q is None:raise ValueError('Strap missed the jacket at '+str(p))
        return q,n if n.dot(ray)>0 else -n

    for sign in (-1,1):
        path=[]
        # Cast a fan of rays through the shoulder, then walk the chest and ribs.
        front=abs(dress(1.26,sign*.694).x)
        for i in range(22):
            a=rad(-78+i*8)
            x=.124+((front if a>0 else .108)-.124)*sin(a)**4
            centre=V((sign*x,-.084,1.26))
            path.append((*sample(centre,V((0,-sin(a),cos(a))),.23),.015))
        for z,a,w in [(1.247,.695,.0146),(1.233,.704,.014),(1.22,.726,.0135),
                      (1.207,.751,.013),(1.195,.788,.0125),(1.182,.84,.012),
                      (1.17,.901,.0115),(1.159,.995,.011),(1.15,1.10,.0105),
                      (1.142,1.21,.010),(1.136,1.33,.0095),(1.131,1.46,.0095),
                      (1.127,1.59,.0095),(1.123,1.72,.0095),(1.12,1.84,.0095)]:
            path.append((*sample(dress(z,sign*a),V((sign*sin(a),-cos(a),0))),w))
        # Beyond the jacket the straps run under tension into the pack seams.
        upper=V((sign*.092,.126,1.203))
        lower=V((sign*.147,depth(1.042),1.042))
        # Peel away at the tangent instead of cutting across a fold.
        while (upper-path[0][0]).dot(path[0][1])>.006:path.pop(0)
        while (lower-path[-1][0]).dot(path[-1][1])>.006:path.pop()
        path.insert(0,(upper,V((0,.74,.67)),.014))
        path.append((lower,V((sign,.055,0)),.010))
        # Lay both edges on the wool, then soften small changes of curvature.
        widths=[]
        for i,(q,n,w) in enumerate(path):
            p0,n0,_=path[max(0,i-1)]
            p1,n1,_=path[min(len(path)-1,i+1)]
            normal=(n0+2*n+n1).normalized()
            across=normal.cross(p1-p0).normalized()
            edges=[q+across*(s*w) for s in (-1,1)]
            if 0<i<len(path)-1:edges=[sample(e,normal)[0] for e in edges]
            widths.append((edges[0],q,edges[1],normal))
        # Turn the cut end around the rivet where the webbing joins the bag.
        left,q,right,n=widths[-1]
        tangent=(q-widths[-2][1]).normalized()
        for a in [rad(30),rad(60),rad(81)]:
            tip=q+tangent*(.009*sin(a))
            widths.append((tip+(left-q)*cos(a),tip,tip+(right-q)*cos(a),n))
        rings=[];welts=[[],[]]
        for i,row in enumerate(widths):
            lo=widths[max(i-1,0)];hi=widths[min(i+1,len(widths)-1)]
            if 1<i<len(path)-2:
                row=[v*.72+(u+w)*.14 for u,v,w in zip(lo,row,hi)]
            left,q,right,n=row
            def leather(t,h):
                return q.lerp(left if t<0 else right,abs(t))+n*h
            rings.append([leather(t,h) for t,h in [(-1,.0005),(-.88,-.0016),
                (.88,-.0016),(1,.0005),(1,.003),(.92,.0046),(.74,.005),
                (0,.0056),(-.74,.005),(-.92,.0046),(-1,.003)]])
            for welt,t in zip(welts,(-.80,.80)):welt.append((*leather(t,.00485),.00067))
            if abs(row[1].z-1.22)<.001:
                # Rounded antique brass slide with a recessed centre bar.
                u=(right-left).normalized()
                v=(hi[1]-lo[1]).normalized()
                base=q+n*.0063
                rim=[]
                for a,b,start in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
                    for j in range(4):
                        t=rad(start+30*j)
                        rim.append(base+u*(a*.0112+.003*cos(t))+v*(b*.005+.003*sin(t)))
                stroke(S,'Pollen',[(*x,.00145) for x in rim+[rim[0]]],6)
                bar(S,'Pollen',base-u*.0143,base+u*.0143,.00125,n=6)
        loft(S,'PackInk',rings)
        stroke(S,'PackRed',welts[0]+welts[1][::-1],5)
        gem(S,'Pollen',p(sign*.152,0,1.042),(.003,.0048,.0048),8,4)


    # The hooked tail, shoulders, paws, bright collar and raised bell.
    nodes=[(.058,.194,1.24,.011),(.124,.208,1.262,.015),
           (.165,.217,1.223,.016),(.175,.248,1.15,.017),
           (.178,.28,1.077,.018),(.205,.323,1.032,.019),
           (.241,.346,1.039,.018),(.264,.35,1.071,.016),
           (.259,.349,1.101,.013),(.247,.348,1.116,.009),(.242,.349,1.118,.002)]
    stroke(S,'Onyx',[arc_value(nodes,k/25) for k in range(26)],10)
    oval(S,'Onyx',[(1.232,0,.199,.062,.04),(1.259,0,.205,.077,.058),
                   (1.284,0,.211,.066,.056),(1.31,0,.209,.042,.047),(1.33,0,.206,.04,.041)],18)
    for sign in (-1,1):
        oval(S,'Onyx',[(1.216,.064*sign,.278,.012,.008),(1.221,.064*sign,.279,.019,.014),
            (1.235,.064*sign,.273,.02,.022),(1.251,.063*sign,.26,.021,.023),
            (1.265,.061*sign,.24,.023,.027),(1.27,.05*sign,.22,.023,.023),
            (1.273,.043*sign,.217,.014,.016)],16)
        for i in [-1,0,1]:
            gem(S,'Onyx',(.064*sign+i*.011,.282,1.225+.002*abs(i)),(.009,.013,.012),11,6)
    oval(S,'Cherry',[(1.27,0,.209,.071,.057),(1.274,0,.21,.076,.062),
                   (1.287,0,.21,.069,.06),(1.29,0,.21,.062,.051)],28)
    bar(S,'Brass',(0,.268,1.277),(0,.274,1.263),.003,n=8)
    gem(S,'Brass',(0,.274,1.256),(.011,.01,.012),14,7)
    bar(S,'Onyx',(0,.283,1.256),(0,.285,1.256),.0022,n=8)
    stroke(S,'Onyx',[(0,.284,1.256,.00085),(0,.2836,1.252,.00075),(0,.281,1.248,.0008)],6)
    # Curved cranium with paired whisker pads, a nasal bridge and two eye sockets.
    first=len(batches['Companion'][0])
    skull=[(-.056,-.002,.019,.025),(-.049,.004,.036,.036),(-.041,.004,.05,.046),
           (-.029,.002,.062,.054),(-.013,0,.071,.058),(.002,0,.075,.058),
           (.016,-.002,.072,.057),(.034,-.004,.062,.051),(.047,-.006,.046,.041),
           (.056,-.008,.025,.023),(.058,-.007,.01,.01)]
    def muzzle(x,z):
        def bulge(cx,cz,w,h):return math.exp(-(((abs(x)-cx)/w)**2+((z-cz)/h)**2))
        return (.015*bulge(.012,-.026,.015,.013)+.009*bulge(0,-.012,.011,.022)
               -.005*bulge(.029,.004,.016,.013)+.0025*bulge(.02,.023,.009,.01)
               +.009*bulge(.033,-.018,.022,.022)+.009*bulge(0,-.039,.019,.011))
    def surface(x,z):
        y,w,d=cloth_value(skull,z)
        c=math.sqrt(max(0,1-(x/w)**2))
        return y+d*c+c*c*muzzle(x,z)
    rows=[]
    for j in range(25):
        z,y,w,d=arc_value(skull,j/24)
        rows.append([(w*sin(a),y+d*cos(a)+max(0,cos(a))**2*muzzle(w*sin(a),z),z)
                     for a in [k*2*pi/48 for k in range(48)]])
    loft(C,'Onyx',rows)
    # Lightly ridged ear shells and their recessed pink-grey interiors.
    for sign in (-1,1):
        rows=[(.009,.047,-.006,.021,.015),(.025,.049,-.004,.028,.024),
              (.036,.05,-.004,.027,.021),(.055,.058,-.007,.021,.015),
              (.076,.067,-.012,.012,.009),(.088,.071,-.017,.005,.005),
              (.092,.072,-.019,.001,.001)]
        def ear_point(z,a,relief=0):
            x,y,w,d=cloth_value(rows,z)
            return (sign*(x+w*sin(a)),y+d*(cos(a)-.35*max(cos(a),0)**6)+.45*w*sin(a)+relief,z)
        loft(C,'Onyx',[[ear_point(z,2*pi*k/28) for k in range(28)] for z,*_ in rows])
        def ear_patch(m,depth,scale):
            # The pink lining follows the curved interior of each ear.
            data=[(.031,.65),(.034,.91),(.036,1),(.045,1),
                  (.055,1),(.066,.98),(.076,.86),(.081,.72),(.085,.41)]
            loft(C,m,[[ear_point(z,(i-6)*a*scale/6,depth) for i in range(13)]
                +[ear_point(z,(i-6)*a*scale/6,-.002) for i in reversed(range(13))] for z,a in data])
        ear_patch('OnyxLight',.00075,1.2)
        ear_patch('EarFelt',.00145,.796)
        # Fine ear furnishings and wisps along the jowls.
        for j in range(3):
            stroke(C,'OnyxLight',[(*ear_point(.034+.001*j,.9-.126*j,0),.0023),
                   (*ear_point(.039+.001*j,.6-.137*j,.0025),.0018),
                   (*ear_point(.047+.001*j,.25-.166*j,.006),.0001)],5)
        for j,(z,x,e) in enumerate([(-.006,.079,-.008),(-.012,.077,-.017),(-.017,.072,-.029),(-.024,.069,-.033)]):
            stroke(C,'Onyx',[(sign*.055,.006,z+.004,.012),
                   (sign*(x-.011),.009,z,.009),(sign*x,.01,e,.0005)],7)
        # Cornea and curved iris are layered into the facial surface.
        def eye_point(u,v,extra=0):
            x=sign*(.029+u*.016)
            z=.001+.0028*u+v*.0147
            y=surface(x,z)+.002+max(0,1-u*u-v*v)*.0075+extra
            return x,y,z
        def cornea(m,a,b,d,c=0,squint=False):
            def ring(radius,extra):
                points=[]
                for i in range(24):
                    angle=i*pi/12
                    u=sin(angle)*a*radius
                    v=cos(angle)*b*radius
                    if squint:v*=1-.19*u*u
                    points.append(eye_point(u,v+c,extra))
                return points
            loft(C,m,[ring(.89,d-.006),ring(1,d),ring(.91,d+.0003),ring(.65,d+.00033),
                         ring(.35,d+.00032),ring(.13,d+.00033)])
        cornea('OnyxDark',1.23,1.12,-.001,0,True)
        cornea('IrisAmber',1.03,1,0,0,True)
        cornea('IrisGold',.92,.89,.0006,-.04,True)
        cornea('OnyxDark',.576,.761,.0013,.041)
        for i in range(8):
            a=(i-3.5)*.155
            strength=.70 if i%2==0 else .75
            stroke(C,'IrisAmber',[(*eye_point(.83*cos(a),.80*sin(a)-.055,.001),.00053),
                     (*eye_point(strength*cos(a),.81*sin(a)-.055,.00095),.0001)],4)
        for x,z,w in [(-.36,.467,.0034),(.34,.19,.00125),(.08,-.57,.00075)]:
            gem(C,'Ice',eye_point(sign*x,z,.0018),(w,w*.6,w),10,5)
        for j in range(3):
            x=.014+.004*j;z=-.024-.003*j
            center=(x*sign,surface(x,z)-.0007,z)
            hairs=[(*center,.00048),(sign*.048,.071,z+.005-j*.004,.00046),
                       (sign*.078,.067,z+.01-j*.011,.00034),(sign*(.105-j*.004),.05,z+.007-j*.017,.00007)]
            stroke(C,'Whisker',[arc_value(hairs,k/9) for k in range(10)],5)
        lip=[(0,-.023,.00075),(.004,-.029,.001),(.01,-.031,.00084),(.019,-.027,.0003)]
        stroke(C,'OnyxDark',[(sign*x,surface(x,z)+.0009,z,w) for x,z,w in lip],6)
    loft(C,'EarFelt',[[(x,y,z) for x,z in [(-.008,-.017),(-.006,-.015),(.006,-.015),
                (.008,-.017),(.002,-.023),(0,-.024),(-.002,-.023)]] for y in (.063,.076)])
    for sign in (-1,1):
        gem(C,'OnyxDark',(sign*.004,.076,-.0185),(.0016,.0006,.0008),8,3)
    # Lift the gaze to the camera and keep the original pivot for the nod.
    tilt=Quaternion((1,0,0),rad(13))
    vertices=batches['Companion'][0]
    for i in range(first,len(vertices)):vertices[i]=origin+tilt@V(vertices[i])

if profile['cat']:
    part='Companion'
    fit_carrier()
    part='Body'

# Neck blends into the skull. The head turns independently of the jacket.
part="Body"
oval('Spine','Skin',[(1.335,0,-.106,.074,.067),(1.359,0,-.111,.055,.057),
    (1.383,0,-.117,.047,.047),(1.408,0,-.125,.046,.051),
    (1.432,0,-.134,.049,.058),(1.461,0,-.146,.056,.069)],36)

def place(key,anchor,dest,degrees):
    if key not in bones:return
    q=Quaternion((0,0,1),rad(degrees))
    def apply(p):
        span=V(p)-V(anchor)
        if key in ('Head','Bow','Lids'):
            # A taller crown, fuller cheeks and shorter jaw. Keep the same
            # local frame for eyelashes, ears and the backing of the knot.
            span.x*=1.508
            span.y*=1.343
            span.z*=1.488-.263*smooth(-.008,-.092,span.z)
        return V(dest)+q@span
    parent,a,e=bones[key]
    bones[key]=(parent,apply(a),apply(e))
    for xyz,_,_,weights,_ in batches.values():
        for j in weights.get(key,[]): xyz[j]=apply(xyz[j])

if BOARD:
    # Rotate the torso over the planted feet. Leave the gaze down the slope.
    for k in ('Spine','Arm.L','Arm.R','Forearm.L','Forearm.R','Hand.L','Hand.R','Cat'):
        place(k,origin,origin,torso_yaw)
    if 'Cat' in bones:
        a=bones['Cat'][1]
        place('Cat',a,a,-19)
eye_pivot=origin+Quaternion((0,0,1),rad(torso_yaw))@(eye_level-origin)
for k in ('Head','Bow','Lids'):
    place(k,(0,0,0),eye_pivot,head_yaw)

# Insulated trousers. Each leg is continuous across the knee. The flex area
# is blended between the two joints rather than intersecting rigid cylinders.
def snow_trousers(s,f):
    thigh,shin,foot='Thigh'+f,'Shin'+f,'Foot'+f
    a,k=map(V,bones[thigh][1:]);ankle=V(bones[foot][1])
    stations=[(.918,.070,.063),(.884,.096,.105),(.815,.106,.112),(.763,.104,.106),
        (.702,.099,.099),(.638,.088,.095),(.601,.083,.09),(.58,.086,.085),
        (.56,.081,.09),(.533,.078,.087),(.511,.076,.085),(.491,.075,.08),
        (.478,.078,.079),(.459,.076,.075),(.442,.08,.081),(.421,.079,.079),
        (.392,.079,.081),(.344,.075,.076),(.312,.072,.074),(.295,.075,.076),
        (.284,.073,.072),(.27,.078,.081),(.257,.08,.082),(.246,.076,.08),
        (.235,.077,.08),(.222,.08,.084),(.209,.081,.082),(.198,.078,.079)]
    yaw=rad(78 if BOARD else 0)
    def at(idx,angle,extra=0):
        z,w,d=stations[idx]
        t=(z-k.z)
        center=k.lerp(a,min(1,t/(a.z-k.z))) if t>0 else k.lerp(ankle,t/(ankle.z-k.z))
        amount=.022*math.exp(-(t/.06)**2)
        t0=(V((a.x,a.y,0))-V((k.x,k.y,0))).normalized()
        center+=amount*t0
        pleat=(.0021*sin(3*angle+z*23)+.0013*sin(angle*7-z*14)+
               .0028*sin(2*angle-idx*1.6)*math.exp(-((z-.504)/.102)**2))
        return center+Quaternion((0,0,1),yaw)@V(((w+pleat+extra)*sin(angle),
              -(d+pleat+extra)*cos(angle),.007*sin(angle+.78*idx)*(.45+abs(cos(angle)))))
    def sew(mat,rings):
        start=len(batches[part][0])
        loft(thigh,mat,rings)
        for idx,row in enumerate(rings):
            for j,p in enumerate(row):
                q=smooth(.592,.438,p.z)
                if q>.00001:blends[(part,start+idx*len(row)+j)]=(shin,q)
    sew('Twill',[[at(i,2*pi*j/24) for j in range(24)] for i in range(len(stations))])
    for mat,az,span,r in [('Ink',1.56,.158,.002),('Hakama',1.55,.085,.003),
                         ('Wine',1.60,.022,.004),('Brass',1.49,.012,.004)]:
        sew(mat,[[at(i,s*(az+v*span),u) for v,u in [(-1,-.006),(-1,r),(1,r),(1,-.006)]]
            for i in range(1,len(stations)-1)])
    for mat,i,j in [('Ink',23,27),('Hakama',23,24),('Wine',26,27)]:
        rows=[[at(idx,2*pi*v/24,dr) for v in range(24)]
                for idx,dr in [(i,-.006),(i,.003 if mat=='Ink' else .004),
                    (j,.003 if mat=='Ink' else .004),(j,-.006)]]
        sew(mat,rows)
        # The loft's inner discs intersect the pant leg by design.
    gem(shin,'Ink',V(k).lerp(ankle,.77),(.055,.055,.062),16,8)

for s,f in sides:
    part='Body'
    snow_trousers(s,f)
    foot='Foot'+f
    t=bones[foot][1]

    part='Equipment'
    ski='Ski'+f
    x=s*.151
    # A pitched boot cuff, a rounded toe and an articulated ankle pivot.
    def shell(material, rows):
        rim=[(-.4,-1),(.4,-1),(.83,-.84),(1,-.47),(.98,.61),(.76,.92),(.4,1),
             (-.4,1),(-.76,.92),(-.98,.61),(-1,-.47),(-.83,-.84)]
        loft(foot,material,[[(x+u*w,cy+v*d,z) for u,v in rim] for z,cy,w,d in rows])
    shell('Ink',[(.055,-.04,.074,.147),(.066,-.04,.081,.153),(.084,-.04,.081,.153)])
    shell('Steel',[(.078,-.04,.082,.153),(.089,-.04,.081,.151)])
    shell('Snow',[(.086,-.04,.079,.149),(.116,-.04,.08,.147),(.132,-.039,.078,.129),
                  (.173,-.011,.074,.106),(.218,-.023,.081,.092)])
    shell('Cherry',[(.182,-.014,.085,.099),(.218,-.031,.089,.101),(.228,-.034,.086,.098)])
    shell('Ink',[(.223,-.034,.082,.094),(.235,-.038,.078,.091)])
    # Gold clasp at the top, strap following the instep, contrasting heel spine.
    box(foot,'Brass',(x,-.129,.205),(.037,.011,.012))
    box(foot,'Wine',(x,-.139,.205),(.023,.003,.005))
    loft(foot,'Cherry',[[(x+u,y+v,z+dz+.69*v) for v,dz in [(-.016,-.011),(.016,-.011),
             (.016,.005),(-.016,.005)]] for u,y,z in
             [(-.083,-.114,.095),(-.077,-.129,.136),(-.051,-.127,.167),
              (.051,-.127,.167),(.077,-.129,.136),(.083,-.114,.095)]])
    slab(foot,'Brass',[(x+s*.018+u,-.127+v,.177+.69*v) for u,v in
        [(-.022,-.018),(.022,-.018),(.022,.018),(-.022,.018)]],(0,0,-.009))
    loft(foot,'Cherry',[[(x+u*w,y+v,z) for u,v in [(-1,-.021),(1,-.021),(1,0),(-1,0)]]
                       for y,z,w in [(.119,.083,.028),(.117,.116,.028),(.109,.14,.024),
                                   (.103,.18,.023),(.073,.224,.021)]])
    box(foot,'Brass',(x,.105,.172),(.025,.006,.007))
    bar(foot,'Cherry',(x+s*.068,.001,.141),(x+s*.082,.001,.141),.032,n=10)
    bar(foot,'Brass',(x+s*.081,.001,.141),(x+s*.086,.001,.141),.019,n=10)
    if BOARD:
        # Standardized local boot origin and stance angle. Bindings move with the board.
        box(foot,'Ink',(x,-.04,.046),(.086,.159,.011),.34)
        for y in (-.164,.084):
            box(foot,'Brass',(x,y,.059),(.079,.022,.010))
        loft(foot,'Ink',[[(x+dx*w,cy+dy,z) for dx,dy in [(-1,-.01),(1,-.01),(1,.007),(.77,.02),
                    (-.77,.02),(-1,.007)]] for z,w,cy in [(.055,.07,.111),(.118,.081,.117),(.21,.061,.084)]])
        box(foot,'Brass',(x,.115,.168),(.037,.008,.009))
        angle=rad(77 if s<0 else 98)
        yaw=Quaternion((0,0,1),angle)
        xyz=batches[part][0]
        for idx in batches[part][3][foot]:
            xyz[idx]=V(t)+yaw@(V(xyz[idx])-V((x,0,.131)))
    else:
        # Toe and heel latches are fixed to the ski. The boot stays on its foot bone.
        box(ski,'Ink',(x,-.036,.043),(.062,.211,.014))
        for y,d in [(-.191,-1),(.111,1)]:
            box(ski,'Steel',(x,y+.008*d,.051),(.069,.049,.015),.29)
            box(ski,'Ink',(x,y+.012*d,.074),(.063,.032,.016),.36)
            box(ski,'Cherry',(x,y+.005*d,.09),(.048,.027,.01),.42)
            box(ski,'Brass',(x,y+.044*d,.075),(.029,.003,.005))
        # Radiused tip and tail, slim waist and a dark, bevelled running surface.
        stations=[(-.867,.011,.14),(-.861,.039,.131),(-.842,.063,.108),
                  (-.811,.075,.077),(-.766,.08,.051),(-.71,.08,.036),
                  (-.64,.077,.03),(-.496,.071,.03),(-.318,.065,.03),(-.067,.06,.03),
                  (.18,.061,.03),(.404,.066,.03),(.556,.073,.03),(.623,.076,.03),
                  (.668,.076,.035),(.7,.07,.046),(.716,.056,.055),(.72,.039,.058)]
        for m,contour in [('Ink',[(-.93,-.03),(.93,-.03),(1,-.024),(1,-.016),(-1,-.016),(-1,-.024)]),
                          ('Cherry',[(-1,-.016),(1,-.016),(1,-.005),(.93,0),(-.93,0),(-1,-.005)])]:
            loft(ski,m,[[(x+u*w,y,z+v) for u,v in contour] for y,w,z in stations])
        for edge in [-1,1]:
            loft(ski,'Brass',[[(x+edge*w*u,y,z+v) for u,v in [(.78,-.004),(.86,-.004),
                            (.86,.0009),(.78,.0009)]] for y,w,z in stations[1:-1]])
        # Mirrored shooting moons on each lacquered deck. All inlays lie on its flat.
        for yc,d in [(-.547,-1),(.518,1)]:
            def inlay(m,points):
                slab(ski,m,[(x+s*u,yc+d*v,.029) for u,v in points],(0,0,.002))
            inlay('Brass',[(.024,.069),(-.004,.065),(-.029,.045),(-.041,.016),(-.042,-.014),
                           (-.031,-.044),(-.012,-.063),(.017,-.07),(.034,-.064),(.01,-.056),
                           (-.007,-.041),(-.016,-.016),(-.016,.011),(-.008,.037),(.007,.055)])
            inlay('Snow',[(.017,.044),(.025,.012),(.047,.003),(.025,-.005),
                          (.017,-.035),(.009,-.004),(-.01,.003),(.009,.013)])
            inlay('Snow',[(-.048,-.053),(-.021,-.081),(.018,-.093),(.047,-.074),
                          (.019,-.12),(-.018,-.11),(-.04,-.089)])
            inlay('Brass',[(-.032,-.114),(.016,-.133),(.032,-.126),(.012,-.154)])
            inlay('Snow',[(.009,-.169),(.018,-.19),(.009,-.226),(0,-.19)])
        if profile['poles']:
            pole='Pole'+f
            p,q=bones[pole][1:]
            # Tapered two-piece pole with flared grip, ferrules and a four-spoke basket.
            for m,i,j,u,v in [
                ('Steel',.046,.966,.014,.008),('Cherry',.233,.58,.015,.013),
                ('Brass',.224,.246,.016,.016),('Brass',.573,.593,.014,.014),
                ('Cherry',.617,.641,.013,.012),('Ink',-.129,.133,.027,.022),
                ('Cherry',-.167,-.123,.026,.033),('Brass',-.175,-.166,.018,.026),
                ('Brass',-.13,-.114,.032,.031),('Cherry',.11,.144,.028,.031),
                ('Brass',.143,.16,.025,.019),('Ink',.888,.952,.015,.02),
                ('Brass',.948,1,.014,.003)]:
                along(pole,m,p,q,i*.74 if i<.18 else i,j*.74 if j<.18 else j,u*.69,v*.69,10)
            axis=(V(q)-V(p)).normalized()
            u=axis.orthogonal().normalized()
            v=axis.cross(u)
            def point(t,r,i):
                a=i*pi/6
                return V(p).lerp(V(q),t)+r*(u*cos(a)+v*sin(a))
            shape(pole,'Ink',[point(t,r,i) for i in range(12)
                     for t,r in [(.905,.046),(.905,.056),(.923,.054),(.923,.043)]],
                  [(4*i+j,4*i+(j+1)%4,4*((i+1)%12)+(j+1)%4,4*((i+1)%12)+j)
                   for i in range(12) for j in range(4)])
            for i in [0,3,6,9]:
                bar(pole,'Cherry',point(.924,.007,i),point(.913,.05,i),.009,.006,5)
    # Reduce the width of the snow boot to anatomical scale.
    geo=batches[part][0]
    angle=(77 if s<0 else 98) if BOARD else 0
    q=Quaternion((0,0,1),rad(angle))
    for i in batches[part][3][foot]:
        local=q.inverted()@(V(geo[i])-V(t))
        local.x*=.89
        local.y*=.913
        geo[i]=V(t)+q@local
    part='Body'

if BOARD:
    part="Equipment"
    joint("Board","Root",(0,0,.018),(0,-.57,.018))
    B="Board"
    # Bottom meets the snow at z=0. Curved tips, sidecut and full-length metal edges.
    track=[(0,.182,.035),(.18,.184,.035),(.32,.188,.035),(.47,.202,.035),
         (.562,.209,.035),(.606,.21,.038),(.651,.207,.047),(.696,.198,.064),
         (.731,.181,.083),(.759,.158,.101),(.784,.122,.116),(.803,.079,.13),
         (.809,.049,.133),(.812,.016,.135)]
    sections=[(-y,w,z) for y,w,z in track[:0:-1]]+track
    for m,rim in [('Ink',[(-.974,-.035),(.974,-.035),(1,-.027),(1,-.015),(-1,-.015),(-1,-.027)]),
             ('Cherry',[(-1,-.015),(1,-.015),(1,-.006),(.96,0),(-.96,0),(-1,-.006)]),
             ('Wine',[(-.84,-.004),(.84,-.004),(.84,.0007),(-.84,.0007)])]:
        loft(B,m,[[(w*i,y,z+h) for i,h in rim] for y,w,z in sections])
    for s in (-1,1):
        for r,wid,m in [(.945,.028,'Snow'),(.868,.022,'Brass')]:
            loft(B,m,[[(s*w*(r+i*wid),y,z+h) for i,h in [(0,-.003),(1,-.003),(1,.001),(0,.001)]] for y,w,z in sections])
        # Lacquer tails, decorated with a crescent and falling stars.
        def crest(m,ps,h=.037):
            slab(B,m,[(s*u,s*(v+.466),h) for u,v in ps],(0,0,.0011))
        crest('Brass',[(.047,.084),(.003,.095),(-.045,.085),(-.079,.055),(-.095,.01),
            (-.088,-.043),(-.058,-.08),(-.011,-.096),(.032,-.09),(.059,-.075),
            (.02,-.075),(-.019,-.06),(-.045,-.028),(-.049,.012),(-.033,.049),(.002,.076)])
        for cx,cy,w in [(.024,.008,.047),(.104,-.041,.014),(-.073,-.092,.014),(.093,.068,.011)]:
            crest('Snow',[(cx+w*x,cy+w*z*1.28) for x,z in
              [(0,1),(.25,.24),(1,0),(.25,-.24),(0,-1),(-.25,-.24),(-1,0),(-.25,.24)]])
        for u,v in [(.133,-.065),(.122,.015),(-.13,-.04),(-.112,.067),(.084,-.076)]:
            bar(B,'Brass',(s*u,s*(.466+v),.035),(s*u,s*(.466+v),.038),.005,n=7)
        # Chevron follows the kick and joins the star at the flat.
        for y,w,c in [(.606,.023,'Snow'),(.643,.015,'Brass')]:
            def height(v):
                a,b=next((a,b) for a,b in zip(track,track[1:]) if a[0]<=v<=b[0])
                return a[2]+(v-a[0])/(b[0]-a[0])*(b[2]-a[2])
            loft(B,c,[[(s*x,s*(y+v+i),height(y+v+i)+h) for i,h in [(0,-.004),(w,-.004),(w,.002),(0,.002)]]
                       for x,v in [(-.169,0),(-.086,.032),(0,.045),(.086,.032),(.169,0)]])

# Shorten the limbs and torso together above the cuffs. Leave gear, stance,
# and the portrait in their own units. Update both meshes and rest joints.
def pose_point(label,p):
    p=V(p)
    if label not in ('Head','Bow','Lids'):
        p.z-=.099*max(0,p.z-.225)
    return p
for name_bone,(parent,head,tail) in bones.items():
    bones[name_bone]=(parent,pose_point(name_bone,head),pose_point(name_bone,tail))
for geo,_,_,skin_weights,_ in batches.values():
    for label,ids in skin_weights.items():
        for j in ids:
            geo[j]=pose_point(label,geo[j])

# Build armature and skin weights. Recalculate each closed shell outward.
data=bpy.data.armatures.new("SkiRig")
rig=bpy.data.objects.new(name+"_Rig",data)
sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for key,(parent,a,e) in bones.items():
    bone=data.edit_bones.new(key)
    bone.head=a
    bone.tail=e
    if parent: bone.parent=data.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")
data.display_type='STICK'
rig.show_in_front=False
for label,(verts,faces,ids,weights,slots) in batches.items():
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata(verts,[],faces)
    for m in slots: mesh.materials.append(mats[m])
    for p,i in zip(mesh.polygons,ids): p.material_index=i
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges), label
    bm.normal_update()
    for face in bm.faces: face.smooth=True
    for edge in bm.edges:
        edge.smooth = edge.calc_face_angle(0)<rad(44)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    if label=='Body':
        uv_layer=mesh.uv_layers.new(name='Surface')
        for loop in mesh.loops:
            k=(label,loop.vertex_index)
            uv_layer.data[loop.index].uv=face_uv.get(k,hair_uv.get(k,(0.,0.)))
    obj=bpy.data.objects.new(label,mesh)
    sc.collection.objects.link(obj)
    obj.parent=rig
    obj.modifiers.new("Rig","ARMATURE").object=rig
    for b,idx in weights.items():
        obj.vertex_groups.new(name=b).add(idx,1,'REPLACE')

    for (batch,i),(bone,influence) in blends.items():
        if label!=batch:continue
        group=obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
        base=obj.vertex_groups[mesh.vertices[i].groups[0].group]
        if influence>.99999:
            base.remove([i])
            group.add([i],1.,'REPLACE')
        else:
            base.add([i],1-influence,'REPLACE')
            group.add([i],influence,'REPLACE')
    assert all(1<=len(v.groups)<=2 and abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in mesh.vertices)
    obj.select_set(True)

# In-place two-second carve cycle, solved to keep both boots attached.
def key_rot(b,axis,angle,frame):
    if b not in bones:return
    key_q(b,Quaternion(axis,rad(angle)),frame)
def key_q(b,q,frame):
    pb=rig.pose.bones[b]
    pb.rotation_mode='QUATERNION'
    rest=pb.bone.matrix_local.to_quaternion()
    pb.rotation_quaternion=rest.inverted() @ q @ rest
    pb.keyframe_insert(data_path="rotation_quaternion",frame=frame,group=b)
def key_translation(b,offset,frame):
    pb=rig.pose.bones[b]
    pb.location=pb.bone.matrix_local.to_quaternion().inverted() @ offset
    pb.keyframe_insert(data_path="location",frame=frame,group=b)

for frame in range(49):
    t=2*pi*frame/48
    lean=sin(t)
    if BOARD:
        shift=V((.021*lean,.012*sin(2*t),-.022*lean*lean))
        key_translation('Hips',shift,frame)
        # Analytic two-link IK. Retain the pole direction nearest the rest bend.
        for s,f in sides:
            _,a,k=bones['Thigh'+f]
            a,k=V(a),V(k)
            p=V(bones['Foot'+f][1])
            u,v=(k-a).length,(p-k).length
            h=a+shift; axis=(p-h).normalized(); d=(p-h).length
            assert abs(u-v)<d<u+v
            mid=(d*d+u*u-v*v)/(2*d)
            pole=k-h; pole=(pole-axis*axis.dot(pole)).normalized()
            knee=h+axis*mid+pole*math.sqrt(u*u-mid*mid)
            upper=(k-a).rotation_difference(knee-h)
            lower=(p-k).rotation_difference(p-knee)
            key_q('Thigh'+f,upper,frame)
            key_q('Shin'+f,upper.inverted()@lower,frame)
            key_q('Foot'+f,lower.inverted(),frame)
    key_rot('Spine',(0,1,.26), (5.6 if BOARD else 4.6)*lean,frame)
    key_rot('Head',(0,1,.14),-3.6*lean,frame)
    key_rot('Cat',(0,0,1),11*sin(t-.5),frame)
    key_rot('Bow',(1,.1,0),3.2*sin(2*t-.28),frame)
    for s,f in sides:
        key_rot('Arm'+f,(0,1,.3),(-6 if BOARD else -4)*lean,frame)
        key_rot('Forearm'+f,(1,0,0), (7 if BOARD else 3)*s*lean,frame)
        key_rot('Pole'+f,(1,0,0),-3*s*lean,frame)
# The local Y axis of this bone is vertical. A rapid blink on the return.
pb=rig.pose.bones['Lids']

# Only the eyelid region of the mesh collapses at the blink.
for frame,openness in [(0,1),(30,1),(31,.84),(32,.39),(33,.029),(34,.029),(35,.35),(36,.87),(37,1),(48,1)]:
    pb.scale=(1,openness,1)
    pb.keyframe_insert(data_path="scale",frame=frame,group='Lids')
for fc in getattr(rig.animation_data.action, "fcurves", ()):
    for p in fc.keyframe_points:p.interpolation='LINEAR'

rig.animation_data.action.name="Glide"
sc.frame_set(0)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.color_type='TEXTURE'
            space.overlay.show_overlays=False
            space.region_3d.view_location=(0,-.04,.79)
            space.region_3d.view_distance=3.2
            space.region_3d.view_rotation=V((-.43,1,-.32)).to_track_quat('-Z','Y')
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+".blend")),compress=True)
status=bpy.ops.export_scene.gltf(filepath=str(out/(name+".glb")),export_format='GLB',
    export_armature_object_remove=True,export_yup=True,export_skins=True,export_animations=True,export_animation_mode='ACTIONS',
    export_force_sampling=True,export_frame_range=True,export_cameras=False,export_lights=False,
    export_materials='EXPORT',export_texcoords=True,export_normals=True)
assert "FINISHED" in status
print("Built",name,len(bones),"bones",out)
