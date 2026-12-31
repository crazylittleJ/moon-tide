"""Check the two continuous sleeves in each Blender source over a glide.
Run blender -b --factory-startup --python-exit-code 1 -P tests/check_jacket.py -- rebuild
"""
from collections import defaultdict
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree


def sleeve_components(body):
    """Find the closed wool shells by topology, independent of vertex order."""
    mesh = body.data
    wool = [tuple(p.vertices) for p in mesh.polygons
            if mesh.materials[p.material_index].name == 'Wool']
    incident = defaultdict(set)
    for i, face in enumerate(wool):
        for vertex in face:
            incident[vertex].add(i)
    pieces = {}
    for side in ('.L', '.R'):
        shoulder = body.vertex_groups['Arm' + side].index
        elbow = body.vertex_groups['Forearm' + side].index
        def anchors(group):
            return {v.index for v in mesh.vertices if v.index in incident and
                    any(g.group == group and g.weight > .9 for g in v.groups)}
        upper, lower = anchors(shoulder), anchors(elbow)
        assert upper and lower, side
        stack = [next(iter(upper))]
        visited = set()
        faces = set()
        while stack:
            v = stack.pop()
            if v in visited:
                continue
            visited.add(v)
            for i in incident[v] - faces:
                faces.add(i)
                stack.extend(wool[i])
        assert (upper | lower) <= visited, (side, 'sleeve split at the elbow')
        pieces[side] = [wool[i] for i in sorted(faces)]
    assert set(pieces['.L']).isdisjoint(pieces['.R'])
    return pieces


def check(source):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    body = scene.objects['Body']
    bag = scene.objects['Companion']
    sleeves = sleeve_components(body)
    for frame in range(49):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        graph.update()
        pack = BVHTree.FromObject(bag, graph)
        obj = body.evaluated_get(graph)
        space = bag.matrix_world.inverted() @ obj.matrix_world
        points = [space @ v.co
                  for v in obj.data.vertices]
        for side, faces in sleeves.items():
            shell = BVHTree.FromPolygons(points, faces)
            assert not shell.overlap(pack), (source, frame, side, 'hits carrier')
            for i, j in shell.overlap(shell):
                if i < j:
                    assert not set(faces[i]).isdisjoint(faces[j]), (
                        source, frame, side, 'sleeve self-intersection', i, j)
    print('PASS', source.name, 'both continuous sleeves, self and carrier clearance, 49 samples')


folder = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
for gear in ('Board', 'Skis'):
    check(folder / ('Kiyone-' + gear + '.blend'))
