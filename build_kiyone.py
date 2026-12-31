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
COLORS = dict(Ink="151426", Hair="231e33", Silk="464064", Coat="202137",
              Cherry="db163a", Wine="8c1030", Coral="ff5560", Brass="ffbf56",
              Snow="ffedd5", Skin="ffd1af", Blush="ffaba6", Iris="893643", Honey="dc7435", Indigo="29243c",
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
if profile["bow"]: joint("Bow","Head",(0,-.005,1.406),(0,.015,1.55))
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

# Skin and applique on the curved cheek surface. Front is -Y.
H='Head'
face_rows=[(.823,0,-.15,.065,.10),(.841,0,-.161,.128,.151),
    (.877,0,-.163,.213,.206),(.925,0,-.163,.274,.242),(.98,0,-.158,.303,.263),
    (1.05,0,-.156,.322,.277),(1.14,0,-.15,.327,.281),(1.225,0,-.15,.318,.272),
    (1.31,0,-.15,.279,.239),(1.38,0,-.15,.201,.19),(1.416,0,-.15,.105,.09)]
oval(H,'Skin',face_rows,48)
def cheek(x,z):
    a,b=next((a,b) for a,b in zip(face_rows,face_rows[1:]) if a[0] <= z <= b[0])
    t=(z-a[0])/(b[0]-a[0])
    y,w,d=(a[i]*(1-t)+b[i]*t for i in (2,3,4))
    return y-d*math.sqrt(max(.01,1-(x/w)**2))
# Since lid shapes follow a curved face, warp each ring onto the surface.
def patch(b,m,cx,cz,w,h,depth,thickness=.003,n=20):
    def ring(k,extra):
        return [(x,cheek(x,z)-depth-extra,z) for i in range(n)
            for x,z in [(cx+w*k*cos(2*pi*i/n),cz+h*k*sin(2*pi*i/n))]]
    loft(b,m,[ring(.96,-.006),ring(1,0),ring(.76,.75*thickness),ring(.4,thickness),ring(.12,thickness*1.1)])
def line2(b,m,ps,d):
    slab(b,m,[(x,cheek(x,z)-d,z) for x,z in ps],(0,.007,0))
E='Lids'
joint(E,H,(0,-.41,1.045),(0,-.41,1.125))
for s,f in sides:
    x=.131*s
    patch(E,'Snow',x,1.047,.0715,.078,.002,.004)
    patch(E,'Onyx',x,1.044,.059,.081,.007,.004)
    patch(E,'Iris',x,1.035,.0515,.069,.012,.003)
    patch(E,'Honey',x,1.012,.045,.045,.015,.002)
    patch(E,'Onyx',x,1.058,.035,.056,.019,.004)
    patch(E,'Ice',x-.018,1.08,.016,.0165,.024,.002,14)
    patch(E,'Snow',x+.019,1.013,.008,.008,.022,.002,10)
    patch(E,'Snow',x-.007,1.001,.005,.004,.020,.002,8)
    # Graduated lashes, shaped to meet both outer corners.
    line2(E,'Onyx',[(s*a,z) for a,z in [(.066,1.078),(.078,1.106),(.103,1.125),
        (.135,1.132),(.168,1.126),(.194,1.107),(.219,1.115),(.202,1.091),
        (.19,1.071),(.164,1.1),(.131,1.11),(.104,1.106),(.083,1.096)]],.019)
    line2(H,'Hair',[(s*a,z) for a,z in [(.086,1.147),(.113,1.157),(.151,1.16),
                  (.177,1.153),(.145,1.151),(.112,1.149)]],.003)
    patch(H,'Blush',s*.195,.955,.042,.013,.003,.001,18)
    for a in (.185,.199,.213):
        line2(H,'Coral',[(s*(a+i),.955+j) for i,j in
                 [(-.005,-.006),(-.002,-.006),(.006,.006),(.002,.006)]],.006)
    gem(H,'Skin',(.303*s,-.143,1.02),(.05,.051,.076),12,6)
for s,_ in sides:
    pts=[(a*s,cheek(a,z)-.004,z) for a,z in [(0,.919),(.015,.921),(.029,.927),(.034,.931)]]
    for i,(a,e) in enumerate(zip(pts,pts[1:])): bar(H,'Wine',a,e,.0045,.003 if i==2 else .0045,7)

# Fitted bob with a dark inner cap, tapering locks and interrupted ink highlights.
def lock(b,m,levels,scale=.84):
    rings=[]
    for z,x,y,rx,ry,a,c,n in levels:
        points=[rad(a+(c-a)*j/n) for j in range(n+1)]
        rings.append([(x+rx*t*sin(q),y-ry*t*cos(q),z) for t,angles in
                      [(1,points),(scale,points[::-1])] for q in angles])
    loft(b,m,rings)
oval(H,'Hair',[(1.217,0,-.137,.352,.325),(1.28,0,-.133,.341,.316),
    (1.34,0,-.125,.31,.282),(1.382,0,-.117,.26,.244),(1.418,0,-.105,.2,.197),
    (1.448,0,-.1,.135,.139),(1.46,0,-.1,.08,.08),(1.465,0,-.1,.032,.035)],36)
lock(H,'Ink',[(.842,0,-.098,.318,.28,53,307,24),(.91,0,-.12,.34,.301,51,309,24),
    (1.07,0,-.131,.36,.336,49,311,24),(1.216,0,-.139,.352,.325,48,312,24),
    (1.285,0,-.135,.334,.315,49,311,24)],.78)
for s,f in sides:
    for j,(a,c,z) in enumerate([(42,57,.864),(55,74,.795),(72,91,.808),(89,110,.845),
             (108,125,.833),(123,142,.804),(140,161,.829),(159,181,.819)]):
        za=z+.009*cos(j*2+s)
        rr=.358+j*.0004
        lock(H,'Hair' if j not in (1,4,7) else 'Indigo',[
            (za,0,-.102,rr,.308,s*(a+4),s*(c-1),4),
            (za+.023,0,-.111,.37,.326,s*(a+2),s*(c+.5),4),
            (.975,0,-.125,.389,.359,s*a,s*c,4),(1.11,0,-.135,.39,.366,s*(a-1),s*(c-1),4),
            (1.236,0,-.138,.372,.342,s*(a-2.5),s*(c-2.5),4),
            (1.328,0,-.127,.325,.307,s*(a-4),s*(c-4),4),
            (1.395,0,-.116,.247,.239,s*(a-7),s*(c-7),4),
            (1.441,0,-.103,.15,.154,s*(a-11),s*(c-11),4)],.89)
        if j in (1,2,4,6):
            z=1.222+.014*cos(j)
            lock(H,'Silk',[(z,0,-.136,.38,.356,s*a,s*(c-4),3),
                (z+.015,0,-.136,.376,.353,s*(a+2),s*(c-6),3)],.955)
for j,(a,c,z,slant) in enumerate([(-55,-38,1.078,10),(-40,-23,1.143,8),(-25,-8,1.169,5),
                      (-10,6,1.139,2),(4,19,1.177,-1),(17,35,1.168,-6),(33,53,1.087,-10)]):
    dp=.004*(j%2)
    lock(H,'Hair' if j%3 else 'Indigo',[(z,0,-.142,.376,.342+dp,a+1,c-2,5),
        (z+.024,0,-.144,.384,.354+dp,a,c,5),(1.24,0,-.141,.374,.354+dp,a+slant*.35,c+slant*.35,5),
        (1.311,0,-.135,.345,.325+dp,a+slant*.72,c+slant*.72,5),
        (1.362,0,-.13,.295,.284+dp,a+slant,c+slant,5),
        (1.408,0,-.114,.221,.224,a+slant,c+slant,5),
        (1.442,0,-.11,.146,.149,a+slant*1.3,c+slant*1.3,5)],.84)
for s,f in sides:
    for a,c in [(18,27),(29,34),(38,43),(46,50)]:
        lock(H,"Silk",[(1.25,0,-.141,.379,.357,s*a,s*c,2),
            (1.27,0,-.141,.37,.353,s*(a+1.7),s*(c-1),2)],.94)

# A plum-blossom clasp with two falling stars at the temple.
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
blossom(H,(.291,-.39,1.16),.065,(.70,-.714,0),'Cherry')
blossom(H,(.341,-.337,1.217),.039,(.83,-.555,0),'Snow')
for i,(x,y,z,d) in enumerate([(.32,-.369,1.158,.104),(.345,-.336,1.136,.144)]):
    bar(H,'Brass',(x-.012,y+.01,z),(x,y,z-d),.003,n=6)
    gem(H,'Brass',(x,y,z-d+.017),(.009,.009,.009),8,4)
    gem(H,'Cherry',(x,y,z-d),(.012,.012,.012),8,4)
    star(H,'Brass',(x,y-.004,z-d-.03),.019,.027)

# Tailored silk loops. Rounded folds, piping and gold-thread embroidery.
if profile['bow']:
    part='Ribbon'
    for s,f in sides:
        def loop_section(x,y,z,d,h):
            return [(s*x,y+d*u,z+h*v) for u,v in [(-1,.5),(-.92,.79),(-.67,1),(.04,1.04),
              (.71,.98),(.95,.77),(1,.39),(.87,.09),(.98,-.38),(.9,-.79),(.58,-.98),
              (-.04,-1.03),(-.68,-.97),(-.95,-.77),(-1,-.4),(-.85,.04)]]
        rows=[(.021,-.015,1.448,.036,.043),(.092,-.006,1.474,.058,.079),
             (.166,.008,1.487,.073,.109),(.245,.023,1.499,.082,.135),
             (.289,.035,1.505,.08,.142),(.325,.043,1.503,.075,.132),
             (.345,.052,1.495,.067,.105),(.349,.06,1.485,.049,.071)]
        loft('Bow','Cherry',[loop_section(*v) for v in rows])
        # edge band wraps around the loop
        for x,d,h,w,y,z,m in [(.27,.085,.144,.009,.03,1.503,'Brass'),(.255,.086,.141,.005,.026,1.50,'Wine')]:
            loft('Bow',m,[loop_section(x+k,y+k*.27,z,d,h+k*.18) for k in [-w/2,w/2]])
        for side in [-1,1]:
            slab('Bow','Wine',[(s*x,y*side+o,z) for x,y,o,z in
                [(.041,.058,-.014,1.46),(.168,.080,.008,1.519),(.247,.083,.023,1.531),
                 (.152,.079,.006,1.477)]],(0,-side*.017,0))
            for a,z,r in [(.209,1.559,.024),(.165,1.532,.009)]:
                star('Bow','Snow' if r>.01 else 'Brass',(s*a,side*(.084 if a>.2 else .082)+(.016 if a>.2 else .007),z),r,r*1.21,side)
        tail=[(.024,.055,1.476),(.138,.069,1.467),(.205,.151,1.378),
              (.295,.213,1.275),(.358,.235,1.197),(.268,.251,1.212),
              (.231,.251,1.142),(.188,.228,1.246),(.103,.163,1.363)]
        slab('Bow','Cherry',[(s*x,y,z) for x,y,z in tail],(0,.019,.005))
        star("Bow","Brass",(s*.263,.254,1.251),.023,.026,1)
        star("Bow","Snow",(s*.236,.234,1.292),.010,.012,1)
    oval("Bow","Wine",[(1.402,0,-.01,.048,.053),(1.429,0,-.01,.069,.08),
          (1.512,0,-.01,.073,.082),(1.54,0,-.01,.053,.051)],16)
    bar("Bow","Brass",(0,-.099,1.484),(0,.079,1.484),.052,n=18)
    for sign in [-1,1]:
        bar("Bow","Wine",(0,-.01+sign*.088,1.484),(0,-.01+sign*.093,1.484),.041,n=16)
        star("Bow","Snow",(0,-.01+sign*.094,1.484),.03,.037,sign)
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


# Snowboard and split-foot bindings. Body, shoulders and sight line twist independently.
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
        if k in bones:place(k,(0,-.104,.83),bones['Spine'][2],10)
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
    key_rot('Bow',(1,.1,0),4.7*sin(2*t-.28),frame)
    for s,f in sides:
        key_rot('Arm'+f,(0,1,.3),(-10 if BOARD else -5)*lean,frame)
        key_rot('Forearm'+f,(1,0,0), (7 if BOARD else 3)*s*lean,frame)
        key_rot('Pole'+f,(1,0,0),-3*s*lean,frame)
# The local Y axis of this bone is vertical. A rapid blink on the return.
pb=rig.pose.bones['Lids']
for frame,openness in [(0,1),(31,1),(32,.62),(33,.067),(34,.065),(35,.62),(36,1),(48,1)]:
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
