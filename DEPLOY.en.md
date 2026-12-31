# Deploy Moon Tide to GitHub Pages

[繁體中文](DEPLOY.md) ｜ **English**

[Back to the README](README.en.md) · [Play online](https://crazylittlej.github.io/moon-tide/) · [Kiyone’s Gear Studio](https://crazylittlej.github.io/moon-tide/studio.html) · [Deployment history](https://github.com/crazylittleJ/moon-tide/actions)

GitHub Pages publishes the game from `/docs` on the `main` branch. The engine, models, and web pages are all in the repository. Deployment requires no additional credentials or installation of Node.js, Blender, or Godot.

## Set up or re-enable Pages

1. Check that `main` contains [docs/index.html](docs/index.html), [docs/studio.html](docs/studio.html), [docs/kiyone.js](docs/kiyone.js), [docs/alpine.js](docs/alpine.js), [docs/assets/](docs/assets/), [docs/vendor/](docs/vendor/), and [docs/.nojekyll](docs/.nojekyll).
2. Open [Settings → Pages](https://github.com/crazylittleJ/moon-tide/settings/pages) in the repository.
3. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
4. Under **Branch**, select **main** and **/docs**, then click **Save**.
5. In [Actions](https://github.com/crazylittleJ/moon-tide/actions), check that **pages build and deployment** succeeded for the intended commit. Return to the Pages settings and click **Visit site**.

## Update and verify a release

1. On a development branch, edit the game or its assets under `docs/` and [test locally](README.en.md). If you changed the model or facial parameters, [rebuild and check both GLBs](KIYONE.en.md), then copy them into `docs/assets/`.
2. Review the changes with `git diff`, commit them, and merge into `main`. GitHub Pages automatically publishes the website changes. You can skip the **Save** step and keep the offline build local.
3. In [Actions](https://github.com/crazylittleJ/moon-tide/actions), check that the deployed commit matches the intended revision.
4. Check that Kiyone, the slope, and the three floating islands appear. Rotate the phone or resize the window to check the ringed moon and peaks in both orientations.
5. Open the [close-up view](https://crazylittlej.github.io/moon-tide/studio.html#face). Rotate to inspect the cheeks and nose tip, then check that the lashes follow the lids through a blink. In the [upper-body view](https://crazylittlej.github.io/moon-tide/studio.html#jacket), check the embroidered moon, lapels, and shoulder seams.
6. Select **雙板** (skis), and choose **雙板滑行** to return to the slope. Tap **開始滑行** to start. Check that the distance increases, then pause and resume.

## Roll back a release

If a release breaks the game, use **Revert** on the merged pull request in GitHub. To undo an individual non-merge commit, run `git revert <commit-sha>` with the SHA of the commit you want to undo. Merge the revert into `main`, check the deployment result, and play another test run.

## Troubleshooting

- **The home page returns 404.** Check the Pages publishing source and the workflow result. The public URL should include `/moon-tide/` and omit `/docs/`.
- **The title appears but Kiyone is missing.** In the **Network** tab of your browser’s developer tools, verify the exact capitalization of `assets/Kiyone-Board.glb` and `assets/Kiyone-Skis.glb`. Use relative asset paths without a leading `/`. Check that the browser supports WebGL.
- **An older build still appears.** Check the SHA of the last successful deployment. Open a private window or press Command+Shift+R in Chrome on macOS to bypass the cache.

See [GitHub’s guide to configuring a publishing source for Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
