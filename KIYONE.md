# 小潔 · A 款「清雅」的 3D 造型

**繁體中文** ｜ [English](KIYONE.en.md)

[回到 README](README.md) · [臉部特寫](https://crazylittlej.github.io/moon-tide/studio.html#face) · [單板](https://crazylittlej.github.io/moon-tide/studio.html) · [雙板](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis)

![小潔的清雅造型與臉部細節](art/kiyone.webp)

## 造型方向

小潔採用 A 款「清雅」的五官，雙頰比初稿略窄。她保留修長的琥珀色杏眼、圓潤的鼻尖與淡珊瑚色的唇色，嘴角略微上揚。開啟[臉部特寫](https://crazylittlej.github.io/moon-tide/studio.html#face)，從正面慢慢轉到側面，可以看到臉頰如何銜接下顎，以及鼻尖、唇峰與下巴的前後層次。

小潔是成年角色，約五頭身，比例介於寫實與 Q 版之間。穿著雪靴、屈膝滑行時，雪板底面到頭頂約 1.63 公尺。半束短髮、交領雪衣與日系賽璐璐雪道沿用前一版設計。

- **正面**　薄瀏海留出眉毛，長短不同的髮束垂到臉側。深色交領雪衣內襯米白色，袖口和下襬有梅花刺繡。
- **側面**　耳上髮束往後梳，露出耳廓與珍珠耳釘。下層頭髮自然垂到頸後。
- **背面**　蝴蝶結在後腦略偏小潔左側，長短兩條緞帶分開垂落。金眼黑貓趴在紅色背包上，轉頭時仍能看到眼睛。

## 雪衣剪裁

開啟[上身視角](https://crazylittlej.github.io/moon-tide/studio.html#jacket)，切換雙板握杖和單板展臂。米白與緋紅交領內有一層深色針織立領，胸前繡著雪道上空的月環。

- `dress()` 依胸廓與腰部弧度收放衣身，讓斜向衣褶順著交襟收進腰封。
- `facing()` 從腰封沿前襟繞過後頸，再折回另一側。腰封的金線和緞面共用同一片網格。
- `sleeve()` 用曲線連接肩膀與手肘。袖管依位置分配軀幹、上臂及前臂的骨骼權重，跟著滑行姿勢彎曲。背帶沿衣身表面繞到後方的貓背包。

## 臉型與五官

[Blender 生成程式](build_kiyone.py)與[貼圖繪製程式](model/paint_face.cjs)共用 [face.json](model/face.json)。建模時先在頭部局部座標中以毫米定位五官，最後才調整頭身比例。

- **臉頰**　`cheekInset` 控制雙頰外緣向內收的幅度。相較 A 款初稿，縮放前每側最多內收 3.8 毫米，該處臉寬約減少 6%。調整量在眼下與下巴附近逐漸降至零，保留原本的眼形、鼻尖、嘴唇與下巴。
- **側臉**　`section()` 與 `contour()` 決定臉部各高度的寬度和下顎弧度。`sculpt()` 塑出眼窩、鼻樑、鼻尖、鼻翼、唇峰與下唇。耳廓、上睫毛及髮束另有立體結構。
- **色彩**　`paint_face.cjs` 用曲線與漸層繪製眉眼、虹膜反光、腮紅與唇色。`portrait()` 將[已繪製的 2000 × 2000 像素 JPEG](model/Kiyone-Skin.jpg)對準臉部網格。若只改 `cheekInset`，重建兩款模型即可，無須重繪貼圖。若要調整眼形或配色，請照 [README](README.md) 先重繪，再重建模型。

## 眨眼與滑行動作

兩款模型都使用每秒 24 格、兩秒循環的 `Glide` 動作。`Lids` 骨骼帶動眼皮和上睫毛，雙眼在第 33、34 格閉合，第 37 格重新睜開。試裝室和雪道的 [WebGL 著色器](docs/kiyone.js)依骨骼動作調整虹膜遮蓋範圍與閉眼線條。小潔維持淺笑，目前沒有眼球追視、說話動畫或表情切換。

修改 `face.json` 的眼睛中心（`cx`、`cy`）、半徑（`rx`、`ry`）或眉眼間距（`brow`）時，請同步更新著色器 `PORTRAIT` 區段的對應數值。開啟「特寫」，從正面及斜側面看一次完整眨眼，確認上睫毛貼合眼皮、閉眼時看不到虹膜，睜眼後反光點回到原位。

`place()` 控制頭部的寬度、深度與下顎長度，`pose_point()` 同步調整軀幹、四肢與骨架。肩肘、腰部與膝蓋使用混合權重。單板採側身屈膝，雙板朝前握杖。整個動作循環中，雪靴、固定器與滑雪板的相對位置保持不變。

## 材質與光影

| 材質 | 基礎色（sRGB） |
| --- | --- |
| 主髮色與暗部 | `#241E21` · `#1A171B` |
| 緞帶與褶影 | `#B90E2B` · `#7D0A23` |
| 雪衣與梅花金線 | `#242537` · `#D69A53` |

雪道與試裝室共用 [Babylon.js 著色器](docs/kiyone.js)。小潔的臉以柔和的漸層和雪地反光呈現曲面。雪衣、紅緞帶、黑貓、背包及雪具採三段式明暗和暖色輪廓光。近景看得到髮絲反光和斜紋布料，遠景則降低細紋強度。GLB 包含幾何、骨架、動作與臉部貼圖。Blender 和 Godot 使用各自的材質和燈光，外觀會有差異。

## 模型與驗證

| 模型 | 三角形 | 骨骼 | glTF 報告 |
| --- | ---: | ---: | --- |
| [單板](docs/assets/Kiyone-Board.glb) | 153,920 | 20 | [Board](tests/validation-Board.json) |
| [雙板](docs/assets/Kiyone-Skis.glb) | 154,996 | 23 | [Skis](tests/validation-Skis.json) |

Blender 使用公尺，+Z 向上、−Y 朝前。GLB 使用 +Y 向上、+Z 朝前。依照 [README](README.md) 重建兩款模型後，使用相同的 `BLENDER` 路徑檢查 `rebuild/` 裡的 Blender 原始檔與 GLB。第 0 到 48 格都會檢查雪具與靴子定位、循環接點、眨眼，以及緞帶與背包的間距。另檢查兩側袖管的連續性、自交和背包碰撞。髮結底座與頭髮接觸是固定設計的一部分。

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_clearance.py -- rebuild
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_jacket.py -- rebuild
for gear in Board Skis; do
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "rebuild/Kiyone-$gear.blend"
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "rebuild/Kiyone-$gear.glb"
done
```
