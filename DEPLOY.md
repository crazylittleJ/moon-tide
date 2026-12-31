# 部署《月海滑行》到 GitHub Pages

**繁體中文** ｜ [English](DEPLOY.en.md)

[回到 README](README.md) · [線上試玩](https://crazylittlej.github.io/moon-tide/) · [小潔試裝室](https://crazylittlej.github.io/moon-tide/studio.html) · [部署紀錄](https://github.com/crazylittleJ/moon-tide/actions)

GitHub Pages 從 `main` 分支的 `/docs` 目錄發布遊戲。引擎、模型與網頁都隨版本提交，部署時無須安裝 Node.js、Blender 或 Godot，也無須另設金鑰。

## 初次設定或重新啟用

1. 確認 `main` 已包含 [docs/index.html](docs/index.html)、[docs/studio.html](docs/studio.html)、[docs/kiyone.js](docs/kiyone.js)、[docs/alpine.js](docs/alpine.js)、[docs/assets/](docs/assets/)、[docs/vendor/](docs/vendor/) 和 [docs/.nojekyll](docs/.nojekyll)。
2. 開啟倉庫的 [Settings → Pages](https://github.com/crazylittleJ/moon-tide/settings/pages)。
3. 在 **Build and deployment** 將 **Source** 設為 **Deploy from a branch**。
4. 在 **Branch** 選擇 **main** 和 **/docs**，按 **Save**。
5. 到 [Actions](https://github.com/crazylittleJ/moon-tide/actions) 確認該次提交的 **pages build and deployment** 已成功執行，再回到 Pages 設定頁按 **Visit site**。

## 更新與驗收

1. 在開發分支修改 `docs/` 下的遊戲或資源，依照 [README](README.md) 在本機試玩。若修改了模型或臉部參數，請依照[角色設定](KIYONE.md)重建並驗證兩款 GLB，再放入 `docs/assets/`。
2. 用 `git diff` 檢查變更，提交後合併到 `main`。GitHub Pages 會自動發布網站變更，無須再次按 **Save** 或上傳離線版。
3. 在 [Actions](https://github.com/crazylittleJ/moon-tide/actions) 比對部署的提交編號與預期版本。
4. 開啟遊戲，確認小潔、雪道與三座漂浮島都出現。旋轉手機或調整視窗比例，確認橫向與直向都能看見月環與遠山。
5. 打開[臉部特寫](https://crazylittlej.github.io/moon-tide/studio.html#face)，旋轉查看雙頰與鼻尖，確認眨眼時睫毛和眼皮同步。切到[上身視角](https://crazylittlej.github.io/moon-tide/studio.html#jacket)檢查月環刺繡、交領及肩線。
6. 選「雙板」，按「雙板滑行」返回雪道。按「開始滑行」後確認距離增加，再測試暫停與繼續。

## 還原版本

若新版有問題，可在 GitHub 用 **Revert** 還原對應的合併請求（PR）。若要還原一般提交，請將 `git revert <commit-sha>` 中的 `<commit-sha>` 換成該次提交的編號再執行。將還原提交合併至 `main` 後，重新檢查部署結果並試玩。

## 常見問題

- **首頁顯示 404**　核對 Pages 的發布來源與 Actions 結果。網址要包含 `/moon-tide/`，不需要再加 `/docs/`。
- **有標題但角色沒有載入**　開啟瀏覽器開發者工具的 **Network** 分頁，檢查 `assets/Kiyone-Board.glb` 和 `assets/Kiyone-Skis.glb` 的檔名大小寫。資源連結要用相對路徑，避免以 `/` 開頭。確認瀏覽器支援 WebGL。
- **仍然看見舊版**　先核對已完成部署的提交編號，再用無痕視窗開啟遊戲，或在 macOS 的 Chrome 按 Command+Shift+R 重新載入。

另見 [GitHub Pages 發布來源設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)。
