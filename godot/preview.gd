extends Node3D
# Godot 4.x. The GLB faces +Z. Rotate the outer node for a -Z controller.
var model: Node3D
var player: AnimationPlayer
var cam: Camera3D
var angle := -0.58
var use_board := true
const BOARD = preload("res://Kiyone-Board.glb")
const SKIS = preload("res://Kiyone-Skis.glb")


func switch_model(single: bool) -> bool:
    use_board = single
    if is_instance_valid(model):
        remove_child(model)
        model.queue_free()
    model = (BOARD if single else SKIS).instantiate() as Node3D
    add_child(model)
    var rig := model.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
    player = model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
    var meshes := model.find_children("*", "MeshInstance3D", true, false)
    print("Kiyone ", "Board" if single else "Skis", " bones=",rig.get_bone_count(),
          " meshes=", meshes.size(), " animations=", player.get_animation_list())
    if rig.get_bone_count() != (23 if single else 26) or meshes.size()!=4 or not player.has_animation("Glide"):
        return false
    var clip := player.get_animation("Glide")
    clip.loop_mode = Animation.LOOP_LINEAR
    player.play("Glide")
    player.advance(0.0)
    var spine := rig.find_bone("Spine")
    var neutral := rig.get_bone_global_pose(spine)
    var stationary := ["Root", "Foot.L", "Foot.R"]
    stationary.append_array(["Board"] if single else ["Ski.L", "Ski.R"])
    var original := {}
    for bone in stationary:
        var idx := rig.find_bone(bone)
        if idx < 0: return false
        original[idx] = rig.get_bone_global_pose(idx)
    player.advance(0.5)
    var lean := neutral.basis.get_rotation_quaternion().angle_to(rig.get_bone_global_pose(spine).basis.get_rotation_quaternion())
    print("Glide seconds=", clip.length, " lean=", rad_to_deg(lean), " degrees")
    if lean < 0.05 or abs(clip.length - 2.0) > 0.01: return false
    var peak := 0.0
    for frame in range(49):
        player.seek(frame/24.0,true)
        for idx in original:
            var pose := rig.get_bone_global_pose(idx)
            peak = maxf(peak,pose.origin.distance_to(original[idx].origin))
    print("Stationary joint peak displacement (m) ",peak)
    if peak > 0.0001: return false
    player.seek(0,true)
    return true

func _ready() -> void:
    if not switch_model(true):
        push_error("Snowboard rig validation failed")
        get_tree().quit(1)
        return
    if DisplayServer.get_name() == "headless":
        if not switch_model(false):
            push_error("Ski rig validation failed")
            get_tree().quit(1)
            return
        print("PASS Godot, two models")
        get_tree().quit()
        return
    cam = Camera3D.new()
    add_child(cam)
    cam.fov = 33
    cam.current = true
    var env := Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color("d7edf6")
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = Color("e9efff")
    env.ambient_light_energy = 0.72
    cam.environment = env
    for p in [Vector3(2,4,4), Vector3(-2,2,-4)]:
        var light := DirectionalLight3D.new()
        add_child(light)
        light.position = p
        light.look_at(Vector3.ZERO)
        light.light_energy = 1.2 if p.z > 0 else 0.75
    var label := Label.new()
    label.text = "  KIYONE    /    Left & Right   Rotate      Space   Play or pause      B   Rear      Tab   Board / Skis"
    label.add_theme_color_override("font_color", Color("192940"))
    add_child(label)

func _process(delta: float) -> void:
    if not cam: return
    angle += Input.get_axis("ui_left", "ui_right") * delta * 1.9
    cam.position = Vector3(3.72*sin(angle),1.78,3.72*cos(angle))
    cam.look_at(Vector3(0,0.74,0))

func _unhandled_key_input(event: InputEvent) -> void:
    if not event.is_pressed() or event.is_echo(): return
    if event.keycode == KEY_B: angle = PI + (0.39 if use_board else 0.0)
    if event.keycode == KEY_TAB: switch_model(not use_board)
    if event.keycode == KEY_SPACE:
        if player.is_playing(): player.pause()
        else: player.play()
