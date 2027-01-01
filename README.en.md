# Moon Tide · Kiyone on the snow

[繁體中文](README.md) ｜ **English**

[Play](https://crazylittlej.github.io/moon-tide/) · [See Kiyone up close](https://crazylittlej.github.io/moon-tide/studio.html#face) · [Character design](KIYONE.en.md) · [Deployment](DEPLOY.en.md)

Ride the snowy ridge above the Sea of the Moon with Kiyone (小潔) and the black cat peeking out of her backpack. Collect stars, jump over purple crystals, and steer in midair to line up your landing.

Moon Tide is a standalone 3D snow sports prototype set in the dream world of D.E.A. (Dream Exploration Agency). It has one single-player course and a choice of snowboard or skis. The game interface is in Traditional Chinese.

## Kiyone in 3D

**Chibi in a black kimono**　Kiyone has been modeled again from her character sheet, about 2.8 heads tall. The short black hair tied half up, the big red bow, the black kimono, and its white collar all return. Hakama trousers let her bend her knees, and red mittens keep her hands warm. Open the [close-up view](https://crazylittlej.github.io/moon-tide/studio.html#face), watch her blink, and drag to see her in profile. Pinch or use the mouse wheel to zoom.

![Kiyone as a chibi in her black kimono, close up on the snowboard and full length on both sets of gear](art/kiyone.webp)

Open the [upper-body view](https://crazylittlej.github.io/moon-tide/studio.html#jacket) to see the white collar, the black obi, and its red cord, then orbit to find the cat looking back at you from the red backpack. Switch between snowboard and skis to compare the sleeves as she spreads her arms or grips the poles.

![The cel-shaded course above a sea of clouds with floating islands](art/alpenglow.webp)

The course keeps its Japanese cel-shaded look. The browser chooses a wide or tall painting of the ringed moon, peaks, and cloud sea to fit the screen. The three floating islands, snow-covered firs, lanterns, and crystals are real-time 3D objects. On a turn, the islands drift against the distant peaks as powder and plum petals lift from the trail.

## How to play

Select **開始滑行** to start the 600 m run. There are 66 stars to collect, worth one point each. Hitting a purple crystal slows you down and costs one point. Your score stays at or above zero.

Before a run or after the finish, open **小潔試裝室** in the upper right to choose **單板** (snowboard) or **雙板** (skis). Use **單板滑行** or **雙板滑行** in the upper left to return to the slope with your selection.

| Action | Keyboard | Touch |
| --- | --- | --- |
| Start or replay after finishing | Enter | Tap 開始滑行 or 再滑一次 |
| Steer | ← / → or A / D | Drag sideways or hold an arrow |
| Jump while riding | Space | Tap 浮躍 |
| Pause or resume | Esc or P | Tap Ⅱ or 繼續滑行 |

Press R to restart from the top and reset your distance and score.

## Run locally

Unzip the project. In a terminal, start a Python 3 server from the directory containing `offline.py`. Open the [slope](http://127.0.0.1:8000/) or the [Gear Studio](http://127.0.0.1:8000/studio.html) in a browser with WebGL support. Press Ctrl+C in the terminal to stop the server.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Run the remaining commands from the repository root. On macOS, these commands build and open a single offline HTML file with the engine, both backgrounds, and both models embedded. It opens on Kiyone’s face. Use the ride button at the upper left to head to the slope.

```sh
python3 offline.py
open Moon-Tide.html
```

Git ignores the default output, `Moon-Tide.html`. To save a separate copy, run `python3 offline.py Moon-Tide-Amber.html`.

## Project structure

| Path | Contents |
| --- | --- |
| [docs/index.html](docs/index.html) | The downhill game, chase camera, controls, and scoring |
| [docs/studio.html](docs/studio.html) | Character viewer, camera presets, and gear selection |
| [docs/kiyone.js](docs/kiyone.js) | Shared two-tone cel shader and ink outlines for the course and the Gear Studio |
| [docs/alpine.js](docs/alpine.js) | Snow shader, floating island geometry, and background parallax |
| [docs/assets/](docs/assets/) | Two rigged GLBs with two-second Glide loops and wide and tall WebP backgrounds |
| [docs/vendor/](docs/vendor/) | Babylon.js 9.40.0, the glTF loader, licenses, and notices |
| [offline.py](offline.py) | Packs the game, studio, engine, backgrounds, and models into a single HTML file |
| [model/chibi/](model/chibi/) | Python generators for the chibi Kiyone: `game.py` writes the game models, `build.py` the display model, and `gear.npz` holds the boards, boots, and backpack carried over |
| [model/face.json](model/face.json) | Previous five-head version: cheeks, jaw, brows, nose, lips, and blush |
| [model/paint_face.cjs](model/paint_face.cjs) | Previous version: paints the face texture |
| [model/Original-portrait.jpg](model/Original-portrait.jpg) | Previous version: original face texture from `4ba0a7c` |
| [model/Kiyone-Skin.jpg](model/Kiyone-Skin.jpg) | Previous version: composite face texture |
| [build_kiyone.py](build_kiyone.py) | Previous version: builds Kiyone, her cat, gear, and animations in Blender |
| [godot/](godot/) | Godot 4 project for previewing the models and animations |
| [tests/](tests/) | Browser tests, rig checks, model validation reports, and rendering tools |

## Development and testing

### Browser tests

The test serves the project locally under the same `/moon-tide/` path as GitHub Pages. It checks keyboard input, simulated mobile touch, background selection after rotation, snow and island rendering setup, gear changes, pause, and resume in Chromium.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/pages_smoke.py
```

To compare two versions, point the replay test at the previous version’s `docs` directory. It runs a straight glide, keyboard steering and touch dragging on both sets of gear, and compares positions, collisions, pickups and scores frame by frame.

```sh
.venv/bin/python tests/compare_course.py ../moon-tide/docs
```

### Model builds

You need Python 3.11. These commands install Blender 4.2 as a Python module and write both editable Blender files and their GLBs to `rebuild/`. Keep manual edits in a separate file.

```sh
python3.11 -m venv .venv-model
.venv-model/bin/python -m pip install "bpy==4.2.*" "numpy<2" scipy scikit-image matplotlib
.venv-model/bin/python model/chibi/game.py rebuild
```

The [character notes](KIYONE.en.md) show which script controls each part and how to check the rig and animation. Once the GLBs pass validation, copy both to `docs/assets/` so the game can load them. Run `python3 offline.py` again to refresh the offline build.

```sh
cp rebuild/Kiyone-Board.glb rebuild/Kiyone-Skis.glb docs/assets/
```

There is also a more detailed display model. It has a standing pose, an idle and a found-a-clue animation, and 16 expression sliders.

```sh
.venv-model/bin/python model/chibi/build.py rebuild/Kiyone.blend
```

The generator for the previous five-head version is still in the project and runs in Blender 4.3.2. Its GLBs use different material settings and need the `docs/kiyone.js` from commit `069f23d`. The example uses the macOS Blender path.

```sh
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
"$BLENDER" -b --factory-startup --python-exit-code 1 -P build_kiyone.py -- --out rebuild-069f23d
"$BLENDER" -b --factory-startup --python-exit-code 1 -P build_kiyone.py -- --out rebuild-069f23d --skis
```

For an interactive preview in Godot 4.8, copy the models into `godot/`, import `godot/project.godot`, and press F5. Use the arrow keys to rotate, B for the rear view, Tab to change gear, and Space to pause. Copy the GLBs again whenever the models change.

```sh
cp docs/assets/*.glb godot/
```

To check the imports and animations from the command line without opening the viewer, run the following commands.

```sh
godot --headless --path godot --import
godot --headless --path godot --quit-after 15
```

You can also validate the glTF structure, rigs, and animations with Node.js.

```sh
npm install --no-save --package-lock=false gltf-validator@2.0.0-dev.3.10
node tests/validate.cjs docs/assets/Kiyone-Board.glb
node tests/validate.cjs docs/assets/Kiyone-Skis.glb
```

## Commits and deployment

This update uses the following commit message.

```text
feat: redraw Kiyone as a chibi in her black kimono for both rigs
```

See the [commit history](https://github.com/crazylittleJ/moon-tide/commits/main/) for previous changes. GitHub Pages publishes the game from `/docs` on `main`. After merging website changes into `main`, check the deployment in [Actions](https://github.com/crazylittleJ/moon-tide/actions).

To restore the publishing configuration, open **Settings → Pages**, select **Deploy from a branch**, choose **main** and **/docs**, and save. The [deployment guide](DEPLOY.en.md) includes rollback and troubleshooting steps.

## Third-party components

See the licenses for [Babylon.js](docs/vendor/license.en.md) and the [glTF loader](docs/vendor/loader-license.en.md), along with the [NOTICE](docs/vendor/NOTICE.en.md). Each license applies only to its respective third-party component.
