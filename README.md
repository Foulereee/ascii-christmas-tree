# 🎄 ASCII Christmas Tree — Terminal-Style Holiday Animation in Python

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![NumPy](https://img.shields.io/badge/NumPy-1.24%2B-013243?logo=numpy&logoColor=white)](https://numpy.org/)
[![Tkinter](https://img.shields.io/badge/GUI-Tkinter-FF6F00)](https://docs.python.org/3/library/tkinter.html)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

A tiny holiday gift: a **live ASCII-art Christmas tree** that grows, lights up, and wishes you
*Merry Christmas* — rendered entirely from character cells, in real time, at 50 FPS.
No web server, no browser, no game engine. Just **Python + NumPy + Tkinter**.

`ascii art` · `christmas tree` · `terminal animation` · `python animation` · `tkinter` ·
`numpy` · `holiday` · `xmas` · `festive` · `character art` · `pixel art`

![ASCII Christmas Tree — full scene with greeting](docs/frame-message.png)

---

## ✨ Features

- 🎄 **Fully character-rendered scene** — every pixel is a glyph cell (6×8 px), just like classic terminal art.
- 🌱 **Animated growth** — the tree grows tier by tier with eased motion (`ease()` smoothstep).
- 🔴 **Blinking lights & ornaments** — synced to a 0.58 s musical beat with accent flashes on the half-beat.
- ⭐ **Ray-cast star** on top, 🌟 **gifts** on the floor, and a **rotating perspective floor grid**.
- 💬 **Greeting message** drawn with a custom 5×7 bitmap font (`MERRY CHRISTMAS 2026`).
- 🎛️ **Keyboard controls** — pause, replay, quit.
- 🪶 **Zero heavy dependencies** — only `numpy`; `tkinter` ships with Python.
- 🖼️ **Deterministic** — a fixed RNG seed (`2026`) means everyone sees the exact same tree.

## 🎬 Preview

| Growing | Lights on |
|---|---|
| ![growing](docs/frame-grow.png) | ![lights](docs/frame-lights.png) |

## 🧰 Requirements

| Item | Version | Notes |
|---|---|---|
| **Python** | 3.10+ (tested on 3.14.2) | 3.8 may work but is untested |
| **NumPy** | 1.24+ (tested on 2.5.3) | the only third-party package |
| **Tkinter** | bundled with Python | on Debian/Ubuntu install `python3-tk` |
| **Display** | any desktop session | Tkinter needs a real display (no headless SSH) |

> [!NOTE]
> On Linux, if you get `ModuleNotFoundError: No module named 'tkinter'`,
> install it with `sudo apt install python3-tk` (Debian/Ubuntu) or
> `sudo dnf install python3-tkinter` (Fedora).

## 🚀 Quick Start

```bash
# 1. Clone
git clone https://github.com/Foulereee/ascii-christmas-tree.git
cd ascii-christmas-tree

# 2. Install the single dependency
pip install numpy

# 3. Run
python christmas_tree.py
```

A 576×688 window titled **“Christmas Tree · ASCII Winter”** opens and starts the animation immediately.

### Controls

| Key | Action |
|---|---|
| `Space` | Pause / resume |
| `R` or `Shift+R` | Replay from the beginning |
| `Esc` | Quit |

## 🔧 Customize

Open `christmas_tree.py` and change the constants at the top:

```python
MESSAGE      = "MERRY CHRISTMAS 2026"   # greeting text (A–Z, 0, 2, 6 and punctuation only)
FPS          = 50                       # frame rate
PLAYBACK_RATE = 1.24                    # animation speed multiplier
WIDTH, SCENE_HEIGHT = 576, 688          # window size in pixels
CELL_W, CELL_H = 6, 8                   # glyph cell size
```

- **Want another greeting?** Edit `MESSAGE`. Letters must exist in the `GLYPHS` bitmap dictionary —
  it covers `A C E H I M R S T W X O`, digits `0 2 6`, and the symbols `. : - + * = # % @ & x o`.
- **Want a bigger tree?** Raise `WIDTH` / `SCENE_HEIGHT`; the renderer rescales through
  `source_rows` / `source_cols`.
- **Want different colours?** Tune `GOLD`, `NEEDLES`, `GARLAND`, `LIGHT`, `ORNAMENT`, `GIFT`.

## 🖼️ Regenerating the screenshots

`capture_frames.py` renders three still frames without opening a window (useful for CI or docs):

```bash
python capture_frames.py
# -> docs/frame-grow.png, docs/frame-lights.png, docs/frame-message.png
```

## 🏗️ How it works

1. `Renderer.__init__` seeds `numpy.random.default_rng(2026)` and builds a `Points` scene:
   branch needles, garland spirals, lights, ornaments and gifts.
2. Each frame, `render(elapsed)` projects the 3-D points to screen space, buckets them into
   character cells, and shades the floor grid with an 18°/s rotation.
3. The scene is quantised into a `(ROWS, COLS, 3)` `uint8` buffer.
4. Tkinter pushes that buffer straight into a `PhotoImage` as a raw **PPM (P6)** stream —
   the fastest way to blit pixels from NumPy into Tk without extra libraries.

## 📁 Project layout

```
ascii-christmas-tree/
├── christmas_tree.py    # the animation (single file, ~670 lines)
├── capture_frames.py    # headless screenshot helper
├── docs/                # README screenshots
├── LICENSE              # MIT
└── README.md
```

## 🤝 Contributing

Issues and pull requests are welcome — especially new glyphs, extra scenes (snow, reindeer),
or a CLI flag to override `MESSAGE` without editing the source.

## 📄 License

Released under the **MIT License** — see [LICENSE](LICENSE).
Copyright © 2026 **Foulereee**.

---

## 中文说明

一个用 **Python + NumPy + Tkinter** 写的**字符画圣诞树动画**：树从底部逐层生长、彩灯按节拍闪烁、
顶部星星放射光线、地面是旋转的透视网格，最后用 5×7 点阵字显示 `MERRY CHRISTMAS 2026`。
全部由 **6×8 像素的字符格子** 实时渲染，50 FPS，单文件运行。

**环境要求**：Python 3.10+、NumPy 1.24+、Tkinter（Python 自带；Linux 需 `apt install python3-tk`）、
需要图形桌面（不支持纯命令行 SSH）。

**运行**：

```bash
pip install numpy
python christmas_tree.py
```

**按键**：`空格` 暂停/继续，`R` 重播，`Esc` 退出。

**自定义**：修改文件顶部的 `MESSAGE`（祝福语）、`FPS`、`PLAYBACK_RATE`、`WIDTH/SCENE_HEIGHT` 即可。

**关键词**：字符画圣诞树 / 圣诞树动画 / Python 圣诞树 / 终端艺术 / 点阵字 / 节日祝福 /
ASCII art / Christmas tree / terminal animation / Tkinter / NumPy。