"""Builds Kiyone and her cat from scratch.  python build.py OUT.blend   (see README.md for the packages)"""
import sys, time, os
from kit import *; import head, hair, kimono, cat, rig
NOTE = """小潔 Kiyone 與黑貓｜賽璐璐 Q 版模型

【看模型】 視窗右上角選「材質預覽」(Z 鍵 > Material Preview)。數字鍵盤 0 切換鏡頭視角，滑鼠中鍵旋轉。空白鍵播放。
【換動作】 選 Rig 集合裡的「Kiyone rig」，在 Dope Sheet > Action Editor 選 Idle（待機）或 Clue（發現線索）。
【改表情】 選「Kiyone rig」，Object Properties > Custom Properties 有 16 個 0~1 的滑桿。先把 Action 解除連結(X)，數值才不會被動畫蓋掉。
    blink 眨眼 / smile_eyes 笑眼 / mouth_smile 微笑 / mouth_open 開口笑 / mouth_o 小驚訝 / mouth_worry 不安的嘴 / mouth_serious 認真的嘴
    brow_worry 八字眉 / brow_serious 認真眉 / brow_up 抬眉 / look_left, look_right, look_up, look_down 視線 / pupil_small 瞳孔縮小 / cat_blink 黑貓眨眼
【改光影】 移動 Lights 集合的三個空物件 Key / Back / Rim Light，明暗交界會跟著變。這個模型不需要真正的燈。
【改顏色】 Shader Editor 選材質，調 Cel Shade 節點的 Lit（亮部）與 Shade（暗部）。
【改線條粗細】 各物件 Modifiers > Outline (inverted hull) > Thickness。
"""
def stage():
    flat('Outline', '120B0C', outline=True)
def floor():
    """soft contact shadow under both figures"""
    m = bpy.data.materials.new('Contact shadow'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = lin('B9AAA6')
    tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'sh'; L.new(a.outputs['Fac'], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'; MAT['Shadow'] = m; P = []
    for c, rx, ry in ((A(0, 0, -.0045), .235, .185), (A(*cat.AT[:2], -.0050), .175, .165)):
        K, R = 48, 12; th = np.linspace(0, 2 * np.pi, K, endpoint=False); r = np.linspace(0, 1, R); V = np.concatenate([c + np.stack([rx * q * np.cos(th), ry * q * np.sin(th), 0 * th], -1) for q in r])
        P.append(Piece(V, grid_faces(R, K, wrap=True), np.tile(A(0, 0, 1), (len(V), 1)), 0, sh=np.repeat(.75 * (1 - sstep(.30, 1, r)), K)))
    make('Contact shadow', join(P), ['Shadow'], 'Stage', outline=0)
def build():
    reset(); stage(); head.build(); H = hair.build(); head.hair_shadow([o for o in H if o.name in ('Hair bangs', 'Hair side locks', 'Hair cap')]); kimono.build(); cat.build(); floor()
    return rig.build()
def camera():
    c = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); coll('Stage').objects.link(c); c.data.lens = 108; c.data.sensor_width = 36
    t = Vector((-.085, 0, .765)); a, b = math.radians(22), math.radians(4); c.location = t + Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * 5.2; c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = c; return c
def finish(path):
    s = bpy.context.scene; camera(); s.render.engine = 'BLENDER_EEVEE' if bpy.app.version >= (5, 0, 0) else 'BLENDER_EEVEE_NEXT'; s.eevee.taa_render_samples = 32; s.render.resolution_x, s.render.resolution_y = 1400, 1800; s.render.resolution_percentage = 100
    p = bpy.data.objects.get('PreviewCam'); p and bpy.data.objects.remove(p)
    for sc in bpy.data.screens:
        for ar in sc.areas:
            if ar.type == 'VIEW_3D':
                v = ar.spaces[0]; v.shading.type = 'MATERIAL'; v.shading.show_backface_culling = True; v.shading.use_scene_world = True; v.shading.use_scene_lights = True; v.clip_start = .01
                if sc.name == 'Layout': v.region_3d.view_perspective = 'CAMERA'; v.overlay.show_floor = v.overlay.show_axis_x = v.overlay.show_axis_y = v.overlay.show_cursor = False
    t = bpy.data.texts.new('使用說明 README'); t.write(NOTE); t.cursor_set(0); s.display.shading.show_backface_culling = True
    bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True)
if __name__ == '__main__':
    t = time.time(); ob = build(); rig.idle(ob); rig.clue(ob); finish(sys.argv[1]); print('saved', sys.argv[1], round(time.time() - t, 1), 's')
