# Moon Tide · 月海滑行

[繁體中文](README.md) ｜ **English**

[Play online](https://crazylittlej.github.io/moon-tide/) · [Kiyone’s Gear Studio](https://crazylittlej.github.io/moon-tide/studio.html) · [Character design](KIYONE.en.md) · [Deployment](DEPLOY.en.md)

Ride the snowy ridge above the Sea of the Moon with Kiyone (小潔) and the black cat peeking out of her backpack. Collect stars, jump over purple crystals, and steer in midair to line up your landing.

Moon Tide is a standalone 3D snow sports prototype set in the dream world of D.E.A. (Dream Exploration Agency). It has one single-player course and a choice of snowboard or skis. The game interface is in Traditional Chinese. Kiyone and the landscape share an anime cel-shaded style. Future courses and additional characters are still open for discussion.

[![In-game view of the snowy ridge, cloud sea and floating islands under a ringed moon](art/alpenglow.webp)](https://crazylittlej.github.io/moon-tide/)

The browser chooses a wide or tall painting of the ringed moon, peaks, and cloud sea to fit the screen. The three floating islands, snow-covered firs, lanterns, and crystals are real-time 3D objects. On a turn, the islands drift against the distant peaks as powder and plum petals lift from the trail.

[See Kiyone’s face up close](https://crazylittlej.github.io/moon-tide/studio.html#face) · Drag to orbit Kiyone. Pinch or use the mouse wheel to zoom.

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

Clone the repository and start a local server with Python 3. Open the [slope](http://127.0.0.1:8000/) or the [Gear Studio](http://127.0.0.1:8000/studio.html) in a browser with WebGL support. Press Ctrl+C in the terminal to stop the server.

```sh
git clone https://github.com/crazylittleJ/moon-tide.git
cd moon-tide
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Run the remaining commands from the repository root. On macOS, these commands build and open a single offline HTML file with the engine, both backgrounds, and both models embedded. The generated file is ignored by Git.

```sh
python3 offline.py Moon-Tide.html
open Moon-Tide.html
```

## Project structure

| Path | Contents |
| --- | --- |
| [docs/index.html](docs/index.html) | The downhill game, chase camera, controls, and scoring |
| [docs/studio.html](docs/studio.html) | Character viewer, camera presets, and gear selection |
| [docs/kiyone.js](docs/kiyone.js) | Shared character shader for the course and the Gear Studio |
| [docs/alpine.js](docs/alpine.js) | Snow shader, floating island geometry, and background parallax |
| [docs/assets/](docs/assets/) | Two rigged GLBs with two-second Glide loops and wide and tall WebP backgrounds |
| [docs/vendor/](docs/vendor/) | Babylon.js 9.40.0, the glTF loader, licenses, and notices |
| [offline.py](offline.py) | Packs the game, studio, engine, backgrounds, and models into a single HTML file |
| [build_kiyone.py](build_kiyone.py) | Rebuilds Kiyone, her cat, gear, and animations in Blender |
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

### Models and animation

The browser loads the GLB files in the repository directly. To edit the models, use Blender 4.3.2 to rebuild both editable `.blend` files and their GLB exports. The script writes to `rebuild/` and leaves the website assets untouched. These commands use the macOS Blender path.

```sh
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
"$BLENDER" -b --factory-startup --python-exit-code 1 -P build_kiyone.py -- --out rebuild
"$BLENDER" -b --factory-startup --python-exit-code 1 -P build_kiyone.py -- --out rebuild --skis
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

A short commit subject can describe the change in plain English. The commit that introduced the bilingual README used this message.

```text
docs: add an English README and a language switcher for Moon Tide
```

See the [commit history](https://github.com/crazylittleJ/moon-tide/commits/main/) for previous changes. GitHub Pages publishes the game from `/docs` on `main`. After merging website changes into `main`, check the deployment in [Actions](https://github.com/crazylittleJ/moon-tide/actions).

To restore the publishing configuration, open **Settings → Pages**, select **Deploy from a branch**, choose **main** and **/docs**, and save. The [deployment guide](DEPLOY.en.md) includes rollback and troubleshooting steps.

## Third-party components

See the licenses for [Babylon.js](docs/vendor/license.en.md) and the [glTF loader](docs/vendor/loader-license.en.md), along with the [NOTICE](docs/vendor/NOTICE.en.md). Each license applies only to its respective third-party component.
