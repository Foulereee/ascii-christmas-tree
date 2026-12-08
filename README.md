# 🎄 ASCII Christmas Tree

圣诞树逐层长出，彩灯亮起，礼物和星光在飘雪中登场。

![ASCII 圣诞树演示](docs/frame-message.png)

## HTML

下载仓库后，用浏览器打开 [html/index.html](html/index.html)，即可离线播放。

## Cloudflare Workers

安装 Node.js 后，在仓库根目录执行。

```bash
npx wrangler dev --config cloudflare/wrangler.jsonc     # 本地预览
npx wrangler login                                     # 首次部署时登录
npx wrangler deploy --config cloudflare/wrangler.jsonc  # 上线部署
```

## Python 桌面版

使用 Python 3.10+ 和 Tkinter，在仓库根目录执行。

```bash
python -m pip install -r python/requirements.txt
python python/christmas_tree.py
```

空格暂停或继续，R 重播。桌面版按 Esc 退出。
