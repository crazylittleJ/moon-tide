# 小潔 · 介於寫實與 Q 版之間的 3D 造型

**繁體中文** ｜ [English](KIYONE.en.md)

[回到 README](README.md) · [臉部特寫](https://crazylittlej.github.io/moon-tide/studio.html#face) · [單板](https://crazylittlej.github.io/moon-tide/studio.html) · [雙板](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis)

![小潔模型的近景、雙板與單板](art/kiyone.webp)

## 造型方向

這次以小潔的正面、斜側面和側面參考圖為起點，將她設計成約五頭身的成年角色。略短的下顎、圓潤的雙頰和琥珀色眼睛帶出 Q 版神韻，立體五官和屈膝重心則保留真人感。穿著雪靴、屈膝滑行時，雪板底面到頭頂約 1.63 公尺。雪道、遠山、月環、雲海與漂浮島保留原有日系賽璐璐風格。

- **正面**　薄瀏海留出眉毛，長短不同的髮束垂到臉側。深色交領雪衣內襯米白色，袖口和下襬有梅花刺繡。
- **側面**　耳上髮束往後梳，露出耳廓與珍珠耳釘。下層頭髮自然垂到頸後。
- **背面**　蝴蝶結在後腦略偏小潔左側，長短兩條緞帶分開垂落。金眼黑貓趴在紅色背包上，轉頭時仍能看到眼睛。

## 雪衣剪裁

開啟[上身視角](https://crazylittlej.github.io/moon-tide/studio.html#jacket)，切換雙板握杖和單板展臂。米白與緋紅交領內有一層深色針織立領，胸前繡著雪道上空的月環。

- `dress()` 依胸廓與腰部弧度收放衣身，讓斜向衣褶順著交襟收進腰封。
- `facing()` 從腰封沿前襟繞過後頸，再折回另一側。腰封的金線和緞面共用同一片網格。
- `sleeve()` 用曲線連接肩膀與手肘。袖管依位置分配軀幹、上臂及前臂的骨骼權重，跟著滑行姿勢彎曲。背帶沿衣身表面繞到後方的貓背包。

## 臉部、比例與動作

[Blender 生成程式](build_kiyone.py) 用橫切面和 `sculpt()` 建立眼窩、鼻樑、鼻翼、唇峰與下顎。耳朵、上睫毛與髮束有獨立的立體結構。`portrait()` 將[虛構人物貼圖](model/Kiyone-Skin.jpg)對準臉部，補足瞳色、眉毛與皮膚細節。這張圖由生成式 AI 製作，沒有使用真人掃描。請保留貼圖的尺寸與五官位置，或一併更新 UV 對位和著色器中的眼睛位置。

調整頭身時，`place()` 分別控制頭部寬度、前後深度和下顎長度，`pose_point()` 同步調整軀幹、四肢與骨架。雪靴、板面和固定器保留原來的位置。

目前保留淺笑，`Lids` 骨骼負責眨眼。眼睛的色彩和口型細節來自貼圖，尚未製作獨立眼球追視、說話或表情切換。兩款模型的 `Glide` 動作皆為 24 fps、兩秒循環。肩肘、腰部與膝蓋使用混合權重。單板採側身屈膝，雙板朝前握杖。轉彎動作固定雪靴和板面的位置。

| 材質 | 基礎色（sRGB） |
| --- | --- |
| 主髮色與暗部 | `#241E21` · `#1A171B` |
| 緞帶與褶影 | `#B90E2B` · `#7D0A23` |
| 雪衣與梅花金線 | `#242537` · `#D69A53` |

雪道與試裝室共用 [Babylon.js 著色器](docs/kiyone.js)。小潔的臉以柔和的漸層和雪地反光呈現曲面。雪衣、紅緞帶、黑貓、背包及雪具採三段式明暗和暖色輪廓光。近景看得到髮絲反光和斜紋布料，遠景則降低細紋強度。GLB 包含幾何、骨架、動作與臉部貼圖。Blender 和 Godot 使用各自的材質和燈光，外觀會有差異。

## 模型與驗證

| 模型 | 三角形 | 骨骼 | glTF 報告 |
| --- | ---: | ---: | --- |
| [單板](docs/assets/Kiyone-Board.glb) | 154,816 | 20 | [Board](tests/validation-Board.json) |
| [雙板](docs/assets/Kiyone-Skis.glb) | 155,892 | 23 | [Skis](tests/validation-Skis.json) |

Blender 使用公尺，+Z 向上、−Y 朝前。GLB 使用 +Y 向上、+Z 朝前。依照 [README](README.md) 重建兩款模型後，使用相同的 `BLENDER` 路徑執行以下檢查。第 0 到 48 格都會檢查雪具與靴子定位、循環接點、眨眼，以及緞帶與背包的間距。另檢查兩側袖管的連續性、自交和背包碰撞。髮結底座與頭髮接觸是固定設計的一部分。

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_clearance.py -- rebuild
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_jacket.py -- rebuild
for gear in Board Skis; do
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "rebuild/Kiyone-$gear.blend"
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "docs/assets/Kiyone-$gear.glb"
done
```
