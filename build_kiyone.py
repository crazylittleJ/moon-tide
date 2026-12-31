"""Kiyone • snow dream. Rigged board or skis. Blender 4.3.2, no external assets.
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

# Rest stance already flexed. Keep ski contact fixed during the glide loop.
bones={}
def joint(k,p,a,e):
    bones[k]=(p,a,e)
joint("Root",None,(0,0,0),(0,0,.14))
joint("Hips","Root",(0,.054,.49),(0,.01,.615))
joint("Spine","Hips",(0,.01,.615),(0,-.104,.83))
joint("Head","Spine",(0,-.104,.83),(0,-.15,1.35))
if profile["bow"]: joint("Bow","Head",(.095,.218,1.216),(.095,.222,1.359))
if profile["cat"]: joint("Cat","Spine",(0,.277,.738),(0,.285,.961))
sides=[(1,'.L'),(-1,'.R')]
for s,f in sides:
    hip=(.095*s,.054,.506)
    knee=(.136*s,-.094,.325)
    boot=(.151*s,0,.131)
    shoulder=(s*.155,-.071,.768)
    elbow=(s*.31,-.043,.594)
    hand=(s*.43,-.244,.582)
    if BOARD:
        hip=(-.069+.095*s*cos(rad(67)),.095*s*sin(rad(67)),.466)
        knee=(.115,s*.212,.319)
        boot=(-.038,s*.242,.131)
        elbow=(s*.356,.039 if s>0 else .03,.62 if s<0 else .596)
        hand=(s*.576,-.048 if s>0 else .067,.675 if s<0 else .637)
    joint("Thigh"+f,"Hips",hip,knee)
    joint("Shin"+f,"Thigh"+f,knee,boot)
    if BOARD:
        yaw=Quaternion((0,0,1),rad(77 if s<0 else 98))
        joint("Foot"+f,"Shin"+f,boot,V(boot)+yaw@V((0,-.16,-.02)))
    else:
        joint("Foot"+f,"Shin"+f,boot,(s*.151,-.16,.111))
        joint("Ski"+f,"Foot"+f,(s*.151,0,.034),(s*.151,-.42,.034))
    joint("Arm"+f,"Spine",shoulder,elbow)
    joint("Forearm"+f,"Arm"+f,elbow,hand)
    joint("Hand"+f,"Forearm"+f,hand,V(hand)+V((s*.045,-.07,-.005)))
    if profile["poles"]: joint("Pole"+f,"Hand"+f,hand,(s*.565,.436,.059))

def arc_value(nodes,f):
    # Interpolating spline through the control points.
    p=min(1.,max(0.,f))*(len(nodes)-1)
    i=min(len(nodes)-2,int(p))
    r=p-i
    a,b,c,d=(nodes[min(len(nodes)-1,max(0,j))] for j in [i-1,i,i+1,i+2])
    return [b0+.5*r*((c0-a0)+r*((2*a0-5*b0+4*c0-d0)+r*(3*(b0-c0)+d0-a0)))
            for a0,b0,c0,d0 in zip(a,b,c,d)]

# A continuous face from the neck to the forehead. Densify the sections
# around the mouth and nose, and keep the back of the head economical.
H='Head'
skull=[(.823,-.15,.065,.10),(.841,-.161,.128,.151),(.877,-.163,.213,.206),
       (.925,-.163,.274,.242),(.98,-.158,.303,.263),(1.05,-.156,.322,.277),
       (1.14,-.15,.327,.281),(1.225,-.15,.318,.272),(1.31,-.15,.279,.239),
       (1.38,-.15,.201,.19),(1.416,-.15,.105,.09)]
steps=[2,3,7,11,7,5,3,2,1,1]
face_rows=[arc_value(skull,(i+j/count)/len(steps)) for i,count in enumerate(steps)
           for j in range(count)]+[skull[-1]]

def relief(x,z):
    # Signed depths in metres. Paired forms are mirrored about the centre.
    def swell(x0,z0,w,h):
        return math.exp(-(((abs(x)-x0)/w)**2+((z-z0)/h)**2))
    jaw=.029*swell(0,.876,.136,.056)+.016*swell(0,.926,.090,.048)
    cheekbone=.029*swell(.175,.961,.091,.056)
    socket=.007*swell(.121,1.136,.092,.035)-.012*swell(.129,1.051,.076,.057)
    bridge=.017*swell(0,1.004,.046,.065)
    tip=.024*swell(0,.976,.027,.021)+.005*swell(.021,.969,.015,.012)
    lips=.004*swell(0,.927,.027,.009)+.006*swell(0,.912,.028,.009)
    smile=-.002*swell(.034,.931,.012,.011)
    return jaw+cheekbone+socket+bridge+tip+lips+smile

half=[0,1.2,2.4,3.6,5,6.5,8,10,12,15,18,21,24,27,30,33,36,39,43,47,52,58,
      65,72,80,90,102,116,132,148,164,180]
angles=[rad(a) for a in half+[-a for a in half[-2:0:-1]]]
loft(H,'Skin',[[(x,y-d*cos(a)-relief(x,z)*max(0,cos(a))**2,z)
                for a in angles for x in [w*sin(a)]] for z,y,w,d in face_rows])

def cheek(x,z):
    # Share the surface with the facial linework and the highlights.
    a,b=next((a,b) for a,b in zip(face_rows,face_rows[1:]) if a[0] <= z <= b[0])
    t=(z-a[0])/(b[0]-a[0])
    y,w,d=(a[i]*(1-t)+b[i]*t for i in (1,2,3))
    front=math.sqrt(max(0,1-(x/w)**2))
    return y-d*front-relief(x,z)*front**2

def patch(b,m,cx,cz,w,h,depth,thickness=.003,n=20):
    def ring(k,extra):
        return [(x,cheek(x,z)-depth-extra,z) for i in range(n)
            for x,z in [(cx+w*k*cos(2*pi*i/n),cz+h*k*sin(2*pi*i/n))]]
    loft(b,m,[ring(.96,-.006),ring(1,0),ring(.76,.75*thickness),ring(.4,thickness),ring(.12,thickness*1.1)])
E='Lids'
joint(E,H,(0,-.41,1.045),(0,-.41,1.125))
def brush(b,m,points,depth):
    # Narrow convex strips for calligraphic facial linework on the curved skin.
    rings=[]
    for j,(x,z,w) in enumerate(points):
        prev=points[max(0,j-1)]
        nxt=points[min(j+1,len(points)-1)]
        nx,nz=nxt[1]-prev[1],prev[0]-nxt[0]
        k=w/math.hypot(nx,nz)
        rings.append([(u,cheek(u,v)-depth+h,v) for i,h in
                      [(-1.,0),(0.,-.0007),(1.,0),(.91,.0024),(-.91,.0024)]
                      for u,v in [(x+i*nx*k,z+i*nz*k)]])
    loft(b,m,rings)

for s,_ in sides:
    def stroke(b,m,ps,depth):
        brush(b,m,[(s*u,v,w) for u,v,w in ps],depth)
    # Two overlapping iris tones frame the dark pupil. Clip the top
    # of each oval visually under the arched upper lash.
    first_eye=len(batches[part][0])
    x=.129*s
    patch(E,'Ice',s*.132,1.045,.071,.069,.003,.002,28)
    patch(E,'Lash',x,1.043,.055,.073,.007,.003,28)
    patch(E,'Iris',x,1.039,.049,.065,.011,.002,24)
    patch(E,'Honey',x,1.018,.0445,.042,.014,.002)
    patch(E,'Iris',x,1.035,.0435,.043,.016,.001)
    patch(E,'Lash',x,1.061,.042,.052,.018,.001)
    patch(E,'Lash',x,1.036,.0275,.044,.020,.001)
    patch(E,'IrisGold',x+.014*s,.988,.011,.004,.018,.002,14)
    patch(E,'IrisGold',x-.019*s,.992,.006,.004,.018,.002,12)
    patch(E,'EyeLight',x-.020,1.076,.013,.014,.023,.001,20)
    patch(E,'EyeLight',x-.002,1.088,.0043,.0043,.024,.001,12)
    patch(E,'Snow',x+.027,1.011,.0075,.0075,.022,.001,14)
    stroke(E,'Lash',[(.059,1.067,.0009),(.067,1.083,.0035),(.084,1.1,.0067),(.104,1.109,.0087),
           (.124,1.113,.0095),(.144,1.112,.01),(.163,1.106,.0103),(.178,1.097,.010),
           (.188,1.084,.009),(.194,1.067,.006),(.196,1.049,.002),(.196,1.041,.0004)],.025)
    stroke(E,'Lash',[(.167,1.102,.007),(.184,1.095,.01),(.20,1.097,.0054),(.215,1.106,.0005)],.0255)
    stroke(E,'Lash',[(.183,1.083,.005),(.197,1.083,.0039),(.207,1.088,.0005)],.024)
    stroke(E,'Iris',[(.176,1.0,.0003),(.186,1.006,.002),(.193,1.014,.0014),(.197,1.022,.0004)],.008)
    # Give every iris layer the same lens and taper the lashes into the
    # eye sockets. The whole lens still closes on the Lids bone.
    for j in range(first_eye,len(batches[part][0])):
        px,py,pz=batches[part][0][j]
        front=cheek(px,pz)
        radius=((abs(px)-.130)/.084)**2+((pz-1.046)/.087)**2
        lens=.018*max(0,1-radius)**1.5
        gap=.49-.32*min(1,radius**3)
        batches[part][0][j]=(px,front+(py-front)*gap-.002-lens,pz)
    # This line is covered by the lens until the blink.
    stroke(H,'Lash',[(.071,1.045,.0004),(.081,1.04,.0022),(.106,1.037,.0038),
           (.129,1.036,.0046),(.152,1.037,.0047),(.175,1.04,.0038),(.190,1.05,.0007)],.0014)
    stroke(H,'Hair',[(.075,1.144,.0007),(.101,1.153,.0041),(.127,1.157,.0054),(.154,1.155,.004),
                         (.186,1.146,.0004)],.004)
    # Light peach cheek tint and three fine blush strokes.
    patch(H,'SkinShade',s*.192,.955,.046,.014,.002,.001,20)
    patch(H,'BlushShade',s*.192,.955,.033,.009,.0035,.0007,20)
    for a in (.18,.192,.204):
        stroke(H,'Blush',[(a-.004,.949,.0006),(a,.955,.0016),(a+.004,.961,.0007)],.0057)
    # Projecting ear helix and a pink concha just forward of the tucked hair.
    gem(H,'Skin',(s*.308,-.179,1.026),(.054,.049,.067),24,10)
    gem(H,'SkinShade',(s*.352,-.188,1.024),(.010,.032,.043),18,8)
    gem(H,'BlushShade',(s*.360,-.187,1.028),(.0035,.022,.030),14,8)
    gem(H,'Skin',(s*.362,-.204,1.014),(.004,.014,.022),12,6)
brush(H,'Iris',[(-.033,.928,.0004),(-.026,.9247,.002),(-.021,.923,.0025),
                (-.012,.921,.0029),(0,.920,.003),(.012,.921,.0029),(.021,.923,.0026),
                (.026,.925,.0019),(.033,.929,.0004)],.0012)
# Reflected snow on the nose.
patch(H,'Snow',-.004,.982,.005,.003,.0006,.0003,12)
patch(H,'SkinShade',0,.962,.008,.0025,.0009,.0004,14)

# Half-up bob. Coordinates run around a fitted scalp: a=0 at the forehead,
# t=0 at the part, 90 at the temples. The free ends tuck in at the nape.
def scalp(a,t,d=0):
    t0=min(90,t)
    u=rad(a)
    q=rad(t0)
    l=max(0,(t-90)/52)
    w=(.351+.002*cos(u))*sin(q)+.005*sin(pi*l)-.024*l**3
    r=(.334-.034*max(0,cos(u))**3)*sin(q)+.006*sin(pi*l)-.021*l**3
    return V(((w+d*sin(q))*sin(u)+.008*cos(q)**2,
              -.135+.036*cos(q)**2+.019*l*l-(r+d*sin(q))*cos(u),
              1.138+(.345+d*(1-.55*cos(q)**6))*cos(q)-l*.322))

def hair_lock(rows,mat='Hair',sideways=False,n=4,steps=10,shine=None):
    # Each section is a gently rounded closed lens. Varying lifts, curved
    # section widths and fine tips keep strands distinct at profile angles.
    def point(f,j,off=0):
        a,t,w,d=arc_value(rows,f)
        w=max(.065,w)
        arch=min(1,w/4)
        h=d+off-.009*arch*j*j
        return scalp(a if sideways else a+w*j,t+w*j if sideways else t,h)
    rings=[]
    for k in range(steps+1):
        f=k/steps
        w=arc_value(rows,f)[2]
        thick=min(.033,max(.003,.004+abs(w)*.002))
        rings.append([point(f,2*j/n-1) for j in range(n+1)]+
                     [point(f,j,-thick) for j in (.82,0,-.82)])
    loft(H,mat,rings)
    if shine:
        for c,f,w,p,l in shine:
            # Little painted islands of reflected sky, tapered at both ends.
            loft(H,c,[[point(f+q*w,p+x*l*g,offset) for x,offset in
                       [(-1,.0019),(0,.0028),(1,.0019),(.85,-.004),(-.85,-.004)]]
                       for q,g in [(-1,.1),(-.55,.75),(.01,1),(.6,.68),(1,.05)]])

# Inner cap is continuous. Cut away the sides at ear level for a half-up shape.
gem(H,"Hair",(.008,-.099,1.457),(.112,.115,.032),36,9)
def bottom(a):
    return arc_value([(k,) for k in (69,69,69,72,84,92,92,129,130,130,131,130,130)],
                     abs(a)/180)[0]
cap=[[scalp(a,(1-k/15)*.7+bottom(a)*k/15,-.003) for a in range(-180,180,5)]
     for k in range(16)]
# Ring back up inside, avoiding a solid polygon across the face.
cap+= [[scalp(a,(1-k/9)*bottom(a)+k/9*.74,-.051) for a in range(-180,180,5)]
       for k in range(10)]
loft(H,'Ink',cap)

# The back underlayer is separated into curved locks, several at different
# depths on each side. Their tips reach the neck rather than forming a hard rim.
for s,_ in sides:
    for i,(a,h,z,shift) in enumerate([(99,8,134,-2),(112,12,141,-6),(126,12,137,-8),
                                      (140,12,142,-5),(155,11,139,-2),(170,12,138,3),
                                      (180,10,142,4)]):
        if i==6 and s<0: continue
        d=.015+.003*sin(7*a+s*2.1)
        z+=1.5*sin(5*i+s)
        hair_lock([(s*x,t,w,h0) for x,t,w,h0 in [
            (a+5,49,h,.004),(a+4,75,h+.7,d),(a,96,h+.5,d+.002),
            (a-1,115,h,d+.006),(a+shift*.53,z-6,h*.74,d+.001),
            (a+shift,z,.36,d-.009)]],['Hair','Indigo','Hair','Espresso'][i%4],steps=12,
            shine=None)
        if i in [1,2,4,5]:
            hair_lock([(s*(a-3),90,2,.02),(s*(a-6),119,3.7,.028),
                       (s*(a-9),z-4,2.5,.032),(s*(a-9),z+3,.15,.037)],
                       'Indigo' if i%2==0 else 'Espresso',n=3,steps=8)
# Crown channels frame the part and fall diagonally into the rear knot.
for s,_ in sides:
    for j in range(6):
        a=82+17.6*j
        mat=['Espresso','Hair','Indigo','Hair','Espresso','Hair'][j]
        hair_lock([(s*a,1,18,.005),(s*(a-.7),21,12,.011),
                   (s*a,39,11,.012),(s*(a+.9),58,11,.011),
                   (s*(a+1),76,10,.011),(s*(a+4),85,.3,.005)],mat,steps=10)
    # Swept side locks follow the skull and turn in at the tie.
    for i,(start,tie,lift) in enumerate([(18,66,.022),(33,69,.026),(47,73,.030),
                                     (61,76,.033),(74,79,.036)]):
        a0=27+start*.28
        a1=(166 if s>0 else 194)
        glint=[]
        hair_lock([(s*a0,start,6,lift-.014),(s*66,start+4,9.7,lift),
                   (s*89,start+10-i*.8,9.4,lift),(s*111,start+14-i*.75,8.7,lift-.002),
                   (s*136,(start+tie)*.5+8,7.3,lift-.001),
                   (s*a1,tie,3+i*.22,lift-.004)],['Hair','Espresso','Hair','Indigo','Hair'][i],
                   sideways=True,n=5,steps=17,shine=glint)
    hair_lock([(s*66,81,1,.019),(s*83,86,3,.031),(s*102,87,2.75,.029),
               (s*130,86,1.56,.029),(s*157,82,.4,.019)],'Espresso',True,n=3)
    # Follow the upper edge of the ear with a fine, upswept section.
    hair_lock([(s*64,76,3,.01),(s*77,89,5.3,.022),(s*88,93,5.1,.024),
               (s*106,93,4,.026),(s*132,89,2.1,.021),(s*152,84,.25,.02)],
               'Indigo',True,n=4,steps=13)
    hair_lock([(s*84,85,3,.006),(s*94,95,4.4,.003),(s*93,106,3.7,.01),
               (s*92,119,3.2,.016),(s*93,136,.22,.01)],'Hair',n=3,steps=9)
    # Two cheek-framing pieces in front of each ear, a fine separated wisp
    # and a broken edge curling behind the jaw.
    for j,(t,dx) in enumerate([(136,0),(128,-6),(140,8)]):
        t+=2*s
        a=57+dx
        hair_lock([(s*(a-26),29,8,.021),(s*(a-12),56,10,.032),
                   (s*(a-2),79,9,.029),(s*(a+3),98,6.2,.022),
                   (s*(a-1),t-10,4.8,.011),(s*(a-4),t,.35,-.004)],
                  ['Hair','Espresso','Indigo'][j],steps=15,
                  shine=None)
    hair_lock([(s*48,62,2,.03),(s*51,82,2.8,.038),(s*51,104,1.7,.03),
               (s*47,120,1,.022),(s*47,128,.1,.014)],'Indigo',n=3)
    hair_lock([(s*75,82,1.4,.018),(s*76,93,2.7,.013),(s*72,104,1.2,.016),
               (s*73,114,.08,.019)],'Hair',n=3,steps=7)

# Face-framing, off-centre wispy fringe. Broad roots, V-shaped openings,
# diagonal ends, smaller separated strands. Fine highlights follow each wave.
fringe=[(-68,-51,12,108,-5),(-47,-38,10,93,-4),(-34,-29,9,83,-8),
        (-23,-15,8,89,-5),(-10,-7,7,85,-2),(0,2,7,88,3),(12,15,8,84,1),
        (24,24,7,88,5),(36,34,10,86,9),(48,45,10,95,7),(66,57,10,112,3)]
for i,(a,u,w,t,slant) in enumerate(fringe):
    h=.024+.003*cos(i*2.6)
    shine=[('Silk',.592+.012*sin(i*2),.021,.06,.64),
           ('Glaze',.595+.012*sin(i*2),.009,-.21,.19)] if i in (2,3,5,6,8) else []
    hair_lock([(a,.6,w+4,.008),(a*.84,24,w+4,.016),(u-.9*slant,45,w+1.9,.024),
               (u-.75*slant,63,w+.7,h),(u-.6*slant,t*.87,w*.56,h+.002),
               (u,t-3.7,w*.23,h-.005),(u+slant*.5,t,.13,h-.017)],
              ['Espresso','Hair','Hair','Indigo','Hair'][i%5],n=5,steps=18,shine=shine)
for i,(a,end,t) in enumerate([(-40,-33,91),(-25,-25,85),(-13,-13,89),(-5,-3,89),
                              (5,11,88),(17,21,89),(31,38,94),(43,49,112)]):
    hair_lock([(a-4,41,1,.021),(a-4,56,2.45,.032),(a,71,1.93,.033),
               (end,t-5,.83,.024),(end+1,t,.09,.011)],
              'Hair' if i%2 else 'Indigo',n=3,steps=9)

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

# Half-up tie. Each silk wing rolls back onto itself to leave a hollow opening.
if profile["bow"]:
    part='Ribbon'
    def silk_strip(mat,rows):
        # A ruled surface with a separately specified reverse side for every row.
        loft("Bow",mat,[front+back[::-1] for front,back in rows])

    def stitch(point,mat,uv):
        slab("Bow",mat,[point(u,v)+V((0,.003,0)) for u,v in uv],(0,-.006,0))

    def sparkle(point,u,v,du,dv,mat):
        stitch(point,mat,[(u+du*a,v+dv*b) for a,b in
            [(0,1),(.25,.25),(1,0),(.25,-.25),(0,-1),(-.25,-.25),(-1,0),(-.25,.25)]])

    for s,_ in sides:
        # Distance from knot, back sweep, height, half width, pleat and edge tilt.
        folds=[(.017,.007,1.216,.037,.007,0),
               (.066,.021,1.221,.059,.015,0),
               (.120,.037,1.234,.080,.019,0),
               (.175,.049,1.248,.098,.020,0),
               (.227,.054,1.255,.115,.015,0),
               (.255,.052,1.258,.119,.011,8),
               (.275,.045,1.258,.121,.010,35),
               (.292,.030,1.256,.120,.008,58),
               (.300,.008,1.251,.119,.007,87),
               (.297,-.011,1.244,.115,.005,116),
               (.283,-.026,1.237,.111,.005,148),
               (.259,-.033,1.234,.108,.006,177),
               (.186,-.032,1.223,.087,.010,180),
               (.110,-.025,1.215,.067,.012,180),
               (.051,-.018,1.210,.048,.010,180),
               (.017,-.007,1.209,.036,.007,180)]
        def wing(i,v,inside=0):
            u,d,z,h,pleat,angle=folds[i]
            angle=rad(angle)
            tuck=pleat*(.45*sin(v*pi*1.65)-.63*cos(v*pi*1.9))-.004*v*v
            # A second soft gathering runs through the tip of the roll.
            r=.024*(v*v-.5)*min(1,u*6)
            x=.095+s*(u*(1+.243*(s>0))+.018*v*u/.3-r+(tuck-inside)*sin(angle))
            y=.244-.175*(x-.095)-.68*(x-.095)**2+d+(tuck-inside)*cos(angle)
            if s>0:
                # Let the outer loop drape and expose its folded edge in front view.
                z-=.024*(u/.30)**2
                y+=.013*max(0,u-.18)/.12*sin(6*v)
            return V((x,y,z+v*h+.011*s*u/.30))
        span=[-1,-.8,-.6,-.4,-.2,0,.2,.4,.6,.8,1]
        silk_strip("Cherry",[[[wing(i,v,h) for v in span] for h in [0,.009]]
                    for i in range(len(folds))])
        # Gold piping follows the pleats. Keep the inside dark at the fold.
        for m,a,b in [('Brass',.41,.73),('Wine',.10,.24)]:
            silk_strip(m,[[[wing(4,v).lerp(wing(5,v),u)+V((0,d,0)) for u in (a,b)]
                      for d in (.0024,-.003)] for v in span])
        def front(t,v):
            i=int(t)
            return wing(i,v).lerp(wing(i+1,v),t-i)
        sparkle(front,3.52,.367,.328,.201,'Snow')
        sparkle(front,2.92,.527,.118,.093,'Brass')
        # Two tapered, forked streamers. The toe-side turn tucks the nearer
        # streamer out of the cat's way. The opposite one trails in the slipstream.
        if s>0:
            ribbon=[(.111,.240,1.209,.037),(.191,.229,1.163,.052),
                    (.278,.198,1.101,.055),(.342,.157,1.045,.061),
                    (.377,.127,.991,.067),(.395,.111,.924,.073),(.411,.114,.866,.082)]
        elif BOARD:
            ribbon=[(.076,.242,1.210,.035),(.013,.251,1.186,.043),
                    (-.084,.251,1.161,.044),(-.152,.228,1.132,.048),
                    (-.219,.206,1.102,.050),(-.291,.166,1.079,.050),(-.368,.115,1.043,.049)]
        else:
            ribbon=[(.076,.248,1.210,.035),(.013,.256,1.167,.051),
                    (-.071,.262,1.124,.051),(-.130,.253,1.081,.056),
                    (-.190,.239,1.032,.061),(-.230,.225,.982,.065),(-.267,.224,.938,.074)]
        def streamer(i,v):
            x,y,z,w=ribbon[i]
            x+=s*w*v
            y+=-.42*w*v*i/6+.010*sin(4*v+i*.58)+.004*cos(6*v-2*i)
            z+=w*v*(.24 if s>0 else .45)
            if i==6:z+=.037*(1-abs(v))
            return V((x,y,z))
        widths=[-1,-.85,-.77,-.52,-.27,0,.27,.52,.77,.85,1]
        silk_strip("Cherry",[[[streamer(i,v)+V((0,d,0)) for v in widths]
                for d in (0,-.009)] for i in range(len(ribbon))])
        silk_strip("Brass",[[[streamer(i,v)+V((0,d,0)) for v in (.77,.85)]
                for d in (.002,-.003)] for i in range(len(ribbon))])
        def tail_front(t,v):
            i=int(t)
            return streamer(i,v).lerp(streamer(i+1,v),t-i)
        sparkle(tail_front,4.77,-.12,.491,.29,'Brass')
        sparkle(tail_front,4.04,.345,.24,.136,'Snow')

    oval("Bow","Wine",[(1.158,.092,.237,.036,.035),(1.170,.091,.238,.054,.055),
          (1.211,.096,.239,.059,.060),(1.253,.097,.241,.058,.052),
          (1.271,.093,.243,.043,.040)],20)
    p=V((.107,.294,1.215));normal=V((.18,.984,0))
    bar('Bow','Brass',p-normal*.021,p+normal*.008,.047,.044,n=24)
    bar('Bow','Cherry',p+normal*.008,p+normal*.010,.036,.034,n=20)
    sparkle(lambda u,v:p+normal*.011+V((u,-.182*u,v)),0,0,.025,.031,'Snow')
part='Body'


# Short overlapping kimono shell over snow trousers.
S='Spine'
oval(S,'Coat',[(.555,0,.024,.131,.109),(.651,0,-.012,.151,.128),
    (.76,0,-.068,.199,.137),(.823,0,-.103,.129,.113),(.866,0,-.113,.082,.087)])
# Flare over the hips and raise the front hem above crouched knees.
def skirt_ring(z,w,d,y,extra=0):
    def point(i):
        angle=2*pi*i/28
        raised=.021*max(0,cos(angle)) if BOARD else 0
        return ((w+extra)*sin(angle),y-(d+extra)*cos(angle),z+raised)
    return [point(i) for i in range(28)]
if BOARD:
    dims=[(.447,.301,.265,-.032),(.477,.276,.232,-.022),
          (.515,.214,.185,.003),(.56,.159,.136,.021),(.6,.133,.118,.01)]
else:
    dims=[(.411,.23,.18,.042),(.451,.222,.175,.042),
          (.49,.207,.153,.036),(.55,.17,.14,.03),(.6,.134,.118,.01)]
loft('Hips','Coat',[skirt_ring(*row) for row in dims])
for m,i,j in [('Cherry',.08,.48),('Brass',.73,.874)]:
    loft('Hips',m,[skirt_ring(*(a+(b-a)*k for a,b in zip(dims[0],dims[1])),extra=.0028) for k in (i,j)])

for s in [-1,1]:
    # layered lapels, crossing below the chin
    for i,m in enumerate(['Snow','Cherry']):
        x0=s*(.051+i*.029)
        x1=s*(-.041+i*.034)
        y=-.24-i*.003-(.008 if s==1 else 0)
        slab(S,m,[(x0-.019,y,.83),(x0+.019,y,.83),(x1+.019,-.161-i*.005,.632),
                  (x1-.019,-.161-i*.005,.632)],(0,.027,0))
oval(S,'Cherry',[(.542,0,.023,.169,.144),(.644,0,-.014,.16,.139)],16)
oval(S,'Wine',[(.568,0,.016,.17,.147),(.611,0,-.002,.168,.146)],16)
oval(S,'Brass',[(.584,0,.003,.17,.15),(.594,0,.002,.17,.15)],16)
bar(S,'Brass',(0,-.163,.59),(0,-.139,.59),.035,n=8)
star(S,'Snow',(0,-.164,.59),.024,.028)
for s,f in sides:
    arm,fore,palm='Arm'+f,'Forearm'+f,'Hand'+f
    _,a,e=bones[arm]
    a0=a
    hand=bones[palm][1]
    gem(arm,'Coat',a,(.093,.096,.098),10,5)
    along(arm,'Coat',a,e,-.05,1.17,.093,.114)
    gem(fore,'Coat',e,(.112,.118,.116),10,5)
    along(fore,'Coat',e,hand,-.07,.831,.115,.124)
    along(fore,'Cherry',e,hand,.72,.82,.126,.128)
    along(fore,'Brass',e,hand,.661,.687,.125)
    along(fore,'Ink',e,hand,.815,.891,.121,.102)
    along(fore,'Snow',e,hand,.875,.954,.083,.078)
    if BOARD:
        # Insulated mittens with a thumb gusset, bicolour back and knitted cuff.
        n=(V(hand)-V(e)).normalized()
        along(palm,'Ink',e,hand,.915,1.078,.071,.064,12)
        gem(palm,'Ink',V(hand)+n*.045,(.086,.068,.057),16,8)
        gem(palm,'Cherry',V(hand)+n*.042+V((0,.006,.02)),(.082,.068,.049),16,8)
        gem(palm,'Ink',V(hand)+n*.025+V((0,-.059,.005)),(.042,.036,.034),12,6)
        along(palm,'Brass',e,hand,.95,.985,.073,.072,14)
        bar(palm,'Brass',V(hand)+n*.049+V((0,0,.056)),V(hand)+n*.049+V((0,0,.071)),.021,n=9)
    else:
        along(palm,'Ink',e,hand,.90,1.16,.072,.059)
        gem(palm,'Ink',hand,(.079,.086,.072),12,7)
        gem(palm,'Cherry',V(hand)+V((-s*.017,-.029,.016)),(.067,.072,.05),12,7)
        gem(palm,'Coat',V(hand)+V((-s*.054,-.04,-.008)),(.035,.048,.037),10,6)
    # Embroidered plum clusters sit on the outer forearm.
    n=(V(hand)-V(e)).normalized()
    world=V((s,0,.36))
    u=(world-n*world.dot(n)).normalized()
    v=n.cross(u)
    for a,angle,r,m in [(.419,0,.040,'Cherry'),(.151,-.42,.023,'Snow'),(.217,.48,.013,'Brass')]:
        norm=cos(angle)*u+sin(angle)*v
        base=V(e).lerp(V(hand),a)+norm*(.116+a*.014)
        blossom(fore,base,r,norm,m,'Brass')
    # Small metal plum clasp on each upper sleeve.
    normal=V((s*.46,-.89,.15)).normalized()
    badge=V(e)-V(a0)
    normal=(normal-badge*normal.dot(badge)/badge.length_squared).normalized()
    centre=V(a0).lerp(V(e),.478)+normal*.1
    bar(arm,'Wine',centre-normal*.015,centre+normal*.006,.042,n=12)
    bar(arm,'Brass',centre,centre+normal*.009,.033,n=12)
    blossom(arm,centre+normal*.011,.027,normal,'Cherry','Snow')
    thigh,shin,foot='Thigh'+f,'Shin'+f,'Foot'+f

    _,h,k=bones[thigh]
    t=bones[foot][1]
    along(thigh,'Ink',h,k,0,1.01,.077,.075,14)
    gem(shin,'Ink',k,(.079,.079,.079),14,7)
    along(shin,'Ink',k,t,0,1.02,.078,.069,14)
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
                along(pole,m,p,q,i,j,u,v,8)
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
    part='Body'

# The rear passenger looks back at the chase camera.
if profile['cat']:
    part='Companion'
    C='Cat'
    # The carrier's padded corners are rounded along all three axes.
    # All pockets, stitching and paws stay attached while the cat turns.
    def case_section(z,w,depth,y=.226):
        return [(w*i,y+depth*j,z) for i,j in
                [(-.74,-1),(.74,-1),(.91,-.93),(1,-.69),
                 (1,.69),(.91,.93),(.74,1),(-.74,1),(-.91,.93),
                 (-1,.69),(-1,-.69),(-.91,-.93)]]
    def pack_layer(mat,*levels):
        loft(S,mat,[case_section(*v) for v in levels])
    pack_layer('Wine',(.467,.125,.082),(.475,.157,.107),(.502,.173,.117),
               (.708,.181,.12),(.749,.173,.114))
    pack_layer('Cherry',(.494,.172,.117),(.503,.175,.119),(.513,.176,.119))
    pack_layer('Brass',(.511,.176,.1195),(.516,.176,.1195))
    pack_layer('Cherry',(.689,.177,.118),(.701,.187,.129),(.761,.191,.133),
               (.779,.185,.125),(.785,.168,.112))
    pack_layer('Brass',(.704,.188,.13),(.71,.1885,.1305))
    pack_layer('Wine',(.777,.161,.109),(.786,.156,.107))
    for s in [-1,1]:
        loft(S,'Wine',[[(s*a+.026*i,y+.014*j,z+.016*j)
            for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            for a,y,z in [(.104,-.036,.784),(.12,.011,.793),
                            (.135,.053,.781),(.141,.116,.696),(.145,.141,.606)]])
        # Webbing with a small adjuster on each side.
        slab(S,'Wine',[(s*x,y,z) for x,y,z in [(.175,.19,.512),(.175,.231,.512),
             (.184,.231,.702),(.184,.19,.702)]],(-s*.012,0,0))
        box(S,'Brass',(s*.182,.21,.65),(.007,.029,.019))
        box(S,'Wine',(s*.189,.21,.65),(.002,.021,.012))
        box(S,'Brass',(s*.192,.21,.65),(.002,.022,.003))
        bar(S,'Brass',(s*.173,.21,.541),(s*.182,.21,.541),.006,n=8)
    # A diamond-flap pocket with a piped edge and a four-point star clasp.
    pack_layer('Cherry',(.513,.103,.015,.341),(.522,.129,.032,.343),
               (.535,.136,.041,.343),(.663,.14,.041,.344),(.677,.13,.036,.344))
    flap=[(-.143,.67),(-.137,.68),(.137,.68),(.143,.67),
          (.143,.631),(.13,.618),(.012,.578),(-.012,.578),(-.13,.618),(-.143,.631)]
    for m,y,h in [('Brass',.388,-.006),('Wine',.394,0)]:
        slab(S,m,[(x,y,z+h) for x,z in flap],(0,-.018,0))
    for s in [-1,1]:
        for j in range(4):
            x=.056+.021*j
            z=.585+x*.337
            bar(S,'Coral',(s*x,.394,z),(s*(x+.013),.394,z+.0044),.0026,n=5)
        bar(S,'Brass',(s*.108,.391,.654),(s*.108,.398,.654),.008,n=8)
    bar(S,'Brass',(0,.376,.616),(0,.402,.616),.044,.041,12)
    bar(S,'Cherry',(0,.402,.616),(0,.405,.616),.033,n=12)
    star(S,'Snow',(0,.405,.616),.026,.031,1)
    # Rounded tail, swept continuously so the tip reads as a hook.
    cat_tail=[(.102,.264,.771,.016),(.159,.27,.752,.024),
              (.198,.291,.711,.024),(.214,.306,.645,.025),
              (.225,.325,.577,.026),(.25,.351,.521,.027),
              (.286,.366,.496,.029),(.322,.37,.497,.029),
              (.35,.371,.522,.028),(.352,.369,.554,.026),
              (.34,.369,.574,.021),(.333,.369,.58,.013),(.325,.369,.584,.006)]
    cat_rings=[]
    for j,(x,y,z,r) in enumerate(cat_tail):
        dx,dy,dz=V(cat_tail[min(len(cat_tail)-1,j+1)][:3])-V(cat_tail[max(0,j-1)][:3])
        u=V((dz,0,-dx)).normalized()
        v=V((dx,dy,dz)).normalized().cross(u)
        cat_rings.append([V((x,y,z))+r*(u*cos(i*pi/5)+v*sin(i*pi/5)) for i in range(10)])
    loft(S,'Onyx',cat_rings)
    # Collar and bell nest just under the cheeks.
    oval(S,'Onyx',[(.762,0,.307,.118,.101),(.812,0,.313,.128,.112),
                   (.887,0,.321,.093,.085)],14)
    oval(S,'Cherry',[(.793,0,.349,.108,.082),(.808,0,.343,.115,.089),
                     (.832,0,.345,.106,.082)],14)
    gem(S,'Brass',(0,.432,.792),(.024,.021,.024),10,5)
    bar(S,'Onyx',(0,.45,.788),(0,.455,.788),.005,n=6)
    bar(S,'Onyx',(0,.453,.789),(0,.449,.776),.0017,n=5)
    for s in [-1,1]:
        oval(S,'Onyx',[(.718,s*.104,.399,.027,.019),(.732,s*.104,.403,.04,.028),
                         (.767,s*.102,.396,.043,.04),(.799,s*.096,.367,.045,.059),
                         (.826,s*.086,.33,.039,.049)],10)
        for i in [-1,0,1]:
            gem(S,'Onyx',(s*.104+i*.022,.411,.729+.006*abs(i)),(.016,.019,.018),7,3)
    # Tip the face a little upward toward the follow camera.
    first_cat_head=len(batches[part][0])
    oval(C,'Onyx',[(.805,0,.332,.061,.049),(.819,0,.334,.105,.088),
          (.842,0,.335,.139,.106),(.879,0,.334,.163,.121),
          (.925,0,.333,.172,.127),(.974,0,.333,.164,.127),
          (1.018,0,.331,.139,.106),(1.047,0,.331,.095,.073),
          (1.061,0,.329,.045,.035)],24)
    for s in [-1,1]:
        # Tufted ear shells, a recessed coloured lining and small cheek tufts.
        oval(C,'Onyx',[(.958,s*.101,.335,.069,.062),(1.013,s*.106,.334,.06,.054),
             (1.098,s*.142,.325,.024,.026),(1.118,s*.151,.322,.009,.009),
             (1.121,s*.153,.319,.004,.004)],9)
        slab(C,'Silk',[(s*x,y,z) for x,y,z in [(.081,.395,1.011),(.153,.383,.997),
             (.153,.349,1.098),(.14,.362,1.09)]],(0,-.024,0))
        slab(C,'Wine',[(s*x,y,z) for x,y,z in [(.099,.399,1.016),(.146,.386,1.005),
             (.149,.363,1.08)]],(0,-.02,0))
        for z,sign in [(.909,1),(.88,-1)]:
            slab(C,'Onyx',[(.128*s,.398,z+.03),(.182*s,.365,z+.016*sign),
                           (.146*s,.389,z-.024)],(0,-.054,0))
        # Gold irises are set into the cheek plane, with two distinct glints.
        eye_start=len(batches[part][0])
        gem(C,'Brass',(s*.067,.45,.933),(.036,.015,.042),18,8)
        gem(C,'Onyx',(s*.067,.462,.936),(.014,.007,.03),12,6)
        gem(C,'Ice',(s*.067-.01,.465,.954),(.009,.007,.009),10,5)
        gem(C,'Snow',(s*.067+.009,.464,.918),(.004,.006,.004),8,4)
        for j in range(eye_start,len(batches[part][0])):
            x,y,z=batches[part][0][j]
            batches[part][0][j]=(x,y-.304*(s*x-.067),z+.069*(s*x-.067))
        # Two whiskers on each cheek, with a light taper.
        for z,z2 in [(.895,.924),(.883,.866)]:
            bar(C,'Silk',(.097*s,.421,z),(.202*s,.422,z2),.0033,.001,n=5)
        for a,e in [((0,.456,.883),(.014,.454,.876)),((.014,.454,.876),(.029,.453,.883))]:
            bar(C,'Silk',(s*a[0],a[1],a[2]),(s*e[0],e[1],e[2]),.0035,.0033,6)
    slab(C,'Blush',[(-.015,.462,.9),(-.009,.462,.904),(.009,.462,.904),
                     (.015,.462,.9),(0,.462,.887)],(0,-.016,0))
    tilt=rad(7)
    for j in range(first_cat_head,len(batches[part][0])):
        x,y,z=batches[part][0][j]
        y-=.333
        z-=.93
        batches[part][0][j]=(x,.333+y*cos(tilt)-z*sin(tilt),.93+y*sin(tilt)+z*cos(tilt))


    # Shift the carrier behind the longer half-up bob. Keep the strap
    # anchors in place and stretch the webbing to meet the shifted case.
    offsets=batches['Companion'][0]
    for j,point in enumerate(offsets):
        p=V(point)
        p.y+=.037*max(0.,min(1.,(p.y-.02)/.11))
        offsets[j]=p
    parent,a,e=bones['Cat']
    bones['Cat']=(parent,V(a)+V((0,.037,0)),V(e)+V((0,.037,0)))

# Snowboard and split-foot bindings. Body, shoulders and sight line twist independently.
head_yaw=10 if BOARD else 0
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
    # Pose the static upper body around the waist. Apply the same rigid transform
    # to the joint rest coordinates and the assigned mesh islands.
    def place(key,anchor,dest,degrees):
        q=Quaternion((0,0,1),rad(degrees))
        def apply(p):return V(dest)+q@(V(p)-V(anchor))
        parent,a,e=bones[key]
        bones[key]=(parent,apply(a),apply(e))
        for xyz,_,_,weights,_ in batches.values():
            for j in weights.get(key,[]): xyz[j]=apply(xyz[j])
    p0=(0,.054,.49)
    place("Hips",p0,(-.069,0,.45),67)
    waist=bones["Hips"][2]
    anchor=(0,.01,.615)
    for k in ('Spine','Arm.L','Arm.R','Forearm.L','Forearm.R','Hand.L','Hand.R','Cat'):
        if k in bones:place(k,anchor,waist,38)
    for k in ('Head','Bow','Lids'):
        if k in bones:place(k,(0,-.104,.83),bones['Spine'][2],head_yaw)
    # The cat follows the approaching line of sight of the chase camera.
    if 'Cat' in bones:
        a=bones['Cat'][1]
        place('Cat',a,a,-22)

# Build armature and rigid weights. Recalculate each closed shell outward.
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
    obj=bpy.data.objects.new(label,mesh)
    sc.collection.objects.link(obj)
    obj.parent=rig
    obj.modifiers.new("Rig","ARMATURE").object=rig
    for b,idx in weights.items():
        obj.vertex_groups.new(name=b).add(idx,1,'REPLACE')
    assert all(len(v.groups)==1 for v in mesh.vertices)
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
    key_rot('Spine',(0,1,.26), (8 if BOARD else 6)*lean,frame)
    key_rot('Head',(0,1,.14),-4.8*lean,frame)
    key_rot('Cat',(0,0,1),11*sin(t-.5),frame)
    key_rot('Bow',(1,.1,0),3.2*sin(2*t-.28),frame)
    for s,f in sides:
        key_rot('Arm'+f,(0,1,.3),(-10 if BOARD else -5)*lean,frame)
        key_rot('Forearm'+f,(1,0,0), (7 if BOARD else 3)*s*lean,frame)
        key_rot('Pole'+f,(1,0,0),-3*s*lean,frame)
# The local Y axis of this bone is vertical. A rapid blink on the return.
pb=rig.pose.bones['Lids']
# Retract the lens into the socket for two frames, revealing closed lashes.
backward=Quaternion((0,0,1),rad(head_yaw)) @ V((0,.033,-.014))
for frame,openness in [(0,1),(31,1),(32,.62),(33,.025),(34,.025),(35,.62),(36,1),(48,1)]:
    key_translation('Lids',backward if openness<.1 else V((0,0,0)),frame)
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
            space.shading.color_type='MATERIAL'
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
    export_materials='EXPORT',export_texcoords=False,export_normals=True)
assert "FINISHED" in status
print("Built",name,len(bones),"bones",out)
