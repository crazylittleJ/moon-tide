# Kiyone in 3D · Chibi in a black kimono

[繁體中文](KIYONE.md) ｜ **English**

[README](README.en.md) · [Portrait](https://crazylittlej.github.io/moon-tide/studio.html#face) · [Snowboard](https://crazylittlej.github.io/moon-tide/studio.html) · [Skis](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis)

![Kiyone as a chibi in her black kimono, close up on the snowboard and full length on both sets of gear](art/kiyone.webp)

## Character design

Kiyone is the gentle, quiet assistant at the agency. She wears a black kimono and a big red bow, and a pure black cat keeps her company. This version is modeled again from her character sheet at about 2.8 heads tall, with two-tone shading and dark outlines like a cel from an animated film. In a crouch on the snowboard she measures about 1.62 m from the base to the crown, close to the previous model, so the chase camera and the course keep their dimensions.

- **Front**　The bangs part in a narrow point above the brow. Dark brown irises glow amber from below. A white collar shows inside the black one, and the left side of the kimono lies on top.
- **Profile**　The hair above the ears sweeps back into a half-up style. The ends of the short lower layer flick outward.
- **Back**　The bow sits at the back of the head. Its streamers spread apart to leave room for the cat, who rests on the rim of the red backpack and looks back at the player.

The red obi cord, the wine-colored sleeve lining, the hakama, and the mittens are not on the character sheet. The first two separate the layers of black cloth. The others let Kiyone bend her knees and hold the poles.

## Where to make changes

| Part | Script |
| --- | --- |
| Face, eyes, lashes, brows, mouth, shadow of the bangs | [head.py](model/chibi/head.py) |
| Bangs, side locks, half-up layer, hair ends, bow | [hair.py](model/chibi/hair.py) |
| Collars, obi, sleeves | [kimono.py](model/chibi/kimono.py) |
| The cat’s head, ears, and eyes | [cat.py](model/chibi/cat.py) |
| Riding poses, hakama, mittens, backpack position, skeleton, animation, colors | [game.py](model/chibi/game.py) |
| Standing pose, expression sliders, and idle loop of the display model | [rig.py](model/chibi/rig.py), [build.py](model/chibi/build.py) |

The snowboard, skis, poles, boots, and backpack carry over from the previous version and are stored in [gear.npz](model/chibi/gear.npz).

The most useful settings are at the top of [game.py](model/chibi/game.py). `CEL` lists the lit and shaded color of each material, `POSE` turns and leans the body, `ARMS` sets the path of each arm, and `LEVEL` controls mesh density. Rebuild both models as described in the [README](README.en.md) after a change.

## Blinking and movement

Both models use a two-second `Glide` loop at 24 fps. The `Lids` bone presses the eyes into a line. They close at frames 33 and 34 and reopen fully by frame 37. The bone moves the lids, lashes, and irises without help from the shader, so the blink also works in Blender and Godot.

The snowboard stance turns sideways with bent knees and arms spread for balance. The ski stance faces forward with poles in hand. The knees are solved again on every frame to keep the boots fixed to the gear. `Hair`, `Bow`, `Sleeve.L`, and `Sleeve.R` swing the hair ends, bow, and sleeves through each turn, and `Cat` turns the cat’s head. The game models keep a slight smile. Switching expressions is available only in the display model.

## Materials and lighting

| Material | Lit · shaded in sRGB |
| --- | --- |
| Skin | `#FFEDE0` · `#F6CDBB` |
| Hair | `#3B3130` · `#271E1F` |
| Kimono | `#332C2C` · `#1F1A1A` |
| Hakama | `#3A3038` · `#241C23` |
| Bow and mittens | `#DE2A2E` · `#A51520` |
| Obi cord | `#C02B35` · `#7A1620` |
| Cat | `#322B2A` · `#1D1717` |

The slope and Gear Studio use the same [Babylon.js shader](docs/kiyone.js). The shaded color, threshold, and edge softness of each material are stored as extras in the GLB, and the shader reads them from there. Edit `CEL`, rebuild the models, and the colors on the website follow. The slope adds a golden rim from the sunset and a violet reflection from the snow.

The outline is an inverted shell included in the GLB. The shader adjusts its width to the camera distance, so the line stays visible on the slope and stays fine in a close-up. The irises, blush, shadow of the bangs, and ink colors share one 2048 × 1024 JPEG. Blender and Godot use their own materials and lights, which makes the shading softer than on the website.

## Models and checks

| Model | Triangles | Bones | glTF report |
| --- | ---: | ---: | --- |
| [Snowboard](docs/assets/Kiyone-Board.glb) | 118,246 | 23 | [Board](tests/validation-Board.json) |
| [Skis](docs/assets/Kiyone-Skis.glb) | 121,438 | 26 | [Skis](tests/validation-Skis.json) |

Blender uses meters with +Z up and −Y forward. The GLBs use +Y up and +Z forward. After rebuilding both models as described in the [README](README.en.md), check the Blender files and GLBs in `rebuild/`. The test samples frames 0 through 48 for planted gear and boots, loop closure, and blinking.

```sh
for gear in Board Skis; do
  .venv-model/bin/python tests/check_rig.py -- "rebuild/Kiyone-$gear.blend"
  .venv-model/bin/python tests/check_rig.py -- "rebuild/Kiyone-$gear.glb"
done
```

`tests/check_clearance.py` and `tests/check_jacket.py` apply only to the previous version of the model.
