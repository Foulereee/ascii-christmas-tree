# 🎄 ASCII Christmas Tree

An animated ASCII Christmas tree with tiered growth, snow, ribbon lights, gifts, and a starburst. The Python desktop app and browser animation share the same scene data and 6 × 8 character grid.

![Full scene with the Merry Christmas greeting](docs/frame-message.png)

## 文件夹

- [`html/`](html/) 包含可离线打开的 [`index.html`](html/index.html)、浏览器渲染代码和构建脚本。
- [`cloudflare/`](cloudflare/) 包含 Worker 入口和 Wrangler 配置，直接提供同一个 HTML。
- [`python/`](python/) 包含 NumPy + Tkinter 桌面版、依赖清单和截图脚本。
- [`docs/`](docs/) 保存动画截图。

## HTML

下载仓库后，用浏览器打开 `html/index.html`。页面会自动播放，按空格或点击画面暂停和继续，按 R 或双击画面重播。启用系统的「减少动态效果」时，页面先显示完整画面。

## Cloudflare Workers

在仓库根目录运行以下命令。第一条用于本地预览，第二条将 Worker 部署到已登录的 Cloudflare 账户。

```bash
npx wrangler dev --config cloudflare/wrangler.jsonc
npx wrangler deploy --config cloudflare/wrangler.jsonc
```

首次部署时可用 `npx wrangler login` 登录。Wrangler 会将共享的 `html/index.html` 随 Worker 打包。 [Wrangler 文档](https://developers.cloudflare.com/workers/wrangler/)

## Python 桌面版

使用 Python 3.10 或更新版本。在仓库根目录安装依赖并运行。

```bash
python -m pip install -r python/requirements.txt
python python/christmas_tree.py
```

桌面版使用 Tkinter 开窗。Linux 若缺少 Tkinter，可安装系统的 `python3-tk` 软件包。空格暂停或继续，R 重播，Esc 退出。

## 修改和重新构建

树的几何、颜色、时间和贺词定义在 `python/christmas_tree.py`。编辑 `MESSAGE` 时使用该文件 `GLYPHS` 中定义的字符。修改 Python 场景或 `html/scene.js` 后，在仓库根目录重新生成 HTML。Worker 会在下次打包时使用新的页面。

```bash
python html/build.py
```

安装 Pillow 后可用 `python python/capture_frames.py` 重新生成 `docs/` 的截图。

## License

[MIT](LICENSE) © 2026 Foulereee
