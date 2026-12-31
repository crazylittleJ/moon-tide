"""Render an actual imported GLB, never a substitute illustration.
Run blender -b --factory-startup -P tests/studio.py -- docs/assets/Kiyone-Board.glb preview.png 1800
"""
import bpy,sys
from mathutils import Vector as V
from math import radians
from pathlib import Path
src,dst,w=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=24
bpy.ops.import_scene.gltf(filepath=str(Path(src).resolve()))
sc.frame_set(5)
rig=next(o for o in sc.objects if o.type=='ARMATURE')
print("Roundtrip",len(rig.data.bones),[a.name for a in bpy.data.actions])
assert 'Head' in rig.data.bones
# Three collection instances of one imported asset.
col=bpy.data.collections.new('Ski model')
for obj in list(sc.objects):
    # Ignore the Blender importer’s auxiliary bone display sphere.
    if obj.type=="MESH" and not obj.modifiers: obj.hide_render=True
    for c in list(obj.users_collection): c.objects.unlink(obj)
    col.objects.link(obj)
for i,(x,y,angle) in enumerate([(-1.57,0,8),(-.035,0,-54),(1.59,0,159)]):
    ob=bpy.data.objects.new('View'+str(i),None)
    sc.collection.objects.link(ob)
    ob.instance_type='COLLECTION'
    ob.instance_collection=col
    ob.location=(x,y,.001)
    ob.rotation_euler.z=radians(angle)
sc.world=bpy.data.worlds.new('Daylight')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.59,.71,1,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.58
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0))
mat=bpy.data.materials.new('Glacier')
mat.use_nodes=True
mat.node_tree.nodes["Principled BSDF"].inputs[0].default_value=(.50,.73,.94,1)
bpy.context.object.data.materials.append(mat)
def aim(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
for loc,power,color,size in [((-3,-4,6),480,(1,.86,.76),4),((3,-3,3.5),210,(.79,.88,1),4),
                              ((2,3,4.5),550,(.93,.86,1),3)]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    o=bpy.context.object
    o.data.energy=power
    o.data.color=color
    o.data.shape='DISK'
    o.data.size=size
    aim(o,(0,0,.7))
bpy.ops.object.camera_add(location=(0,-9,3.39))
sc.camera=bpy.context.object
aim(sc.camera,(0,0,.725))
sc.camera.data.type='ORTHO'
sc.camera.data.ortho_scale=4.94
sc.render.engine='CYCLES'
sc.cycles.samples=54
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.03
sc.cycles.adaptive_min_samples=14
sc.cycles.max_bounces=3
sc.cycles.use_denoising=False
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_x=int(w)
sc.render.resolution_y=int(int(w)*.448)
sc.render.resolution_percentage=100
sc.render.filepath=str(Path(dst).resolve())
bpy.ops.render.render(write_still=True)
