"""Check exported GLB as well as source rigs. Run from Blender in background."""
from pathlib import Path
import bpy, sys
from mathutils import Vector
src=Path(sys.argv[sys.argv.index("--")+1]).resolve()
if src.suffix==".blend":
    bpy.ops.wm.open_mainfile(filepath=str(src))
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps=24
    bpy.ops.import_scene.gltf(filepath=str(src))
sc=bpy.context.scene
rig=next(o for o in sc.objects if o.type=='ARMATURE')
parts=[o for o in sc.objects if o.type=='MESH' and o.find_armature()==rig]
single='Board' in rig.data.bones
assert len(parts)==4 and len(rig.data.bones)==(20 if single else 23)+3*('Hair' in rig.data.bones)
assert all(1<=len(v.groups)<=2 and abs(sum(g.weight for g in v.groups)-1)<1e-5
           and all(g.weight>0 for g in v.groups)
           for o in parts for v in o.data.vertices)
assert any(len(v.groups)==2 for o in parts for v in o.data.vertices)
if src.suffix=='.blend':
    assert any(i.packed_file and i.name.startswith(('Kiyone-Atlas','Kiyone-Skin')) for i in bpy.data.images)
sc.frame_set(0)
vertices=[o.matrix_world@v.co for o in parts for v in o.data.vertices]
bounds=[tuple(round(f(v[i] for v in vertices),5) for f in [min,max]) for i in range(3)]
print('Rest XYZ bounds (Blender)',bounds)
assert abs(bounds[2][0])<.0001
def sample(frame):
    sc.frame_set(frame)
    return {b.name:b.matrix.copy() for b in rig.pose.bones}
def diff(a,b):
    return max(abs(x-y) for r,t in zip(a,b) for x,y in zip(r,t))
rest=sample(0)
peak=drift=0
for f in range(49):
    current=sample(f)
    for k in (['Board'] if single else ['Ski.L','Ski.R'])+['Root','Foot.L','Foot.R']:
        drift=max(drift,diff(current[k],rest[k]))
    peak=max(peak,diff(current['Spine'],rest['Spine']))
    if f==33: assert current['Lids'].to_3x3().determinant() < .08
print('max bone matrix drift:',drift)
assert drift<1e-5, drift
assert peak>.05 and all(diff(current[k],rest[k])<1e-5 for k in rest)
print("PASS",src.name,"49 samples, fixed board(s) and boots, blink, spine and loop")
