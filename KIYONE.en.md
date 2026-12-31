# Kiyone · Moon Tide character design

[繁體中文](KIYONE.md) ｜ **English**

[3D close-up](https://crazylittlej.github.io/moon-tide/studio.html#face) · [Snowboard](https://crazylittlej.github.io/moon-tide/studio.html) · [Skis](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis) · [Back to the README](README.en.md)

![Front, profile, and rear views of the 3D model with both gear options](art/kiyone.webp)

## Face and expression

Select **特寫** in the Gear Studio and rotate slowly to the side. The forehead narrows into the bridge of the nose. The nose tip, lips, and chin each have a distinct curve. The eyes follow the shape of the face above slightly recessed sockets. The cheeks round out the smile, and the upper lashes settle along the closed eyelids during a blink.

In the [model generator](build_kiyone.py), `relief()` shapes the facial surface and `cheek()` keeps the brows, eyes, blush, and smile aligned with it. The web shader adds warm shadows under the jaw and around the nose, with cool reflected snow light on downward-facing surfaces.

## Hair and silhouette

Kiyone wears her neck-length black bob half up. The upper sections sweep back over her ears and meet just left of center at the back of her head. A red bow holds them together. The lower layers fall freely and curl in slightly at the nape.

| View | Key features |
| --- | --- |
| Front | Wispy bangs of uneven length reveal a little forehead. Two longer locks frame her cheeks. The red ribbon peeks out on the viewer’s right. |
| Profile | The hair sweeps over an exposed ear, with fuller layers behind it. |
| Back | Curved satin loops, gold piping, and a four-point star clasp frame the bow. Both tails leave the cat’s eyes and ears visible. |

Kiyone turns her torso on the snowboard, so the ribbon tail nearest the cat sweeps out to the side. On skis, her shoulders face forward and both tails hang down. Both outfits retain the dark kimono-style snow jacket, embroidered plum blossoms, red backpack, and golden-eyed black cat.

## Color and lighting

| Detail | Base colors (sRGB) |
| --- | --- |
| Hair and shadow | `#282333` · `#221D2C` |
| Red ribbon and folds | `#DB163A` · `#8C1030` |
| Jacket and gold trim | `#202139` · `#FFBF56` |

The slope and the Gear Studio share a [Babylon.js shader](docs/kiyone.js) that creates anime-style cel shading with distinct bands of light and a warm rim. The GLBs contain the geometry, base materials, rigs, and animation. Lighting in Blender or Godot depends on the viewer settings.

## Models and checks

| Model | Triangles | Bones | Validation report |
| --- | ---: | ---: | --- |
| [Snowboard](docs/assets/Kiyone-Board.glb) | 53,480 | 20 | [Board](tests/validation-Board.json) |
| [Skis](docs/assets/Kiyone-Skis.glb) | 53,564 | 23 | [Skis](tests/validation-Skis.json) |

Each two-second `Glide` loop includes a weight shift, a blink, a turn of the cat’s head, and movement of the bow. The models use meters. Blender uses +Z up and −Y forward. The exported GLBs use +Y up and +Z forward.

After [rebuilding both default models](README.en.md), use the same `BLENDER` path to run these checks. They sample frames 0 through 48 for boot and equipment stability, blinking, loop closure, and clearance between the ribbon and the cat. The center of the knot attaches to the hair.

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_clearance.py -- rebuild
for gear in Board Skis; do
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "rebuild/Kiyone-$gear.glb"
done
```
