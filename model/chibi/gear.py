"""Board, skis, boots and backpack drawn for the first-generation Kiyone, kept as plain arrays in gear.npz.
   python gear.py DIR      re-extracts them from the Kiyone-Board.glb / Kiyone-Skis.glb of commit 069f23d in DIR"""
import os, sys, json
import numpy as np
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gear.npz')
def load(name):
    """Board | Skis | Pack -> vertices, normals, faces, material names, {bone: weights}, island labels, {bone: head}"""
    d = np.load(FILE); meta = json.loads(str(d['meta']))[name]; q = d[name + '_f']
    return d[name + '_v'].astype(float), d[name + '_n'].astype(float), [tuple(int(i) for i in f) for f in q], [meta['mats'][i] for i in d[name + '_m']], {b: w.astype(float) for b, w in zip(meta['groups'], d[name + '_w'])}, d[name + '_l'], {b: np.array(p) for b, p in meta['bones'].items()}

def extract(folder):
    import bpy
    from kit import norm
    def old_glb(gear, name):
        """one mesh of the first-generation GLB in Blender axes -> v, n, faces, material names, {group: weights}, island labels"""
        have = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{folder}/Kiyone-{gear}.glb'); new = [o for o in bpy.data.objects if o not in have]; rig = next(o for o in new if o.type == 'ARMATURE'); rig.data.pose_position = 'REST'
        o = next(o for o in new if o.type == 'MESH' and o.name.split('.')[0] == name); me = o.data; n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        nn = np.zeros((n, 3)); idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx); ln = np.array([c.vector[:] for c in me.corner_normals]); np.add.at(nn, idx, ln)
        F = [tuple(p.vertices) for p in me.polygons]; M = [me.materials[p.material_index].name.split('.')[0] for p in me.polygons]; W = {g.name: np.zeros(n) for g in o.vertex_groups}
        for x in me.vertices:
            for g in x.groups: W[o.vertex_groups[g.group].name][x.index] = g.weight
        _, k = np.unique(np.round(v, 4), axis=0, return_inverse=True); k = k.ravel(); p = np.arange(k.max() + 1)
        def find(i):
            while p[i] != i: p[i] = p[p[i]]; i = p[i]
            return i
        for q in F:
            for j in q[1:]: p[find(k[j])] = find(k[q[0]])
        lab = np.array([find(i) for i in k]); bones = {b.name: np.array(b.head_local) for b in rig.data.bones}
        for x in new: bpy.data.objects.remove(x)
        return v, norm(nn), F, M, W, lab, bones
    out, meta = {}, {}
    for name, gear, mesh in (('Board', 'Board', 'Equipment'), ('Skis', 'Skis', 'Equipment'), ('Pack', 'Skis', 'Companion')):
        bpy.ops.wm.read_factory_settings(use_empty=True); v, n, F, M, W, lab, bones = old_glb(gear, mesh); keep = np.ones(len(v), bool)
        if name == 'Pack':                                       # the bag, its lid and the curled tail; straps and the old cat stay behind
            keep[:] = False
            for l in np.unique(lab):
                i = lab == l; lo, hi = v[i].min(0), v[i].max(0); mats = {M[q] for q, f in enumerate(F) if lab[f[0]] == l}; cat_old = mats & {'Onyx', 'OnyxLight', 'OnyxDark', 'EarFelt', 'IrisAmber', 'IrisGold', 'Ice', 'Whisker'}
                tail = mats == {'Onyx'} and hi[0] > .25; lid = mats == {'Onyx'} and lo[1] < .1; star = mats == {'Ice'} and hi[2] < 1.05
                if lo[1] > .05 and not (mats == {'Brass'} and .15 < hi[2] - 1. < .19 and hi[0] < .004 and lo[2] > 1.158) and (not cat_old or tail or lid or star): keep |= i
        f = [i for i, q in enumerate(F) if keep[q[0]]]; ids = np.unique([j for i in f for j in F[i]]); mp = np.full(len(v), -1); mp[ids] = np.arange(len(ids)); mats = sorted({M[i] for i in f}); groups = [b for b in W if W[b][ids].max() > 0]
        out |= {name + '_v': v[ids].astype(np.float32), name + '_n': n[ids].astype(np.float32), name + '_f': np.array([[mp[j] for j in F[i]] for i in f], np.uint16), name + '_m': np.array([mats.index(M[i]) for i in f], np.uint8), name + '_w': np.array([W[b][ids] for b in groups], np.float32), name + '_l': np.unique(lab[ids], return_inverse=True)[1].astype(np.uint16)}
        meta[name] = dict(mats=mats, groups=groups, bones={b: [float(x) for x in p] for b, p in bones.items()}); print(name, len(ids), 'vertices', len(f), 'triangles', mats)
    np.savez_compressed(FILE, meta=json.dumps(meta), **out)
if __name__ == '__main__': extract(os.path.abspath(sys.argv[1])); sys.stdout.flush(); os._exit(0)
