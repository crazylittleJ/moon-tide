# 月海滑行 · 小潔的夢境雪道

**繁體中文** ｜ [English](README.en.md)

[開始遊戲](https://crazylittlej.github.io/moon-tide/) · [小潔的臉部特寫](https://crazylittlej.github.io/moon-tide/studio.html#face) · [角色設定](KIYONE.md) · [部署與更新](DEPLOY.md)

和小潔一起滑過月海上方的雪脊，背包裡的黑貓會回頭看你。沿途收集星光，遇到紫晶就浮躍，在空中調整落點。

《月海滑行》是 D.E.A.（Dream Exploration Agency）夢境世界的獨立 3D 滑雪原型。目前有一條單人雪道，可選單板或雙板。遊戲介面使用繁體中文。

## 小潔的 3D 造型

**和服 Q 版**　小潔依角色設定圖重新建模，約 2.8 頭身。黑色半束短髮、後腦的大紅蝴蝶結、黑色和服與白襟都回到原本的設定，下身換成方便屈膝的袴，手上戴著紅手套。開啟[臉部特寫](https://crazylittlej.github.io/moon-tide/studio.html#face)，等小潔眨眼，再拖曳轉到側面。用雙指或滑鼠滾輪可調整距離。

![和服 Q 版的小潔，左為單板近景，右為雙板與單板全身](art/kiyone.webp)

切到[上身視角](https://crazylittlej.github.io/moon-tide/studio.html#jacket)，可以看到白襟、黑腰帶與紅色帶締。再轉到背面，黑貓從紅背包探出頭看你。切換單板與雙板，可比較展臂和握杖時的袖形。

![日系賽璐璐雪道、雲海與漂浮島](art/alpenglow.webp)

雪道保留日系賽璐璐風格。月環、遠山與雲海有橫向和直向兩幅背景，瀏覽器依畫面比例選用。三座漂浮島、覆雪松樹、路燈和紫晶都是即時繪製的 3D 物件。過彎時，漂浮島與遠景以不同的速度移動，板尾會揚起細雪和梅花瓣。

## 玩法

按「開始滑行」出發。全程 600 公尺，共有 66 顆星光。每顆星光加 1 分，撞上紫晶會減速並扣 1 分，最低為 0 分。

出發前或抵達終點後，點右上角的「小潔試裝室」選擇雪具。點左上角的「單板滑行」或「雙板滑行」就能帶著選好的裝備回到雪道。

| 操作 | 鍵盤 | 觸控 |
| --- | --- | --- |
| 出發或在終點重玩 | Enter | 點「開始滑行」或「再滑一次」 |
| 轉向 | ← / → 或 A / D | 左右拖曳或按住方向鍵 |
| 滑行中浮躍 | 空白鍵 | 點「浮躍」 |
| 暫停或繼續 | Esc 或 P | 點「Ⅱ」或「繼續滑行」 |

想從起點重來，按 R 即可重設距離與分數。

## 本機試玩

解壓縮後，在含有 `offline.py` 的目錄開啟終端機，啟動 Python 3 靜態伺服器。用支援 WebGL 的瀏覽器開啟 [本機雪道](http://127.0.0.1:8000/) 或 [試裝室](http://127.0.0.1:8000/studio.html)。在終端機按 Ctrl+C 關閉伺服器。

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

以下指令都從專案根目錄執行。在 macOS 上可產生並開啟內嵌兩個模型、兩幅背景和引擎的離線版。預設會開啟小潔的臉部特寫，按左上角的滑行按鈕即可進入雪道。

```sh
python3 offline.py
open Moon-Tide.html
```

預設檔名是 `Moon-Tide.html`，Git 會忽略這個檔案。如要另存新檔，可執行 `python3 offline.py Moon-Tide-Amber.html`。

## 專案結構

| 路徑 | 用途 |
| --- | --- |
| [docs/index.html](docs/index.html) | 滑雪遊戲、跟拍鏡頭、輸入與計分 |
| [docs/studio.html](docs/studio.html) | 小潔試裝室、視角與雪具切換 |
| [docs/kiyone.js](docs/kiyone.js) | 雪道與試裝室共用的兩階賽璐璐著色器與描邊 |
| [docs/alpine.js](docs/alpine.js) | 雪面著色器、漂浮島建模和遠景視差 |
| [docs/assets/](docs/assets/) | 兩款帶骨架和兩秒 Glide 動作的 GLB 模型，以及橫向和直向的 WebP 遠景 |
| [docs/vendor/](docs/vendor/) | Babylon.js 9.40.0、glTF 載入器及其授權與聲明 |
| [offline.py](offline.py) | 將遊戲、試裝室、引擎、背景與模型打包成單一 HTML 檔 |
| [model/chibi/](model/chibi/) | 和服 Q 版的 Python 產生程式：`game.py` 輸出遊戲模型，`build.py` 輸出展示模型，`gear.npz` 是沿用的雪具、雪靴與背包 |
| [model/face.json](model/face.json) | 前一版（五頭身）的雙頰、下顎、眉形、鼻唇與腮紅參數 |
| [model/paint_face.cjs](model/paint_face.cjs) | 前一版的臉部貼圖繪製程式 |
| [model/Original-portrait.jpg](model/Original-portrait.jpg) | 前一版的原始臉部貼圖，取自 `4ba0a7c` |
| [model/Kiyone-Skin.jpg](model/Kiyone-Skin.jpg) | 前一版兩款模型共用的合成貼圖 |
| [build_kiyone.py](build_kiyone.py) | 前一版小潔、黑貓、雪具和動作的產生程式 |
| [godot/](godot/) | Godot 4 角色與動作檢視專案 |
| [tests/](tests/) | 瀏覽器試玩、骨架檢查、模型驗證報告及渲染工具 |

## 開發與驗證

### 網頁測試

以下指令在本機模擬 Pages 的 `/moon-tide/` 路徑，以 Chromium 測試桌機鍵盤、手機觸控、畫面旋轉後的遠景切換、雪面與漂浮島載入、雪具切換及暫停續玩。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/pages_smoke.py
```

如要比對兩版玩法，請把下方路徑換成舊版的 `docs` 目錄。測試會用單板和雙板各跑直滑、鍵盤轉向與觸控拖曳三種路線，逐格比對位置、碰撞、收集狀態和分數。

```sh
.venv/bin/python tests/compare_course.py ../moon-tide/docs
```

### 模型重建

需要 Python 3.11。以下指令會安裝 Blender 4.2 的 Python 模組，在 `rebuild/` 產生兩款可編輯的 Blender 檔及 GLB。請將手動修改的版本另存。

```sh
python3.11 -m venv .venv-model
.venv-model/bin/python -m pip install "bpy==4.2.*" "numpy<2" scipy scikit-image matplotlib
.venv-model/bin/python model/chibi/game.py rebuild
```

[角色設定](KIYONE.md)列出各部位對應的程式，以及骨架與動作的檢查方式。驗證後，將兩個 GLB 複製到 `docs/assets/`，網頁才會載入新模型。若要更新離線版，請再執行一次 `python3 offline.py`。

```sh
cp rebuild/Kiyone-Board.glb rebuild/Kiyone-Skis.glb docs/assets/
```

另有一份精細度較高的展示模型，包含站姿、待機與發現線索兩段動作，以及 16 個表情滑桿。

```sh
.venv-model/bin/python model/chibi/build.py rebuild/Kiyone.blend
```

前一版（五頭身）的產生程式仍保留在專案裡，以 Blender 4.3.2 執行。產生的 GLB 使用不同的材質設定，要搭配提交 `069f23d` 的 `docs/kiyone.js`。以下以 macOS 為例。

```sh
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
"$BLENDER" -b --factory-startup --python-exit-code 1 -P build_kiyone.py -- --out rebuild-069f23d
"$BLENDER" -b --factory-startup --python-exit-code 1 -P build_kiyone.py -- --out rebuild-069f23d --skis
```

用 Godot 4.8 預覽時，先把網站的兩個模型複製到 `godot/`，再匯入 `godot/project.godot` 並按 F5。左右鍵旋轉、B 看背面、Tab 切換雪具、空白鍵暫停。每次更新模型後都要重新複製。

```sh
cp docs/assets/*.glb godot/
```

若要在命令列檢查模型匯入與動作，可執行以下指令。檢查過程不會開啟預覽視窗。

```sh
godot --headless --path godot --import
godot --headless --path godot --quit-after 15
```

可另用 Node.js 驗證 glTF 結構、骨架與動畫。

```sh
npm install --no-save --package-lock=false gltf-validator@2.0.0-dev.3.10
node tests/validate.cjs docs/assets/Kiyone-Board.glb
node tests/validate.cjs docs/assets/Kiyone-Skis.glb
```

## 提交與部署

本次更新使用以下 Git 提交訊息。

```text
feat: redraw Kiyone as a chibi in her black kimono for both rigs
```

在 [提交紀錄](https://github.com/crazylittleJ/moon-tide/commits/main/) 查看各版本。GitHub Pages 會從 `main` 的 `/docs` 發布遊戲。更新網站檔案並合併到 `main` 後，到 [Actions](https://github.com/crazylittleJ/moon-tide/actions) 核對部署結果。設定與還原步驟見 [部署說明](DEPLOY.md)。

## 第三方元件

第三方元件的授權見 [Babylon.js](docs/vendor/license.md)、[glTF 載入器](docs/vendor/loader-license.md) 與 [NOTICE](docs/vendor/NOTICE.md)。這些授權僅適用於對應的第三方元件。
