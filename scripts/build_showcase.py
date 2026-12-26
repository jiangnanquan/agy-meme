#!/usr/bin/env python3
"""Regenerate assets/sticker-showcase.webp from packs/gemini-neko/memes.json.

Usage:
    python3 scripts/build_showcase.py
"""
import json
import math
import os
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

REPO = Path(__file__).resolve().parent.parent
PACK_DIR = REPO / "packs" / "gemini-neko"
MEMES_JSON = PACK_DIR / "memes.json"
OUT_PATH = REPO / "assets" / "sticker-showcase.webp"

MOOD_ORDER = ["happy", "shy", "angry", "sad", "confused", "daily"]
BG_TOP_LEFT = np.array([245.0, 247.0, 249.0], dtype=np.float32)
BG_BOTTOM_RIGHT = np.array([231.0, 233.0, 246.0], dtype=np.float32)


def pick_grid(n: int) -> tuple[int, int]:
    """Choose a visually balanced (cols, rows) grid for n stickers."""
    # Prefer exact factorizations near 4:3 -> 1:1 landscape ratio first
    best = None
    for cols in range(max(4, int(math.sqrt(n))), min(10, n) + 1):
        rows = math.ceil(n / cols)
        empty = cols * rows - n
        ratio_penalty = abs((cols / rows) - 1.25)
        score = empty * 3.0 + ratio_penalty
        if best is None or score < best[0]:
            best = (score, cols, rows)
    return best[1], best[2]


def main() -> None:
    doc = json.loads(MEMES_JSON.read_text(encoding="utf-8"))
    ordered = []
    seen = set()
    for mood in MOOD_ORDER:
        for m in doc["memes"]:
            if m.get("tag") == mood and m["path"] not in seen:
                ordered.append(m)
                seen.add(m["path"])
    for m in doc["memes"]:
        if m["path"] not in seen:
            ordered.append(m)
            seen.add(m["path"])

    n = len(ordered)
    cols, rows = pick_grid(n)

    cell_w, cell_h = 166, 152
    pad_x, pad_y = 44, 34
    gap_x, gap_y = 14, 12
    W = pad_x * 2 + cols * cell_w + (cols - 1) * gap_x
    H = pad_y * 2 + rows * cell_h + (rows - 1) * gap_y

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (xx / (W - 1) * 0.55 + yy / (H - 1) * 0.45)
    bg_rgb = (
        BG_TOP_LEFT[None, None, :] * (1.0 - t[:, :, None])
        + BG_BOTTOM_RIGHT[None, None, :] * t[:, :, None]
    ).astype(np.uint8)
    bg_rgba = np.dstack([bg_rgb, np.full((H, W), 255, dtype=np.uint8)])
    canvas = Image.fromarray(bg_rgba, "RGBA")

    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=28, fill=255)
    canvas.putalpha(mask)

    sticker_size = 154
    for idx, m in enumerate(ordered):
        r_idx, c_idx = divmod(idx, cols)
        sp = PACK_DIR / m["path"]
        st = Image.open(sp).convert("RGBA")
        st.thumbnail((sticker_size, sticker_size), Image.Resampling.LANCZOS)
        cx = pad_x + c_idx * (cell_w + gap_x) + (cell_w - st.width) // 2
        cy = pad_y + r_idx * (cell_h + gap_y) + (cell_h - st.height) // 2
        canvas.alpha_composite(st, (cx, cy))

    canvas.save(OUT_PATH, "WEBP", quality=92, method=6)
    print(f"Built {OUT_PATH} ({n} stickers, {cols}x{rows}, {W}x{H}, {os.path.getsize(OUT_PATH)} bytes)")


if __name__ == "__main__":
    main()
