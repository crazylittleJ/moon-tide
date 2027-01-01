# 小潔 · 和服 Q 版

**繁體中文** ｜ [English](KIYONE.en.md)

[回到 README](README.md) · [臉部特寫](https://crazylittlej.github.io/moon-tide/studio.html#face) · [單板](https://crazylittlej.github.io/moon-tide/studio.html) · [雙板](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis)

![和服 Q 版的小潔，左為單板近景，右為雙板與單板全身](art/kiyone.webp)

## 造型方向

小潔是事務所的助手，個性溫和沉靜。她穿黑色和服，繫著大紅蝴蝶結，身邊跟著一隻純黑色的貓。這一版依角色設定圖重新建模，約 2.8 頭身，以兩階陰影和深色描邊呈現賽璐璐動畫的質感。站在雪板上屈膝滑行時，板底到頭頂約 1.62 公尺，與前一版相近，所以跟拍鏡頭與賽道尺寸都不用調整。

- **正面**　瀏海在額前留出一道尖形的縫。深棕色的瞳孔由下往上透出琥珀光。白襟露在黑色交領內側，和服左襟在上。
- **側面**　耳上髮束往後梳成半束，露出耳朵。下層短髮的髮尾參差外翹。
- **背面**　大紅蝴蝶結固定在後腦，兩條緞帶向外分開，留出空間給紅背包裡的黑貓。黑貓趴在包口，回頭看著玩家。

紅色帶締、酒紅色袖裡、袴和紅手套不在原本的設定圖裡。前兩者用來襯出黑色和服的層次，後兩者讓小潔能屈膝滑行和握杖。

## 從哪裡修改

| 想改的部分 | 程式 |
| --- | --- |
| 臉型、眼睛、睫毛、眉、嘴、瀏海落影 | [head.py](model/chibi/head.py) |
| 瀏海、側髮、半束髮、髮尾、蝴蝶結 | [hair.py](model/chibi/hair.py) |
| 衣襟、腰帶、袖形 | [kimono.py](model/chibi/kimono.py) |
| 黑貓的頭、耳朵和眼睛 | [cat.py](model/chibi/cat.py) |
| 滑行姿勢、袴、手套、背包位置、骨架、動作、配色 | [game.py](model/chibi/game.py) |
| 展示模型的站姿、表情滑桿、待機動作 | [rig.py](model/chibi/rig.py)、[build.py](model/chibi/build.py) |

雪板、雙板、雪杖、雪靴與背包沿用前一版的模型，存放在 [gear.npz](model/chibi/gear.npz)。

[game.py](model/chibi/game.py) 開頭有幾組常用的設定。`CEL` 是各材質的亮部與暗部色碼，`POSE` 是身體的轉向與前傾角度，`ARMS` 是手臂的路徑，`LEVEL` 控制網格的精細度。修改後依 [README](README.md) 重建兩款模型。

## 眨眼與滑行動作

兩款模型都使用每秒 24 格、兩秒循環的 `Glide` 動作。`Lids` 骨骼把眼睛壓成一條線，雙眼在第 33、34 格閉合，第 37 格重新睜開。眼皮、睫毛與虹膜都由骨骼帶動，不需要著色器另外繪製，所以在 Blender 和 Godot 裡也看得到眨眼。

單板採側身屈膝，雙臂張開保持平衡。雙板朝前握杖。每一格都重新計算膝蓋位置，讓雪靴固定在雪具上。`Hair`、`Bow`、`Sleeve.L` 與 `Sleeve.R` 帶動髮尾、蝴蝶結和袖袋隨轉彎擺動，`Cat` 讓黑貓左右轉頭。遊戲模型維持淺笑，表情切換只在展示模型提供。

## 材質與光影

| 材質 | 亮部 · 暗部（sRGB） |
| --- | --- |
| 膚色 | `#FFEDE0` · `#F6CDBB` |
| 頭髮 | `#3B3130` · `#271E1F` |
| 和服 | `#332C2C` · `#1F1A1A` |
| 袴 | `#3A3038` · `#241C23` |
| 蝴蝶結與手套 | `#DE2A2E` · `#A51520` |
| 帶締 | `#C02B35` · `#7A1620` |
| 黑貓 | `#322B2A` · `#1D1717` |

雪道與試裝室共用 [Babylon.js 著色器](docs/kiyone.js)。每個材質的暗部色碼、明暗門檻與柔邊寬度都寫在 GLB 的材質附加資料裡，著色器直接讀取。修改 `CEL` 並重建模型後，網頁的顏色會一起更新。雪道上另外加入夕陽的金色輪廓光和雪地的紫色反光。

描邊是一層法線向外的外殼，已經包含在 GLB 裡。著色器依鏡頭距離調整線寬，遠景不會消失，近景也不會過粗。虹膜、腮紅、瀏海落影與墨線的顏色合併在一張 2048 × 1024 像素的 JPEG。Blender 和 Godot 使用各自的材質和燈光，陰影會比網頁柔和。

## 模型與驗證

| 模型 | 三角形 | 骨骼 | glTF 報告 |
| --- | ---: | ---: | --- |
| [單板](docs/assets/Kiyone-Board.glb) | 118,246 | 23 | [Board](tests/validation-Board.json) |
| [雙板](docs/assets/Kiyone-Skis.glb) | 121,438 | 26 | [Skis](tests/validation-Skis.json) |

Blender 使用公尺，+Z 向上、−Y 朝前。GLB 使用 +Y 向上、+Z 朝前。依照 [README](README.md) 重建兩款模型後，檢查 `rebuild/` 裡的 Blender 原始檔與 GLB。第 0 到 48 格都會檢查雪具與靴子定位、循環接點和眨眼。

```sh
for gear in Board Skis; do
  .venv-model/bin/python tests/check_rig.py -- "rebuild/Kiyone-$gear.blend"
  .venv-model/bin/python tests/check_rig.py -- "rebuild/Kiyone-$gear.glb"
done
```

`tests/check_clearance.py` 和 `tests/check_jacket.py` 只適用於前一版的模型。
