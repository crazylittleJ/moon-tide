# 部署《月海滑行》到 GitHub Pages

[遊戲首頁](https://crazylittlej.github.io/moon-tide/) · [小潔試裝室](https://crazylittlej.github.io/moon-tide/studio.html) · [部署紀錄](https://github.com/crazylittleJ/moon-tide/actions)

網站發布來源是 `main` 分支的 `/docs` 目錄。引擎、模型與網頁都隨版本提交，部署不需要安裝 Node.js、Blender 或 Godot，也不需要另設金鑰。

## 初次設定或重新啟用

1. 先確認 `main` 已包含 [docs/index.html](docs/index.html)、`docs/studio.html`、`docs/assets/`、`docs/vendor/` 和 `docs/.nojekyll`。
2. 打開倉庫的 [Settings → Pages](https://github.com/crazylittleJ/moon-tide/settings/pages)。
3. 在 **Build and deployment** 把 **Source** 設為 **Deploy from a branch**。
4. 在 **Branch** 選 **main** 和 **/docs**，按 **Save**。
5. 到 [Actions](https://github.com/crazylittleJ/moon-tide/actions) 確認對應提交的 **pages build and deployment** 執行成功，再從 Pages 設定頁按 **Visit site**。

## 更新版本

1. 在分支修改 `docs/` 下的遊戲或資源，依照 [README](README.md) 在本機試玩。若只改了模型生成程式，請先將驗證過的新 GLB 放入 `docs/assets/`。
2. 檢查 Git 差異後提交，將變更合併到 `main`。GitHub Pages 會自動發布網站變更，無須再次按 Save 或上傳離線版。
3. 在 Actions 核對部署的提交編號。用瀏覽器開啟遊戲，確認小潔出現，進試裝室切換雙板，返回雪道滑行，確認距離增加且可暫停與繼續。
4. 若新版本有問題，用 GitHub 的 **Revert** 還原對應 PR，或對一般提交執行 `git revert <commit-sha>`。把還原提交合併回 `main` 後重新核對部署結果。

## 常見問題

- **首頁 404**　核對 Pages 來源與 Actions 結果。網址要包含 `/moon-tide/`，不需要再加 `/docs/`。
- **有標題但角色沒有載入**　打開瀏覽器開發者工具的 Network 分頁，檢查 `assets/Kiyone-Board.glb` 和 `assets/Kiyone-Skis.glb` 的檔名大小寫。資源連結要用相對路徑，避免以 `/` 開頭。確認瀏覽器支援 WebGL。
- **看見舊版**　先核對部署完成的提交編號，再用無痕視窗開啟，或在 macOS 的 Chrome 按 Command+Shift+R 重新載入。

參考 [GitHub Pages 發布來源設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)。
