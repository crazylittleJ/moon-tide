"""Game models for Moon Tide: Kiyone on a snowboard or on skis, her cat in the backpack, 2 s 'Glide' loop.
   python game.py OUT_DIR [Board] [Skis]      writes Kiyone-Board / Kiyone-Skis as .blend and .glb"""
import sys, os
from kit import *
import kit, head, hair, kimono, cat
from gear import load as gear_data
from hair import sheet
from mathutils import Quaternion
pi = np.pi; OUT = os.path.abspath(sys.argv[1]); SIZE = 1.065; EQ = .88       # overall scale, scale of the old boards and boots
LEVEL.update(grid=.46, quads=.30)

# ---------------------------------------------------------------- materials: lit, shade, threshold, softness, light weight
CEL = {'Complexion': ('FFFFFF', 'F6DDD5', .30, .02, 1.), 'Skin': ('FFEDE0', 'F6CDBB', .30, .02, 1.), 'EyeWhite': ('FFFBF6', 'D5C3C4', .5, .18, 0.),
       'Hair': ('3B3130', '271E1F', .50, .02, 1.), 'HairGloss': ('5D4D4A', '413534', .44, .03, 1.), 'Ribbon': ('DE2A2E', 'A51520', .47, .02, 1.),
       'Kimono': ('332C2C', '1F1A1A', .50, .018, 1.), 'KimonoLining': ('7A2431', '4B1A22', .5, .02, 0.), 'Hakama': ('3A3038', '241C23', .50, .018, 1.), 'Obi': ('2A2325', '181414', .50, .018, 1.),
       'WhiteCollar': ('FFFCF8', 'D9CDD0', .42, .02, 1.), 'Cord': ('C02B35', '7A1620', .48, .02, 1.), 'Mitten': ('DE2A2E', 'A51520', .46, .02, 1.),
       'CatFur': ('322B2A', '1D1717', .50, .02, 1.), 'CatEarIn': ('9A6A66', '6E4744', .5, .02, 0.),
       'PackRed': ('C9263A', '8E1428', .46, .02, 1.), 'PackInk': ('332C38', '1F1A24', .48, .02, 1.), 'Cherry': ('DE3040', 'A31A2B', .46, .02, 1.), 'Wine': ('7A1F31', '4F1020', .48, .02, 1.), 'Coral': ('F0907E', 'B9584F', .46, .02, 1.),
       'Brass': ('F2C15A', 'B07A2E', .48, .02, 1.), 'Pollen': ('FFD77A', 'C48A36', .48, .02, 1.), 'Steel': ('C9CEDB', '878CA3', .48, .02, 1.), 'Snow': ('FFF9F2', 'CFC6DA', .44, .02, 1.), 'Ink': ('332C38', '1F1A24', .48, .02, 1.)}
OUTLINE = {'Outline': '120B0C', 'OutlineSkin': '4A2622', 'OutlineRibbon': '4A070E'}
PAINT = {'Lash': '1C1213', 'LashSoft': '6B3F38', 'Brow': '3A2826', 'NoseShade': 'E9A593', 'MouthIn': '9C3A3E', 'Tongue': 'EF8D86', 'HairLine': '17100F', 'InkRibbon': '7A0D18', 'InkWine': '5A2026', 'KimonoInk': '0F0A0A', 'HemRed': 'B52A35',
         'CatInk': '120C0C', 'CatLine': '0E0909', 'CatNose': '8A5F5A'}               # flat colours: one unlit material samples them from the atlas
AW, AH = 2048, 1024
def swatch(n): i = list(PAINT).index(n); return ((1056 + 64 * (i % 15) + 32) / AW, (48 + 64 * (i // 15)) / AH)
def box_uv(u, x, y, s): return np.stack([(x + u[:, 0] * s) / AW, (y + u[:, 1] * s) / AH], -1)
FACE_BOX, IRIS_BOX, CAT_BOX = (0, 0, 1024), (1040, 496, 512), (1568, 512, 464)

def pixels(im): a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[..., :3].astype(float)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def atlas():
    """complexion with blush and fringe shadow | irises | flat ink colours, in one JPEG"""
    from scipy.ndimage import zoom
    C = lambda h: np.array(lin(h)[:3]); im = np.ones((AH, AW, 3)) * srgb(C('1B1011')); S = pixels(bpy.data.images['Face hair shadow'])[..., 0]
    g = (np.arange(1024) + .5) / 1024 * head.SHU[2]; X, Z = np.meshgrid(head.SHU[0] + g, head.SHU[1] + g)
    bl = .68 * np.exp(-(((np.abs(X) - .118) / .036) ** 2 + ((Z - 1.045) / .019) ** 2)); m = sstep(.05, 1.9, bl)[..., None]
    sh = sstep(.25, .55, S)[..., None]; c = C('FFEDE0') * (1 - sh) + C('F6CDBB') * sh; im[:1024, :1024] = srgb(c * (1 - m) + C('F59A8E') * m)
    for name, (x, y, s) in (('Kiyone iris', IRIS_BOX), ('Cat eye', CAT_BOX)):
        a = pixels(bpy.data.images[name]); k = s / a.shape[0]; a = zoom(a, (k, k, 1), order=1); im[y:y + a.shape[0], x:x + a.shape[1]] = a
    for n in PAINT: u, v = swatch(n); x, y = int(u * AW), int(v * AH); im[y - 32:y + 32, x - 32:x + 32] = srgb(C(PAINT[n]))
    px = np.ones((AH, AW, 4), np.float32); px[..., :3] = im; t = bpy.data.images.new('Kiyone-Atlas', AW, AH); t.pixels.foreach_set(px.ravel()); t.update(); t.file_format = 'JPEG'; t.pack(); return t

# ---------------------------------------------------------------- transforms
def R3(axis, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])
class Frame:
    """x -> at + R (x - pivot) * s"""
    def __init__(s, R, pivot, at, scale=1.): s.R, s.p, s.a, s.s = R, A(*pivot), A(*at), scale
    def __call__(s, v): return s.a + (np.asarray(v, float) - s.p) @ s.R.T * s.s
    def piece(s, p): return Piece(s(p.v), p.f, (p.n if p.n is not None else p.auto_normals()) @ s.R.T, p.m, **p.at)
    def dir(s, d): return np.asarray(d, float) @ s.R.T
    def local(s, d): return np.asarray(d, float) @ s.R
POSE = {'Board': dict(hips=(.004, .018, .598), yaw=30, lean=11, legs_yaw=52, head=(-1.5, 10, -4), wind=(0, .42, -1)),
        'Skis': dict(hips=(0, .060, .594), yaw=0, lean=17, legs_yaw=0, head=(-1.5, 0, 0), wind=(0, .50, -1))}
ARMS = {'Board': {'L': [(.050, .014, .874), (.086, .014, .852), (.168, .026, .812), (.246, .008, .806), (.312, -.010, .822)], 'R': [(.050, .014, .874), (.086, .012, .848), (.166, .002, .790), (.240, -.034, .754), (.300, -.066, .742)]},
        'Skis': {'L': [(.050, .014, .874), (.086, .016, .850), (.166, .040, .776), (.216, -.030, .722), (.222, -.100, .706)]}}
ARMS['Skis']['R'] = ARMS['Skis']['L']
FLIP = A(-1, 1, 1)

PARTS, BONES, POINT = [], {}, {}
def prune(W, n):
    """two strongest influences per vertex, normalised"""
    k = list(W); M = np.stack([np.broadcast_to(np.asarray(W[b], float), (n,)) for b in k], 1).copy()
    if M.shape[1] > 2: lo = np.sort(M, 1)[:, -2][:, None]; M[M < lo] = 0; M[np.cumsum(M > 0, 1) > 2] = 0
    M[M < .004] = 0; M = np.round(M / M.sum(1, keepdims=True), 3); return {b: M[:, i] for i, b in enumerate(k) if M[:, i].max() > 0}
def add(label, p, mats, W, outline=0., ow=None, omat='Outline', uv=None):
    """register a part; mats are CEL names, PAINT names become the unlit atlas material"""
    n = len(p.v); W = prune(W if isinstance(W, dict) else {W: np.ones(n)}, n); p.n = p.auto_normals() if p.n is None else p.n
    sh = np.clip(p.at.get('sh', np.zeros(n)), -1, 1); UV = np.stack([sh * .5 + .5, np.zeros(n)], -1)
    if uv is not None: UV = uv
    for i, m in enumerate(mats):                                                 # a part may mix flat inks: give each its swatch
        if m in PAINT: ids = sorted({k for f, q in zip(p.f, p.m) if q == i for k in f}); UV[ids] = swatch(m)
    if not outline: p.f = face_out(p)
    PARTS.append(dict(label=label, v=p.v, f=p.f, n=p.n, mat=['Paint' if mats[q] in PAINT else mats[q] for q in p.m], uv=UV, W=W))
    if outline:
        d = hull_normals(p.v, p.f); o = np.ones(n) if ow is None else np.clip(ow, .12, 1)
        PARTS.append(dict(label=label, v=p.v + d * (o * outline)[:, None], f=[q[::-1] for q in p.f if o[list(q)].max() > .13], n=d, mat=[omat] * sum(o[list(q)].max() > .13 for q in p.f), uv=np.stack([np.full(n, outline * SIZE * 100), o], -1), W=W))       # the web shader rescales the line by distance
def face_out(p):
    """painted strokes are single-sided in the game: wind every face along its normal"""
    return [q if np.cross(p.v[q[1]] - p.v[q[0]], p.v[q[2]] - p.v[q[0]]) @ p.n[list(q)].sum(0) >= 0 else q[::-1] for q in p.f]
def hull_normals(v, f):
    """angle-weighted normals, welded by position so hard edges do not split the outline"""
    T = np.array([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)]); a, b, c = v[T[:, 0]], v[T[:, 1]], v[T[:, 2]]; fn = norm(np.cross(b - a, c - a)); n = np.zeros_like(v)
    for i, (p, q, r) in enumerate(((a, b, c), (b, c, a), (c, a, b))): w = np.arccos(np.clip((norm(q - p) * norm(r - p)).sum(-1), -1, 1)); np.add.at(n, T[:, i], fn * w[:, None])
    _, k = np.unique(np.round(v, 5), axis=0, return_inverse=True); k = k.ravel(); m = np.zeros((k.max() + 1, 3)); np.add.at(m, k, n); return norm(m[k])

# ---------------------------------------------------------------- record the display model's head, face and hair at game density
REC = {}
def recorder(name, piece, mats, where='Kiyone', outline=.0045, owidth=None, uv=None, keys=None, omat=None, **k):
    REC[name] = dict(p=piece, mats=mats, outline=outline, ow=owidth, uv=uv, keys=keys, omat=omat or 'Outline')
    return REAL(name, piece, mats, where, outline, owidth, uv, keys, omat=omat, **k)
REAL = kit.make
LID = -.037; SHUT = .015                                             # closing line below the eye centre; what is left of the opening
def lid_weight(r):
    """the Lids bone squashes the eye towards one line; the weight places every vertex where the display model's blink has it"""
    z = r['p'].v[:, 2]; c = head.EZ + LID; t = r['keys']['Blink'][:, 2]; t = np.where(z - t > 1e-5, np.maximum(t - .004, c), t); d = z - c
    w = np.where(np.abs(z - t) < 1e-5, 0, (z - t) / np.where(np.abs(d) < 1e-4, 1e-4, d) / (1 - SHUT)); return np.clip(w, 0, 1)
def socket(r, p):
    """the rolled-in lid edge looks at the eye, and no outline shell belongs inside the eye opening"""
    v = r['p'].v; deep = head.head(v) < -.010; c = A(0, 0, head.EZ)[None] + np.sign(v[:, :1]) * A(head.EX, 0, 0)
    for i, q in enumerate(p.f):
        if deep[list(q)].any():
            a = v[list(q)]; n = np.cross(a[1] - a[0], a[2] - a[0]); d = (c[q[0]] - a.mean(0)) * A(1, 0, 1)
            if n @ d < 0: p.f[i] = q[::-1]
    r['ow'] = np.where(deep | (np.abs(r['keys']['Blink'] - v).max(1) > 1e-6), .12, r['ow'])
def build_head(H, U):
    for name, r in REC.items():
        p = H.piece(r['p']); n = len(p.v); z = r['p'].v[:, 2]; mats, uv, W = list(r['mats']), None, 'Head'
        if name == 'Face': socket(r, p); w = lid_weight(r); W = {'Head': 1 - w, 'Lids': w}; mats = ['Complexion']; uv = box_uv(np.clip(r['uv'], .004, .996), *FACE_BOX)
        elif name == 'Lashes': w = lid_weight(r); W = {'Head': 1 - w, 'Lids': w}
        elif name == 'Eye whites': W = 'Lids'
        elif name == 'Iris': mats = ['HairLine']; uv = box_uv(r['uv'], *IRIS_BOX)
        elif name.startswith('Hair bob'): w = .85 * sstep(1.18, .95, z); W = {'Head': 1 - w, 'Hair': w}
        elif name.startswith('Red bow'): w = .15 + .85 * sstep(1.30, 1.00, z); W = {'Head': 1 - w, 'Bow': w}
        elif name == 'Neck':
            w = sstep(.915, .955, z); k = w[:, None]; p = U.piece(r['p']); q = H.piece(r['p']); p.v = p.v * (1 - k) + q.v * k; p.n = norm(p.n * (1 - k) + q.n * k); W = {'Spine': 1 - w, 'Head': w}
        if name == 'Iris':
            PARTS.append(dict(label='Body', v=p.v, f=p.f, n=p.n, mat=['Paint'] * len(p.f), uv=uv, W=prune({'Lids': np.ones(n)}, n))); continue
        add('Ribbon' if name.startswith('Red bow') else 'Body', p, mats, W, 0 if name == 'Hair inner' else r['outline'], r['ow'], r['omat'], uv)

# ---------------------------------------------------------------- clothes
def build_torso(U):
    col = lambda v: (lambda h: {'Hips': h, 'Spine': 1 - h})(sstep(.72, .60, v[:, 2]))
    def put(p, mats, W=None, **k): add('Body', U.piece(p), mats, W or col(p.v), **k)
    put(kimono.bodice(), ['Kimono'], outline=.0042); k = LEVEL['grid']; LEVEL['grid'] = .8; c = kimono.collars(); LEVEL['grid'] = k; put(join(c['white']), ['WhiteCollar'], 'Spine', outline=.0018); put(join(c['black']), ['Kimono'], 'Spine', outline=.0030)
    fold, _ = kimono.ring_band(.572, .628, .0290, .017, .006); put(fold, ['Kimono'], outline=.0038)
    o, G = kimono.ring_band(.620, .738, .0245, .0235, .003, R=13); put(o, ['Obi'], outline=.0042); n = G.shape[1]; s = (G.shape[0] - 1) / 12; G = np.concatenate([G, G[:, :1]], 1)
    put(join([stroke_grid(G, [(r * s, 0), (r * s, n * .33), (r * s, n * .66), (r * s, n)], .0016, n=100, out=A(0, kimono.YC, .68), flat_ends=True) for r in (2.2, 9.8)]), ['InkWine'])
    cord = tube(kimono.torso(np.full(49, .679), np.linspace(0, 360, 49), .0300), .0060, 72, 10, caps=False); k = kimono.torso(.679, 0, .0365)
    th, ph = np.meshgrid(np.linspace(0, pi, 7), np.linspace(0, 2 * pi, 12, endpoint=False), indexing='ij'); q = np.stack([.0135 * np.sin(th) * np.cos(ph), .0085 * np.cos(th), .0110 * np.sin(th) * np.sin(ph)], -1).reshape(-1, 3)
    put(join([cord, orient(Piece(q + k, grid_faces(7, 12, wrap=True), norm(q / A(.0135, .0085, .011) ** 2), 0, sh=0.))]), ['Cord'], outline=.0024)
def build_sleeves(U, gear):
    cfg = POSE[gear]
    for s, k in (('L', A(1, 1, 1)), ('R', FLIP)):
        arm = np.array(ARMS[gear][s]); g = norm(U.local(cfg['wind'])) * k; lag = norm(U.local((0, .15, -1))) * k
        hang = lambda t: lag + (g - lag) * sstep(.2, .8, t)[:, None]; p, S = kimono.sleeve(arm, hang, .96 if gear == 'Board' else .80); S = join(S)
        if s == 'R': p, S = p.mirrored(), S.mirrored()
        for q, mats, o in ((p, ['Kimono', 'KimonoLining'], .0045), (S, ['KimonoInk'], 0)):
            t = q.at['gr']; c = sstep(.24, .04, t); f = sstep(.38, .62, t); C = spline(arm, 60) * k; d = norm(hang(np.linspace(0, 1, 60))) * k; i = np.clip((t * 59).round().astype(int), 0, 59)
            dr = np.clip(((q.v - C[i]) * d[i]).sum(1) / .17, 0, 1); sl = .9 * sstep(.15, .95, dr) * sstep(.25, .55, t); add('Body', U.piece(q), mats, {'Spine': c * (1 - sl), 'Arm.' + s: (1 - c) * (1 - f) * (1 - sl), 'Forearm.' + s: f * (1 - sl), 'Sleeve.' + s: sl}, o)
        C = spline(arm, 60) * k; POINT.update({'Arm.' + s: U(C[9]), 'Forearm.' + s: U(C[30]), 'Hand.' + s: U(C[58]), 'Sleeve.' + s: U(C[44]), 'hang.' + s: U.dir(norm(hang(np.array([.8])))[0] * k), 'dir.' + s: U.dir(norm(C[59] - C[52]))})
def build_hands(gear):
    """red mittens with white cuffs; on skis they close around the grip"""
    for s, sx in (('L', 1), ('R', -1)):
        w, x = POINT['Hand.' + s], POINT['dir.' + s]
        if gear == 'Board': x = norm(x + A(0, .05, -.10)); up = A(-.25 * sx, -.35, 1)
        else: up = A(0, -1, 1)
        y = norm(np.cross(up, x)); z = np.cross(x, y); M = np.stack([x, y, z], 1); th = np.sign(y @ A(0, -1, 0) or 1)
        def f(p):
            q = (p - w) @ M; d = cap(q, (-.030, 0, 0), (.010, 0, 0), .0200, .0215)
            if gear == 'Board': d = smin(d, ell(q, (.045, 0, 0), (.044, .030, .0205)), .018); return smin(d, cap(q, (.022, th * .020, .004), (.050, th * .041, .008), .0125, .0108), .010)
            d = smin(d, ell(q, (.036, 0, -.002), (.032, .028, .034)), .016); return smin(d, cap(q, (.034, th * .020, .018), (.056, th * .004, .016), .0120, .0105), .010)
        v, F, n = sdf_mesh(f, w - .11, w + .11, .0052, 1500); add('Body', Piece(v, F, n, 0, sh=.02), ['Mitten'], 'Hand.' + s, .0036, omat='OutlineRibbon')
        ph, r = np.linspace(0, 2 * pi, 18, endpoint=False), []
        for a, b in ((-.006, .0235), (-.004, .0290), (.005, .0310), (.014, .0290), (.016, .0235)): r.append(w + x * a + np.outer(np.cos(ph) * b, y) + np.outer(np.sin(ph) * b, z))
        add('Body', orient(Piece(np.concatenate(r), grid_faces(5, 18, wrap=True), None, 0, sh=0.)), ['WhiteCollar'], 'Hand.' + s, .0030)
def build_hakama(U, gear):
    """pleated riding trousers, divided like an umanori hakama"""
    cfg = POSE[gear]; R = R3('z', cfg['legs_yaw']); base = A(*cfg['hips']); legs = {}; top = .158
    for s, sx in (('L', 1), ('R', -1)):
        foot = POINT['Foot.' + s]; h = base + R @ A(.050 * sx, .004, .012); a = A(foot[0], foot[1], top) + (A(.026, 0, 0) if gear == 'Board' else A(0, .004, 0)); F = norm(R @ A(0, -1, 0))
        k = (h + a) / 2 + (F * .078 if gear == 'Board' else A(.010 * sx, -.098, .012)); k[2] = .395; legs[s] = (h, k, a, F); POINT.update({'Thigh.' + s: h, 'Shin.' + s: k})
    def axis(p, s):
        h, k, a, F = legs[s]; B = []
        for u, v, t0 in ((h, k, 0), (k, a, .5)): d = v - u; t = np.clip((p - u) @ d / (d @ d), 0, 1); c = u + t[:, None] * d; B.append((np.linalg.norm(p - c, axis=1), t0 + t * .5, c))
        i = B[1][0] < B[0][0]; return tuple(np.where(i[:, None] if x.ndim > 1 else i, x, y) for x, y in zip(B[1], B[0]))
    def leg(p, s, pleat=1.):
        h, k, a, F = legs[s]; P = p.reshape(-1, 3); _, t, c = axis(P, s)
        d = smin(cap(P, h, k, .074, .086), cap(P, k, a - A(0, 0, .03), .086, .115), .05); q = P - c; S = np.cross(A(0, 0, 1), F); an = np.arctan2(q @ S, q @ F); g = sstep(.10, .7, t)
        return (d + pleat * g * .0042 * np.cos(an * 7) * (.35 + .65 * np.cos(an / 2) ** 2)).reshape(p.shape[:-1])
    def f(p): d = smin(leg(p, 'L'), leg(p, 'R'), .035); return smax(d, top - p[..., 2] + .0, .006)
    lo = np.min([np.min(legs[s][:3], 0) for s in 'LR'], 0) - .14; hi = np.max([np.max(legs[s][:3], 0) for s in 'LR'], 0) + .14; lo[2] = top - .02; v, F_, n = sdf_mesh(f, lo, hi, .0085, 9500); n = norm(.35 * grad(f, v, 6e-3) + .65 * grad(lambda p: smin(leg(p, 'L', 0), leg(p, 'R', 0), .06), v, 9e-3)); n[v[:, 2] < top + .004] = grad(f, v[v[:, 2] < top + .004], 1e-3)
    under = (v[:, 2] < top + .004) & (n[:, 2] < -.5)
    def W(v):
        dl, tl, _ = axis(v, 'L'); dr, tr, _ = axis(v, 'R'); g = sstep(-.02, .02, dr - dl); t = tl * g + tr * (1 - g); hp = sstep(.34, .04, t); sh = sstep(.36, .64, t); o = {'Hips': hp}
        for s, q in (('L', g), ('R', 1 - g)): o['Thigh.' + s] = (1 - hp) * (1 - sh) * q; o['Shin.' + s] = (1 - hp) * sh * q
        return o
    add('Body', Piece(v, F_, n, 0, sh=np.where(under, -.9, 0.)), ['Hakama'], W(v), .0046, np.where(under, .3, 1)); L, hem = [], []
    for s in 'LR':
        h, k, a, F = legs[s]; S = np.cross(A(0, 0, 1), F); C = lambda t: (h + (k - h) * np.minimum(t, .5)[:, None] * 2 + (a - k) * np.maximum(t - .5, 0)[:, None] * 2)
        for an, t0, t1 in ((-64, .22, .97), (-26, .10, .98), (26, .10, .98), (64, .22, .97), (116, .30, .95), (154, .2, .97), (-154, .2, .97), (-116, .30, .95)):
            t = np.linspace(t0, t1, 25); q = C(t) + (F * np.cos(np.radians(an)) + S * np.sin(np.radians(an))) * .095; q[:, 2] = np.maximum(q[:, 2], top + .004)
            q = project(f, q, 8); inside = np.minimum(np.abs(leg(q, 'L')), np.abs(leg(q, 'R'))) < .004
            e = np.flatnonzero(np.diff(np.r_[0, inside.astype(int), 0])); runs = e.reshape(-1, 2); i0, i1 = max(runs, key=lambda x: x[1] - x[0], default=(0, 0))
            if i1 - i0 >= 10: L.append(stroke_sdf(f, q[i0:i1:4], .0015, .0016, 16))
        an = np.linspace(0, 2 * pi, 49); q = a + np.outer(np.cos(an), F) * .09 + np.outer(np.sin(an), S) * .09; q[:, 2] = top + .014
        for _ in range(6): q = project(f, q, 1); q[:, 2] = top + .014
        hem.append(ribbon_on(q + grad(f, q) * .0016, grad(f, q), .0026, 0, True))
    for p, m in ((join(L), 'KimonoInk'), (join(hem), 'HemRed')): add('Body', p, [m], W(p.v))

# ---------------------------------------------------------------- boards, boots, backpack (gear.npz) and the cat
def part(v, n, F, M, keep):
    """sub-mesh of the faces whose first vertex passes keep"""
    f = [i for i, q in enumerate(F) if keep[q[0]]]; ids = np.unique([j for i in f for j in F[i]]); mp = np.full(len(v), -1); mp[ids] = np.arange(len(ids)); names = sorted({M[i] for i in f})
    return Piece(v[ids], [tuple(mp[j] for j in F[i]) for i in f], n[ids], [names.index(M[i]) for i in f], sh=0.), names, ids
def build_gear(gear):
    v, n, F, M, W, lab, B = gear_data(gear); pole = sum((W[g] for g in W if g.startswith('Pole')), np.zeros(len(v))) > .5; v = v.copy()
    for s in 'LR': POINT['Foot.' + s] = B['Foot.' + s] * EQ
    if gear == 'Board': POINT['Board'] = B['Board'] * EQ
    else:
        for s in 'LR': POINT['Ski.' + s] = B['Ski.' + s] * EQ
    def finish():
        k = np.zeros(len(v), bool)
        for s in 'LR':
            g = W.get('Pole.' + s)
            if g is None: continue
            i = g > .5; a = B['Pole.' + s]; h = POINT['grip.' + s]; v[i] = h + (v[i] - a) * (h[2] / a[2]); k |= i
        v[~k] *= EQ; p, names, ids = part(v, n, F, M, np.ones(len(v), bool)); add('Equipment', p, names, {g: w[ids] for g, w in W.items()}, .0036)
    return finish
def build_pack(U, gear):
    v, n, F, M, W, lab, _ = gear_data('Pack'); k = .70
    p, names, _ = part(v, n, F, M, np.ones(len(v), bool)); ren = {'Onyx': 'CatFur', 'Ice': 'Snow'}; names = [ren.get(m, m) for m in names]
    P = Frame(U.R @ R3('x', -19), (0, .085, 1.0), U((0, .012 + .088 + .036, .672)), k); add('Companion', P.piece(p), names, 'Spine', .0034)
    # the cat, head and paws over the rim, looking back at the player
    C = Frame(R3('x', -7) @ R3('z', 180), tuple(cat.HEADC), (0, .240, 1.262), 1.0); W = 'Cat'; hd = sdf_mesh(cat.skull, (-.15, -.19, .20), (.15, .08, .45), .0085, 2600)
    hn = norm(hd[2] * .25 + .75 * norm((hd[0] - cat.HEADC - A(0, 0, .004)) / A(.118, .102, .086) ** 2)); put = lambda q, m, o=0., uv=None, w=W: add('Companion', P.piece(C.piece(q)), m, w, o, uv=uv)
    put(Piece(hd[0], hd[1], hn, 0, sh=0.), ['CatFur'], .0040); o, i = cat.ears(); put(join([o, o.mirrored()]), ['CatFur'], .0036); put(join([i, i.mirrored()]), ['CatEarIn'])
    for name in ('Cat eye rims', 'Cat eyes'):
        r = REC[name]
        if name == 'Cat eyes': q = P.piece(C.piece(r['p'])); PARTS.append(dict(label='Companion', v=q.v, f=q.f, n=q.n, mat=['Paint'] * len(q.f), uv=box_uv(r['uv'], *CAT_BOX), W=prune({W: np.ones(len(q.v))}, len(q.v))))
        else: put(r['p'], ['CatInk'])
    put(REC['Cat mouth']['p'], ['CatLine', 'CatNose'])
    def chest(p):
        d = cap(p, A(0, .195, 1.06), A(0, .212, 1.20), .070, .060)
        for s in (-1, 1): d = smin(d, cap(p, A(s * .052, .235, 1.150), A(s * .058, .292, 1.146), .0225, .0200), .014); d = smin(d, ell(p, (s * .059, .304, 1.128), (.0225, .0190, .0250)), .012)
        return d
    c = sdf_mesh(chest, (-.10, .11, 1.00), (.10, .345, 1.28), .0085, 1500); q = P.piece(Piece(*c[:2], c[2], 0, sh=0.)); add('Companion', q, ['CatFur'], 'Spine', .0036)
    toes = [stroke_sdf(chest, [(s * .059 + e, .330, 1.136), (s * .059 + e, .330, 1.124), (s * .059 + e, .328, 1.112)], .0011, .0012, 8) for s in (-1, 1) for e in (-.007, .007)]; add('Companion', P.piece(join(toes)), ['CatLine'], 'Spine')
    POINT['Cat'] = P((0, .205, 1.19)); POINT['CatTop'] = P((0, .205, 1.40))
    # shoulder straps, tucked into the obi
    for k_ in (A(1, 1, 1), FLIP):
        c = spline([(.064, .128, .790), (.071, .102, .864), (.079, .052, .914), (.084, .004, .925), (.087, -.046, .899), (.088, -.084, .848), (.087, -.103, .793), (.085, -.110, .735)], 26); T = norm(np.gradient(c, axis=0)); N = norm(c - A(.045, .012, .80)); N = norm(N - T * (N * T).sum(1)[:, None]); X = np.cross(T, N)
        q = sheet(np.stack([c + X * w for w in np.linspace(-.0135, .0135, 5)], 1), .0055, (0., -.2)); q = q if k_[0] > 0 else q.mirrored(); add('Companion', U.piece(q), ['Wine'], 'Spine', .0030)

# ---------------------------------------------------------------- skeleton and the two-second loop
def skeleton(gear, U, H):
    hp = U((0, .012, .600)); b = lambda a, d, L=.08: (a, a + norm(d) * L); up = A(0, 0, 1); D = POINT; eye = H((0, -.150, head.EZ + LID))
    B = {'Root': (None, A(0, 0, 0), A(0, 0, .03)), 'Hips': ('Root', *b(hp, U.dir(up), .07)), 'Spine': ('Hips', U((0, .012, .68)), U((0, .012, .90))), 'Head': ('Spine', H((0, .014, .935)), H((0, .014, 1.20))), 'Lids': ('Head', eye, eye + H.dir(up) * .1),
         'Hair': ('Head', H((0, .10, 1.19)), H((0, .16, .97))), 'Bow': ('Head', H((0, .292, 1.268)), H((0, .34, 1.02))), 'Cat': ('Spine', D['Cat'], D['CatTop'])}
    for s in 'LR':
        B |= {'Arm.' + s: ('Spine', D['Arm.' + s], D['Forearm.' + s]), 'Forearm.' + s: ('Arm.' + s, D['Forearm.' + s], D['Hand.' + s]), 'Hand.' + s: ('Forearm.' + s, *b(D['Hand.' + s], D['dir.' + s], .07)), 'Sleeve.' + s: ('Forearm.' + s, *b(D['Sleeve.' + s], D['hang.' + s], .14)),
              'Thigh.' + s: ('Hips', D['Thigh.' + s], D['Shin.' + s]), 'Shin.' + s: ('Thigh.' + s, D['Shin.' + s], D['Foot.' + s]), 'Foot.' + s: ('Shin.' + s, *b(D['Foot.' + s], A(1, 0, 0) if gear == 'Board' else A(0, -1, 0), .09))}
        if gear == 'Skis': B |= {'Pole.' + s: ('Hand.' + s, *b(D['grip.' + s], A(0, 1, -1), .07)), 'Ski.' + s: ('Foot.' + s, *b(D['Ski.' + s], A(0, -1, 0), .09))}
    if gear == 'Board': B['Board'] = ('Root', *b(D['Board'], A(0, -1, 0), .05))
    return B
def animate(rig, B, gear):
    """carving loop; both boots stay on the board, the knees are solved for every frame"""
    V3 = lambda a: Vector(a) * SIZE; board = gear == 'Board'; pb = rig.pose.bones
    for b in pb: b.rotation_mode = 'QUATERNION'
    def rot(b, q, f):
        r = pb[b].bone.matrix_local.to_quaternion(); pb[b].rotation_quaternion = r.inverted() @ q @ r; pb[b].keyframe_insert('rotation_quaternion', frame=f, group=b)
    def turn(b, ax, deg, f): rot(b, Quaternion(Vector(ax).normalized(), math.radians(deg)), f)
    def move(b, d, f): pb[b].location = pb[b].bone.matrix_local.to_quaternion().inverted() @ d; pb[b].keyframe_insert('location', frame=f, group=b)
    S = math.sin; OPEN = [(0, 1), (30, 1), (31, .84), (32, .39), (33, SHUT), (34, SHUT), (35, .35), (36, .87), (37, 1), (48, 1)]
    for f in range(49):
        t = 2 * pi * f / 48; lean = S(t); shift = Vector((.020 * lean, .010 * S(2 * t), -.020 * lean * lean) if board else (.014 * lean, 0, -.016 * S(t) ** 2)); move('Hips', shift, f)
        for s in 'LR':
            a, k, p = V3(B['Thigh.' + s][1]), V3(B['Shin.' + s][1]), V3(B['Foot.' + s][1]); u, v = (k - a).length, (p - k).length; h = a + shift; ax = (p - h).normalized(); d = (p - h).length; assert abs(u - v) < d < u + v, (gear, f, s)
            m = (d * d + u * u - v * v) / (2 * d); pole = k - h; pole = (pole - ax * ax.dot(pole)).normalized(); kn = h + ax * m + pole * math.sqrt(u * u - m * m)
            up, lo = (k - a).rotation_difference(kn - h), (p - k).rotation_difference(p - kn); rot('Thigh.' + s, up, f); rot('Shin.' + s, up.inverted() @ lo, f); rot('Foot.' + s, lo.inverted(), f)
        turn('Spine', (0, 1, .26), (5.0 if board else 4.0) * lean, f); turn('Head', (0, 1, .14), -3.4 * lean, f); turn('Cat', (0, .12, 1), 10 * S(t - .5), f)
        q = Quaternion((1, 0, 0), math.radians(3.2 + 2.8 * S(2 * t - 1.1))) @ Quaternion((0, 1, 0), math.radians(-4.5 * S(t - .7))); rot('Hair', q, f)
        q = Quaternion((1, 0, 0), math.radians(5 + 5 * S(2 * t - .6))) @ Quaternion((0, 1, 0), math.radians(-5 * S(t - .9))); rot('Bow', q, f)
        for s, k in (('L', 1), ('R', -1)):
            turn('Arm.' + s, (0, 1, .3), (-6 if board else -3.4) * lean, f); turn('Forearm.' + s, (1, 0, 0), (5 if board else 2.5) * k * lean, f)
            q = Quaternion((1, 0, 0), math.radians(5 * S(2 * t - .9 - .5 * k))) @ Quaternion((0, 1, 0), math.radians((7 if board else 4) * S(t - 1.0))); rot('Sleeve.' + s, q, f)
            if not board: turn('Pole.' + s, (1, 0, 0), -2.6 * k * lean, f)
        o = float(np.interp(f, *zip(*OPEN))); pb['Lids'].scale = (1, o, 1); pb['Lids'].keyframe_insert('scale', frame=f, group='Lids'); move('Lids', Vector(HEAD_FRONT) * (.0055 * SIZE * (1 - o) / (1 - SHUT)), f)
    rig.animation_data.action.name = 'Glide'; s = bpy.context.scene; s.render.fps = 24; s.frame_start, s.frame_end = 0, 48; s.frame_set(0)

def material(name, tex):
    m = bpy.data.materials.get(name + '_') or bpy.data.materials.new(name + '_'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); m.use_backface_culling = True
    lit = {**{k: v[0] for k, v in CEL.items()}, **OUTLINE, 'Paint': 'FFFFFF'}[name]; m.diffuse_color = lin(lit)
    if name in OUTLINE or name == 'Paint': s = N.new('ShaderNodeBackground'); col = s.inputs['Color']                  # exported as KHR_materials_unlit
    else: s = N.new('ShaderNodeBsdfPrincipled'); col = s.inputs['Base Color']; s.inputs['Roughness'].default_value = .85; s.inputs['Metallic'].default_value = 0.
    col.default_value = lin(lit); L.new(s.outputs[0], out.inputs['Surface'])
    if name in ('Complexion', 'Paint'): t = N.new('ShaderNodeTexImage'); t.image = tex; L.new(t.outputs['Color'], col)
    if name in CEL: _, sh, thr, soft, w = CEL[name]; m['shade'] = '#' + sh; m['threshold'] = thr; m['softness'] = soft; m['light'] = w
    return m
def assemble(gear, B, tex):
    sc = bpy.context.scene; arm = bpy.data.armatures.new('KiyoneRig'); rig = bpy.data.objects.new(f'Kiyone-{gear}', arm); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; arm.display_type = 'STICK'
    bpy.ops.object.mode_set(mode='EDIT')
    for b, (par, a, e) in B.items():
        x = arm.edit_bones.new(b); x.head, x.tail = Vector(a) * SIZE, Vector(e) * SIZE
        if par: x.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT'); obs = [rig]
    for p in PARTS: p['v'][:, 2] = np.maximum(p['v'][:, 2], 0)                       # the outline may not reach below the board
    for label in ('Body', 'Companion', 'Equipment', 'Ribbon'):
        ps = [p for p in PARTS if p['label'] == label]; off = np.cumsum([0] + [len(p['v']) for p in ps]); V = np.concatenate([p['v'] for p in ps]) * SIZE; F = [tuple(i + o for i in q) for p, o in zip(ps, off) for q in p['f']]; names = [m for p in ps for m in p['mat']]
        order = [m for m in [*CEL, 'Paint', *OUTLINE] if m in set(names)]; me = bpy.data.meshes.new(label); me.from_pydata(V.tolist(), [], F)
        for m in order: me.materials.append(material(m, tex))
        me.polygons.foreach_set('material_index', [order.index(m) for m in names]); me.polygons.foreach_set('use_smooth', [True] * len(F)); idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx)
        me.uv_layers.new(name='Surface').data.foreach_set('uv', np.concatenate([p['uv'] for p in ps]).astype(np.float32)[idx].ravel()); me.normals_split_custom_set_from_vertices(norm(np.concatenate([p['n'] for p in ps])).tolist())
        ob = bpy.data.objects.new(label, me); sc.collection.objects.link(ob); ob.parent = rig; ob.modifiers.new('Rig', 'ARMATURE').object = rig; obs.append(ob)
        for p, o in zip(ps, off):
            for b, w in p['W'].items():
                g = ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
                for val in np.unique(w[w > 0]): g.add((np.nonzero(w == val)[0] + int(o)).tolist(), float(val), 'REPLACE')
        print(f'{label:10s} verts {len(V):6d} tris {sum(len(q) - 2 for q in F):6d} materials {len(order)}', {m: sum(len(q) - 2 for q, x in zip(F, names) if x == m) for m in order})
    return rig, obs

HEAD_FRONT = None
def build(gear):
    global HEAD_FRONT
    reset(); REC.clear(); PARTS.clear(); POINT.clear(); cfg = POSE[gear]
    for m in (head, hair, cat): m.make = recorder
    flat('Outline', '120B0C', outline=True); head.build(); hs = hair.build(); head.hair_shadow([o for o in hs if o.name in ('Hair bangs', 'Hair side locks', 'Hair cap')])
    U = Frame(R3('z', cfg['yaw']) @ R3('x', cfg['lean']), (0, .012, .600), cfg['hips']); px, yz, ry = cfg['head']; H = Frame(R3('z', yz) @ R3('x', px) @ R3('y', ry), (0, .014, .935), U((0, .014, .935))); HEAD_FRONT = tuple(H.dir(A(0, -1, 0)))
    build_head(H, U); cat.materials(); cat.eyes(); z = .2985; x = np.array([-.0062, 0, .0062, .0030, 0, -.0030]); zz = z + np.array([.0016, .0026, .0016, -.0018, -.0030, -.0018])
    nose = Piece(cat.front(cat.skull, x, zz, .0016), [(0, 5, 4, 1), (1, 4, 3, 2)], np.tile(A(0, -1, 0), (6, 1)), 1); REC['Cat mouth'] = dict(p=join([*[stroke_sdf(cat.skull, [(s * .0005, -.165, .2860), (s * .0085, -.160, .2812), (s * .0180, -.155, .2855)], .0011, .0012, 12) for s in (-1, 1)], nose]))
    tex = atlas(); build_torso(U); build_sleeves(U, gear)
    for s in 'LR': POINT['grip.' + s] = POINT['Hand.' + s] + POINT['dir.' + s] * .036
    gear_done = build_gear(gear); build_hands(gear); build_hakama(U, gear); gear_done(); build_pack(U, gear); B = skeleton(gear, U, H)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    rig, obs = assemble(gear, B, tex)
    for m in bpy.data.materials: m.name = m.name.rstrip('_')
    animate(rig, B, gear); bpy.data.orphans_purge(do_recursive=True); os.makedirs(OUT, exist_ok=True)
    for c in list(bpy.context.scene.collection.children): bpy.context.scene.collection.children.unlink(c)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/Kiyone-{gear}.blend', compress=True)
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/Kiyone-{gear}.glb', export_format='GLB', use_selection=True, export_yup=True, export_skins=True, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_range=True, export_armature_object_remove=True,
                              export_extras=True, export_texcoords=True, export_normals=True, export_materials='EXPORT', export_image_format='JPEG', export_jpeg_quality=90, export_cameras=False, export_lights=False)
    print('exported', gear, len(B), 'bones', os.path.getsize(f'{OUT}/Kiyone-{gear}.glb'), 'bytes')
if __name__ == '__main__':
    for g in (sys.argv[2:] or ['Board', 'Skis']): build(g)
    sys.stdout.flush(); os._exit(0)                                              # the bpy module can crash while it unloads the glTF add-on
