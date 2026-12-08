"""Build a standalone HTML page from the Python scene and browser renderer."""

import base64
import gzip
import hashlib
import json
from pathlib import Path
import runpy

import numpy as np


HERE = Path(__file__).resolve().parent
STYLE = """
:root { color-scheme: dark; background: #02060a; }
body {
  margin: 0;
  min-height: 100vh;
  min-height: 100svh;
  display: grid;
  place-items: center;
}
canvas {
  display: block;
  width: min(100vw, 576px, 83.72093vh);
  width: min(100vw, 576px, 83.72093svh);
  height: auto;
  touch-action: manipulation;
}
canvas:focus-visible { outline: 1px solid #547384; outline-offset: -1px; }
"""


def encoded_scene(source):
    renderer = source["Renderer"]()
    scene = renderer.scene
    packed = bytearray()
    sections = {}
    for name, values, dtype in (
        ("positions", scene.positions, "<f4"),
        ("colors", scene.colors, "<f4"),
        ("times", scene.times, "<f4"),
        ("glyphs", scene.glyphs, "u1"),
        ("materials", scene.materials, "u1"),
        ("frost", scene.frost, "<f4"),
        ("giftIds", scene.gift_ids, "i1"),
        ("giftCenters", renderer.gift_centers, "<f4"),
        ("giftStarts", renderer.gift_starts, "<f4"),
        ("giftRibbons", renderer.gift_ribbons, "<f4"),
        ("floorGrid", renderer.floor_grid, "u1"),
        ("floorColor", renderer.floor_color, "<f4"),
        ("floorPhase", renderer.floor_phase, "<f4"),
        ("snow", renderer.snow, "<f4"),
    ):
        values = np.asarray(values, dtype=dtype)
        packed.extend(bytes(-len(packed) % values.itemsize))
        sections[name] = [len(packed), values.size, dtype]
        packed.extend(values.tobytes())

    data = {
        "sections": sections,
        "bytes": base64.b64encode(gzip.compress(packed, mtime=0)).decode("ascii"),
        "glyphs": list(source["GLYPHS"].items()),
        "starRays": source["STAR_RAYS"],
        "starY": renderer.star_center_y,
    }
    for constant in (
        "WIDTH", "SCENE_HEIGHT", "CELL_W", "CELL_H", "PLAYBACK_RATE", "BEAT",
        "GROW_START", "LIGHT_START", "STAR_START", "MESSAGE_START", "MESSAGE",
    ):
        data[constant] = source[constant]
    return json.dumps(data, separators=(",", ":"))


def csp_hash(content):
    digest = hashlib.sha256(content.encode("utf-8")).digest()
    return "'sha256-" + base64.b64encode(digest).decode("ascii") + "'"


def build():
    source = runpy.run_path(str(HERE.parent / "python" / "christmas_tree.py"))
    scene = encoded_scene(source)
    script = (HERE / "scene.js").read_text(encoding="utf-8")
    policy = (
        f"default-src 'none'; script-src {csp_hash(script)}; "
        f"style-src {csp_hash(STYLE)}; base-uri 'none'"
    )
    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{policy}">
<title>Merry Christmas 2026</title>
<style>{STYLE}</style>
</head>
<body>
<canvas id="winter" width="{source["WIDTH"]}" height="{source["SCENE_HEIGHT"]}" tabindex="0"
 aria-label="ASCII 圣诞树动画。点击或按空格暂停，双击或按 R 重播。">Merry Christmas 2026</canvas>
<noscript>请启用 JavaScript 以播放圣诞树动画。</noscript>
<script id="scene" type="application/json">{scene}</script>
<script>{script}</script>
</body>
</html>
"""
    payload = page.encode("utf-8")
    (HERE / "index.html").write_bytes(payload)
    print(f"Built index.html ({len(payload):,} bytes)")


if __name__ == "__main__":
    build()
