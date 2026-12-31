# 小潔 · 月海滑行角色設定

**繁體中文** ｜ [English](KIYONE.en.md)

[查看 3D 特寫](https://crazylittlej.github.io/moon-tide/studio.html#face) · [單板試裝](https://crazylittlej.github.io/moon-tide/studio.html) · [雙板試裝](https://crazylittlej.github.io/moon-tide/studio.html#studio-skis) · [回到 README](README.md)

![正面、側面、背面及兩款雪具的 3D 模型](art/kiyone.webp)

## 臉部與表情

在試裝室點「特寫」，再慢慢轉到側面，可以看到額頭往鼻樑收窄，鼻尖、嘴唇和下巴各有一段弧度。眼窩略往內收，眼睛順著臉的曲面隆起。微笑時兩頰飽滿，眨眼時上睫毛會落在閉合的眼線上。

[模型生成程式](build_kiyone.py) 的 `relief()` 控制臉部曲面的深度，`cheek()` 讓眉眼、腮紅和唇線貼著同一個曲面。網頁著色器為下顎與鼻翼加上暖色陰影，並在朝下的部位補上雪地的冷色反光。

## 髮型與輪廓

小潔留著及頸的黑色短髮。兩側上半部順著耳上往後梳，在後腦略偏她左側的位置束起。下半部自然垂至頸後，末端微微內彎。紅色蝴蝶結綁在束髮處。

| 視角 | 辨識重點 |
| --- | --- |
| 正面 | 薄瀏海長短交錯，髮束之間露出額頭。臉側有兩綹較長的碎髮，畫面右側看得見紅緞帶。 |
| 側面 | 耳朵露出，耳上的髮束往後收攏，耳後的短髮保留厚度。 |
| 背面 | 蝴蝶結有捲起的緞面、金色滾邊和四芒星扣。兩條尾帶讓出黑貓的耳朵與眼睛。 |

單板時上身斜轉，靠近黑貓的尾帶往外揚。雙板時肩膀朝前，兩條尾帶自然下垂。兩款都保留深色和服式雪衣、梅花袖飾、紅背袋與金眼黑貓。

## 顏色與光線

| 部位 | 基礎色（sRGB） |
| --- | --- |
| 主髮色與暗部 | `#282333` · `#221D2C` |
| 紅緞帶與褶影 | `#DB163A` · `#8C1030` |
| 雪衣與金色滾邊 | `#202139` · `#FFBF56` |

雪道與試裝室共用 [Babylon.js 著色器](docs/kiyone.js)，透過分段明暗和暖色輪廓光呈現日系賽璐璐效果。GLB 內含幾何、材質底色、骨架與動作。直接在 Blender 或 Godot 中開啟時，光影會隨檢視器設定改變。

## 模型與驗證

| 模型 | 三角形 | 骨骼 | 驗證報告 |
| --- | ---: | ---: | --- |
| [單板](docs/assets/Kiyone-Board.glb) | 53,480 | 20 | [Board](tests/validation-Board.json) |
| [雙板](docs/assets/Kiyone-Skis.glb) | 53,564 | 23 | [Skis](tests/validation-Skis.json) |

兩款共用兩秒的 `Glide` 循環設計，包含重心轉移、眨眼、黑貓轉頭和緞帶擺動。模型以公尺為單位。Blender 使用 +Z 向上、−Y 朝前，匯出 GLB 後為 +Y 向上、+Z 朝前。

依照 [README 中的重建步驟](README.md) 產生兩份預設模型後，使用相同的 `BLENDER` 路徑執行下列檢查。每個動作從第 0 格檢查至第 48 格，涵蓋雪具與靴子定位、眨眼、循環接點，以及緞帶與黑貓的間距。髮結中心固定在頭髮上。

```sh
"$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_clearance.py -- rebuild
for gear in Board Skis; do
  "$BLENDER" -b --factory-startup --python-exit-code 1 -P tests/check_rig.py -- "rebuild/Kiyone-$gear.glb"
done
```
