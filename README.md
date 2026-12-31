# 月海滑行 · Moon Tide

[線上試玩](https://crazylittlej.github.io/moon-tide/)　·　[小潔試裝室](https://crazylittlej.github.io/moon-tide/studio.html)　·　[部署與更新](DEPLOY.md)

帶著背袋裡的黑貓，和小潔一起滑過月海上方的雪脊。沿途收集星光，遇到紫晶就浮躍，在空中調整落點。

這是 D.E.A. 夢境世界的獨立 3D 滑雪原型。現階段開放單人、單關與兩種雪具。美術風格、後續關卡與新角色設定仍待專案負責人共同設計。

## 玩法

按「開始滑行」出發。全程 600 公尺，共有 66 顆星光。每顆星光加 1 分，撞上紫晶會減速並扣 1 分，最低為 0 分。

| 操作 | 鍵盤 | 觸控 |
| --- | --- | --- |
| 轉向 | ← / → 或 A / D | 左右拖曳或按住方向鍵 |
| 浮躍 | 空白鍵 | 點「浮躍」 |
| 暫停及繼續 | Esc 或 P | 點暫停或繼續滑行 |

按 R 可以重來。想換雪具時，進入「小潔試裝室」，選擇單板或雙板，再點左上角的滑行按鈕回到雪道。

## 本機試玩

使用支援 WebGL 的瀏覽器。從專案根目錄啟動 Python 3 靜態伺服器，開啟 [本機雪道](http://127.0.0.1:8000/) 或 [試裝室](http://127.0.0.1:8000/studio.html)。按 Ctrl+C 關閉。

```sh
git clone https://github.com/crazylittleJ/moon-tide.git
cd moon-tide
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

在 macOS 上也可以產生內嵌兩個模型和引擎的離線版。這個輸出檔不需要提交。

```sh
python3 offline.py Moon-Tide.html
open Moon-Tide.html
```

## 專案結構

| 路徑 | 用途 |
| --- | --- |
| [docs/index.html](docs/index.html) | 滑雪遊戲、跟拍鏡頭、輸入與計分 |
| [docs/studio.html](docs/studio.html) | 小潔試裝室、視角與雪具切換 |
| [docs/assets/](docs/assets/) | 兩款帶骨架和兩秒 Glide 循環動作的 GLB 模型 |
| [docs/vendor/](docs/vendor/) | Babylon.js 9.40.0、glTF 載入器及其授權與聲明 |
| [build_kiyone.py](build_kiyone.py) | 以 Blender 重建小潔、黑貓、雪具和動作 |
| [godot/](godot/) | Godot 4 角色與動作檢視專案 |
| [tests/](tests/) | 瀏覽器試玩、骨架檢查、模型驗證報告及渲染工具 |

## 開發與驗證

### 網頁測試

以下指令在本機模擬 Pages 的 `/moon-tide/` 路徑，以 Chromium 測試桌機鍵盤、手機觸控、雪具切換與暫停續玩。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/pages_smoke.py
```

### 模型與動作

網頁直接載入已提交的 GLB。若要編輯模型，可用 Blender 4.3.2 重建兩份可編輯的 `.blend` 與對應 GLB。輸出放在 `rebuild/`，不會覆蓋網站資源。以下以 macOS 為例。

```sh
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
"$BLENDER" -b --factory-startup --python-exit-code 1 -P build_kiyone.py -- --out rebuild
"$BLENDER" -b --factory-startup --python-exit-code 1 -P build_kiyone.py -- --out rebuild --skis
```

用 Godot 4.8 預覽時，先把網站的兩個模型複製到 `godot/`，再匯入 `godot/project.godot` 並按 F5。左右鍵旋轉、B 看背面、Tab 切換雪具、空白鍵暫停。每次更新模型後都要重新複製。

```sh
cp docs/assets/*.glb godot/
godot --headless --path godot --import
godot --headless --path godot --quit-after 15
```

可另用 Node.js 驗證 glTF 結構、骨架與動畫。

```sh
npm install --no-save --package-lock=false gltf-validator@2.0.0-dev.3.10
node tests/validate.cjs docs/assets/Kiyone-Board.glb
node tests/validate.cjs docs/assets/Kiyone-Skis.glb
```

第三方元件的授權見 [Babylon.js](docs/vendor/license.md)、[glTF 載入器](docs/vendor/loader-license.md) 與 [NOTICE](docs/vendor/NOTICE.md)。這些授權僅適用於對應的第三方元件。
