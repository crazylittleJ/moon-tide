# Kiyone · A 3D design between realism and chibi

[繁體中文](KIYONE.md) ｜ **English**

[README](README.en.md) · [Portrait](https://crazylittlej.github.io/moon-tide/studio.html#face) · [Snowboard](https://crazylittlej.github.io/moon-tide/studio.html) · [Skis](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis)

![Kiyone in close-up, on skis and on a snowboard](art/kiyone.webp)

## Character design

Kiyone’s front, three-quarter and side references guided the new adult silhouette, roughly five heads tall. A shorter jaw, rounded cheeks and amber eyes give her a softer, playful look. Sculpted facial features and a balanced riding stance retain a sense of realism. In a crouch with boots on, she measures about 1.63 m from the base of the board to the crown. The slope, peaks, ringed moon, cloud sea and floating islands retain the cel-shaded look.

- **Front**　A broken fringe reveals the eyebrows. Uneven locks frame the cheeks. The dark, wrap-front jacket has an ivory lining and plum blossom embroidery at the cuffs and hem.
- **Profile**　The upper layers sweep back over the ears, exposing the sculpted rims and pearl studs. The lower layers end at the nape.
- **Back**　Two uneven streamers hang from a bow tied slightly to Kiyone’s left. The golden-eyed cat peeks over a red backpack, with room to turn its head.

## Jacket construction

Open the [upper-body view](https://crazylittlej.github.io/moon-tide/studio.html#jacket) and switch between skis and snowboard. The dark knit collar sits inside the ivory and red lapels. The small embroidered moon and its ring echo the sky over the course.

- `dress()` shapes the jacket at the ribs and waist. The diagonal folds turn toward the point where the wrap tucks under the sash.
- `facing()` carries a continuous fold from the sash around the nape. The gold threads of the sash share the same mesh as the silk.
- `sleeve()` uses a curved shoulder and elbow path. The arm, forearm and torso share control of the sleeve as Kiyone moves. The straps follow the surface of the jacket and connect to the carrier at the back.

## Face, proportions and movement

The [Blender generator](build_kiyone.py) builds a continuous head from cross sections. The `sculpt()` function shapes the eye sockets, nose bridge and wings, cupid’s bow and jaw. The ears, upper lashes and individual locks have their own geometry. The `portrait()` function maps an [AI-generated portrait of a fictional character](model/Kiyone-Skin.jpg) to the mesh for iris color, eyebrows and skin detail. No person was scanned. When replacing this image, keep the dimensions and facial landmarks or update both the UV mapping and eye positions in the shader.

The `place()` function controls head width, depth and jaw length. The `pose_point()` function adjusts the torso, limbs and rest skeleton together. Boots, bindings and boards keep their original placement.

The face holds a slight smile. A `Lids` bone drives blinking. The eyes and mouth use painted detail. Independent gaze, speech animation and expression changes are outside this rig. Both models use a two-second `Glide` loop at 24 fps. Blended weights smooth the shoulders, elbows, waist and knees. The snowboard stance turns sideways. The ski stance faces forward with poles in hand. Boots and boards stay planted throughout the pose cycle.

| Material | Base colors in sRGB |
| --- | --- |
| Hair and shadow | `#241E21` · `#1A171B` |
| Ribbon and folds | `#B90E2B` · `#7D0A23` |
| Jacket and gold embroidery | `#242537` · `#D69A53` |

The slope and Gear Studio use the same [Babylon.js shader](docs/kiyone.js). Soft light and reflected snow bring out the curves of Kiyone’s face. The jacket, ribbon, cat, backpack and snow gear use three tones with warm rim lighting. Hair highlights and twill are most visible in close-ups and fade at riding distance. Each GLB includes geometry, skeleton, animation and portrait texture. Lighting and materials will look different in Blender and Godot.

## Models and checks

| Model | Triangles | Bones | glTF report |
| --- | ---: | ---: | --- |
| [Snowboard](docs/assets/Kiyone-Board.glb) | 154,816 | 20 | [Board](tests/validation-Board.json) |
| [Skis](docs/assets/Kiyone-Skis.glb) | 155,892 | 23 | [Skis](tests/validation-Skis.json) |

Blender uses meters with +Z up and −Y forward. The GLBs use +Y up and +Z forward. After rebuilding both assets as described in the [README](README.en.md), run these checks using the same `BLENDER` path. They sample frames 0 through 48 to test planted gear and boots, loop closure, blinking and ribbon clearance. The backing of the knot intentionally touches the hair.

The jacket test checks sleeve continuity, self-intersections and contact with the carrier across the same 49 frames.

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_clearance.py -- rebuild
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_jacket.py -- rebuild
for gear in Board Skis; do
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "rebuild/Kiyone-$gear.blend"
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "docs/assets/Kiyone-$gear.glb"
done
```
