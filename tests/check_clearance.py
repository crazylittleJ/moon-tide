"""Check the lower rear bow against the cat on every exported pose.
Run blender -b --factory-startup --python-exit-code 1 -P tests/check_clearance.py -- rebuild
"""
from pathlib import Path
import sys
import bpy
from mathutils.bvhtree import BVHTree

folder = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
for gear in ['Board', 'Skis']:
    bpy.ops.wm.open_mainfile(filepath=str(folder / ('Kiyone-' + gear + '.blend')))
    scene = bpy.context.scene
    ribbon = scene.objects['Ribbon']
    companion = scene.objects['Companion']
    body = scene.objects['Body']
    for frame in range(49):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        graph.update()
        bow = BVHTree.FromObject(ribbon, graph)
        assert not bow.overlap(BVHTree.FromObject(companion, graph)), (gear, frame, 'cat')
        # The dark centre of the knot is deliberately fastened to the hair.
        for index, other in bow.overlap(BVHTree.FromObject(body, graph)):
            material = ribbon.data.materials[ribbon.data.polygons[index].material_index]
            contact = body.data.materials[body.data.polygons[other].material_index]
            assert material.name == 'RibbonWine' and contact.name.startswith('Hair'), (
                gear, frame, material.name, contact.name)
    print('PASS', gear, 'bow and cat clearance for all 49 samples')
