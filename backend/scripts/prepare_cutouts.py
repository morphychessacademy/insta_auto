"""Convert pure-white-background studio images into smooth anti-aliased RGBA cutouts."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageFilter


def white_studio_to_rgba(
    src_path: Path,
    dst_path: Path,
    *,
    white_threshold: int = 232,
    chroma_tolerance: int = 20,
    keep_bottom_strip: bool = False,
) -> Tuple[int, int]:
    """Flood-fill exterior near-white pixels from image borders to create a clean transparent PNG cutout."""
    im = Image.open(src_path).convert("RGBA")
    w, h = im.size
    px = im.load()

    def is_bg(r: int, g: int, b: int) -> bool:
        return r >= white_threshold and g >= white_threshold and b >= white_threshold and (max(r, g, b) - min(r, g, b)) <= chroma_tolerance

    visited = bytearray(w * h)
    q: deque[tuple[int, int]] = deque()

    # Seed from top, left, right borders (and bottom if full piece cutout)
    for x in range(w):
        q.append((x, 0))
        if keep_bottom_strip is False:
            q.append((x, h - 1))
    for y in range(h):
        q.append((0, y))
        q.append((w - 1, y))

    while q:
        x, y = q.popleft()
        idx = y * w + x
        if visited[idx]:
            continue
        r, g, b, _a = px[x, y]
        if not is_bg(r, g, b):
            continue
        visited[idx] = 1
        if x > 0:
            q.append((x - 1, y))
        if x + 1 < w:
            q.append((x + 1, y))
        if y > 0:
            q.append((x, y - 1))
        if y + 1 < h:
            q.append((x, y + 1))

    # Build alpha mask and softly feather edges
    alpha = Image.new("L", (w, h), 255)
    apx = alpha.load()
    for y in range(h):
        for x in range(w):
            if visited[y * w + x]:
                apx[x, y] = 0

    alpha_soft = alpha.filter(ImageFilter.GaussianBlur(radius=1.2))
    # Keep interior solid and soften only around border
    apx_soft = alpha_soft.load()
    for y in range(h):
        for x in range(w):
            if visited[y * w + x]:
                # exterior stays transparent (allow gentle 1px feather only inside subject)
                apx_soft[x, y] = 0

    # Smooth transition on immediate subject edge pixels adjacent to background
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            if not visited[y * w + x]:
                bg_neighbors = (
                    visited[(y - 1) * w + x]
                    + visited[(y + 1) * w + x]
                    + visited[y * w + (x - 1)]
                    + visited[y * w + (x + 1)]
                )
                if bg_neighbors > 0:
                    r, g, b, _ = px[x, y]
                    lum = (r + g + b) / 3.0
                    if lum > 210:
                        apx_soft[x, y] = max(40, int(255 - (lum - 205) * 4))
                    else:
                        apx_soft[x, y] = min(230, apx_soft[x, y])

    im.putalpha(alpha_soft)

    # Also apply gentle fade at the very bottom 45px for table subjects so it blends seamlessly above footer
    if keep_bottom_strip:
        fade_h = min(55, h // 10)
        ap = im.getchannel("A")
        ap_px = ap.load()
        for y in range(h - fade_h, h):
            factor = max(0.0, (h - 1 - y) / float(fade_h))
            for x in range(w):
                ap_px[x, y] = int(ap_px[x, y] * factor)
        im.putalpha(ap)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst_path, format="PNG", optimize=True)
    return im.size
