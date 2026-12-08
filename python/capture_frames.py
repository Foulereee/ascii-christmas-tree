"""Render a few still frames of christmas_tree.py to PNG for the README.

Usage from the repository root: python python/capture_frames.py
Writes docs/frame-grow.png, docs/frame-lights.png, docs/frame-message.png
"""
import importlib.util
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "docs")
os.makedirs(OUT, exist_ok=True)

spec = importlib.util.spec_from_file_location(
    "christmas_tree", os.path.join(HERE, "christmas_tree.py")
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

renderer = mod.Renderer()
SHOTS = {
    "frame-grow.png": 5.2,      # tree grown, ornaments settling
    "frame-lights.png": 8.4,    # lights blinking
    "frame-message.png": 15.6,  # full card with the greeting
}

for name, t in SHOTS.items():
    image = renderer.render(t)
    if image.dtype != np.uint8:
        image = np.clip(image, 0, 255).astype(np.uint8)
    path = os.path.join(OUT, name)
    Image.fromarray(image).save(path)
    arr = np.asarray(image)
    print(f"{name}  t={t}s  shape={arr.shape}  mean={arr.mean():.1f}  "
          f"max={arr.max()}  -> {path}")
