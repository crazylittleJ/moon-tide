# Kiyone in 3D · Quiet Elegance (清雅) with the original amber eyes

[繁體中文](KIYONE.md) ｜ **English**

[README](README.en.md) · [Portrait](https://crazylittlej.github.io/moon-tide/studio.html#face) · [Snowboard](https://crazylittlej.github.io/moon-tide/studio.html) · [Skis](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis)

![Kiyone’s slimmer face and original amber eyes](art/kiyone.webp)

## Character design

Kiyone keeps the slimmer cheeks, brows, nose tip, and lip color of Design A, Quiet Elegance. Her original amber irises, eye shape, spacing, lashes, and blink return. The edges around each eye fade into the new skin tone. Open the [close-up view](https://crazylittlej.github.io/moon-tide/studio.html#face) and rotate slowly from the front to the side to see how the cheeks taper into the jaw and how the nose, upper lip, and chin project in profile.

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

- **Cheeks**　The `cheekInset` parameter draws the outer cheeks inward by up to 3.8 mm per side in local coordinates. At that point the face is about 6% narrower than the original Design A. The change tapers to zero below the eyes and near the chin.
- **Profile**　The `section()` and `contour()` functions define the width of each cross section and the curve of the jaw. The `sculpt()` function blends the original eye sockets into the same curved surface as the bridge, tip and wings of the nose, cupid’s bow, and lower lip of Design A. The ears, upper lashes, and individual locks of hair have their own geometry.
- **Brows and complexion**　The `browX`, `browY`, and `browLift` values in `face.json` control brow placement and arch. The `paint_face.cjs` script draws the brows, blush, nose tip, and lip color using curves and gradients. Eye shape and spacing follow a fixed UV mapping independent of the brow parameters.

### Eye texture

[Original-portrait.jpg](model/Original-portrait.jpg) is an unchanged copy of `model/Kiyone-Skin.jpg` from [`4ba0a7c`](https://github.com/crazylittleJ/moon-tide/commit/4ba0a7c). The script extracts the eyes and surrounding skin from this 1254 × 1254 image. It aligns the upper and lower halves separately at the original UV scale, then feathers the edges with a gradient mask. The `portrait()` function maps the [finished 2000 × 2000 JPEG](model/Kiyone-Skin.jpg) onto the 3D face mesh.

If you change only `cheekInset`, rebuild both models with the existing texture. After edits to the brows, blush, nose, or lips, [repaint the texture](README.en.md) before rebuilding. The script reuses the bundled portrait.

## Blinking and movement

Both models use a two-second `Glide` loop at 24 fps. The eyelids and 3D upper lashes share the original `Lids` bone weights. The eyes close at frames 33 and 34 and reopen fully by frame 37. The [WebGL shader](docs/kiyone.js) in the Gear Studio and on the course reads the bone animation to cover the irises and draw the closed eyelids. Kiyone keeps a slight smile. The rig does not support gaze tracking, speech animation, or switching expressions.

If you adjust the fixed UV mapping around the eyes, check that the texture, lash roots, and eyelid positions in the shader’s `PORTRAIT` section still align. Select **特寫** (close-up) and watch a complete blink from the front and at a three-quarter angle. Check that the upper lashes follow the lids, the irises disappear when the eyes close, and the highlights return as they reopen.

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
| [Snowboard](docs/assets/Kiyone-Board.glb) | 154,816 | 20 | [Board](tests/validation-Board.json) |
| [Skis](docs/assets/Kiyone-Skis.glb) | 155,892 | 23 | [Skis](tests/validation-Skis.json) |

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
