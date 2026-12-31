# Kiyone in 3D · Design A, Quiet Elegance (清雅)

[繁體中文](KIYONE.md) ｜ **English**

[README](README.en.md) · [Portrait](https://crazylittlej.github.io/moon-tide/studio.html#face) · [Snowboard](https://crazylittlej.github.io/moon-tide/studio.html) · [Skis](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis)

![A close look at Kiyone’s Quiet Elegance design](art/kiyone.webp)

## Character design

This version of Design A, Quiet Elegance, gives Kiyone slightly slimmer cheeks. She keeps her almond-shaped amber eyes, rounded nose tip, and soft coral lips with a hint of a smile. Open the [close-up view](https://crazylittlej.github.io/moon-tide/studio.html#face) and rotate slowly from the front to the side to see how the cheeks taper into the jaw and how the nose, upper lip, and chin project in profile.

Kiyone is an adult character with proportions between realism and chibi, roughly five heads tall. In a crouch with boots on, she measures about 1.63 m from the base of the board to the crown. Her short half-up hairstyle, wrap-front snow jacket, and the Japanese cel-shaded course carry over from the previous design.

- **Front**　Wispy bangs reveal the brows. Locks of different lengths frame the cheeks. The dark, wrap-front jacket has an ivory lining and plum blossom embroidery at the cuffs and hem.
- **Profile**　The upper layers sweep back over the ears, exposing the sculpted rims and pearl studs. The lower layers end at the nape.
- **Back**　Two uneven streamers hang from a bow tied slightly to Kiyone’s left. The golden-eyed cat peeks over a red backpack, with room to turn its head.

## Jacket construction

Open the [upper-body view](https://crazylittlej.github.io/moon-tide/studio.html#jacket) and switch between skis and snowboard. The dark knit collar sits inside the ivory and red lapels. The small embroidered moon and its ring echo the sky over the course.

- `dress()` shapes the jacket at the ribs and waist. The diagonal folds turn toward the point where the wrap tucks under the sash.
- `facing()` carries a continuous fold from the sash around the nape. The gold threads of the sash share the same mesh as the silk.
- `sleeve()` uses a curved shoulder and elbow path. The arm, forearm and torso share control of the sleeve as Kiyone moves. The straps follow the surface of the jacket and connect to the carrier at the back.

## Facial geometry and color

The [Blender generator](build_kiyone.py) and [texture script](model/paint_face.cjs) share [face.json](model/face.json). Both position facial features in millimeters in the head’s local coordinate system before the model is scaled to its final proportions.

- **Cheeks**　The `cheekInset` parameter draws the outer cheeks inward by up to 3.8 mm per side in local coordinates. At that point the face is about 6% narrower than the original Design A. The change tapers to zero below the eyes and near the chin, preserving the shape of the eyes, nose, lips, and chin.
- **Profile**　The `section()` and `contour()` functions define the width of each cross section and the curve of the jaw. The `sculpt()` function shapes the eye sockets, bridge, tip and wings of the nose, cupid’s bow, and lower lip. The ears, upper lashes, and individual locks of hair have their own geometry.
- **Color**　The `paint_face.cjs` script draws the brows, eyes, iris highlights, blush, and lip color with curves and gradients. The `portrait()` function maps the [finished 2000 × 2000 JPEG](model/Kiyone-Skin.jpg) onto the mesh. If you change only `cheekInset`, you can reuse the texture when rebuilding both models. For a new eye shape or palette, [repaint the texture](README.en.md) before rebuilding.

## Blinking and movement

Both models use a two-second `Glide` loop at 24 fps. The `Lids` bone moves the eyelids and upper lashes. The eyes close at frames 33 and 34 and reopen fully by frame 37. The [WebGL shader](docs/kiyone.js) in the Gear Studio and on the course reads the bone animation to cover the irises and draw the closed eyelids. Kiyone keeps a slight smile. The rig does not support gaze tracking, speech animation, or switching expressions.

If you change the eye centers (`cx`, `cy`), radii (`rx`, `ry`), or brow spacing (`brow`) in `face.json`, update the matching values in the shader’s `PORTRAIT` section. Select **特寫** (close-up) and watch a complete blink from the front and at a three-quarter angle. Check that the upper lashes follow the lids, the irises disappear when the eyes close, and the highlights return as they reopen.

The `place()` function controls head width, depth, and jaw length. The `pose_point()` function adjusts the torso, limbs, and rest skeleton together. Blended weights smooth the shoulders, elbows, waist, and knees. The snowboard stance turns sideways with bent knees. The ski stance faces forward with poles in hand. Boots, bindings, and boards stay aligned throughout the cycle.

## Materials and lighting

| Material | Base colors in sRGB |
| --- | --- |
| Hair and shadow | `#241E21` · `#1A171B` |
| Ribbon and folds | `#B90E2B` · `#7D0A23` |
| Jacket and gold embroidery | `#242537` · `#D69A53` |

The slope and Gear Studio use the same [Babylon.js shader](docs/kiyone.js). Soft light and reflected snow bring out the curves of Kiyone’s face. The jacket, ribbon, cat, backpack and snow gear use three tones with warm rim lighting. Hair highlights and twill are most visible in close-ups and fade at riding distance. Each GLB includes geometry, skeleton, animation, and face texture. Lighting and materials will look different in Blender and Godot.

## Models and checks

| Model | Triangles | Bones | glTF report |
| --- | ---: | ---: | --- |
| [Snowboard](docs/assets/Kiyone-Board.glb) | 153,920 | 20 | [Board](tests/validation-Board.json) |
| [Skis](docs/assets/Kiyone-Skis.glb) | 154,996 | 23 | [Skis](tests/validation-Skis.json) |

Blender uses meters with +Z up and −Y forward. The GLBs use +Y up and +Z forward. After rebuilding both assets as described in the [README](README.en.md), use the same `BLENDER` path to check the Blender files and GLBs in `rebuild/`. The checks sample frames 0 through 48 to test planted gear and boots, loop closure, blinking and ribbon clearance. The backing of the knot intentionally touches the hair.

The jacket test checks sleeve continuity, self-intersections and contact with the carrier across the same 49 frames.

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_clearance.py -- rebuild
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_jacket.py -- rebuild
for gear in Board Skis; do
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "rebuild/Kiyone-$gear.blend"
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "rebuild/Kiyone-$gear.glb"
done
```
