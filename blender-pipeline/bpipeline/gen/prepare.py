# -*- coding: utf-8 -*-
"""从 Xpert 截图里裁出原题参考图（只读，不改源图）。"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

FALLBACK_FRACTIONS = (0.033, 0.34, 0.95, 0.742)


def _longest_run(flags: np.ndarray) -> tuple[int, int]:
    best = (0, 0)
    start = None
    for i, v in enumerate(flags):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start > best[1] - best[0]:
                best = (start, i)
            start = None
    if start is not None and len(flags) - start > best[1] - best[0]:
        best = (start, len(flags))
    return best


def _row_gradient(gray: np.ndarray) -> np.ndarray:
    gx = np.abs(np.diff(gray, axis=1)).mean(axis=1)
    gy = np.abs(np.diff(gray, axis=0)).mean(axis=1)
    gy = np.pad(gy, (0, 1), mode="edge")
    return gx + gy


def _col_gradient(gray: np.ndarray) -> np.ndarray:
    gx = np.abs(np.diff(gray, axis=1)).mean(axis=0)
    gy = np.abs(np.diff(gray, axis=0)).mean(axis=0)
    gx = np.pad(gx, (0, 1), mode="edge")
    return gx + gy


def crop_dialog_image(im: Image.Image) -> Image.Image | None:
    """返回对话框里的图片区域；找不到就按默认比例裁。"""
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    h, w, _ = a.shape
    white = a.min(axis=2) > 0.88

    labels, n = ndimage.label(white)
    if n:
        sizes = np.bincount(labels.ravel())
        sizes[0] = 0
        idx = int(sizes.argmax())
        ys, xs = np.where(labels == idx)
        dx0, dx1 = int(xs.min()), int(xs.max() + 1)
        dy0, dy1 = int(ys.min()), int(ys.max() + 1)
    else:
        dx0, dy0, dx1, dy1 = 0, 0, w, h

    if (dx1 - dx0) * (dy1 - dy0) < 0.1 * w * h:
        dx0, dy0, dx1, dy1 = 0, 0, w, h

    sub = a[dy0:dy1, dx0:dx1]
    if sub.size == 0:
        return _fallback_crop(im)

    gray = sub.mean(axis=2)
    row_grad = _row_gradient(gray)
    row_cut = max(0.004, float(np.percentile(row_grad, 90)) * 0.15)
    row_active = (row_grad > row_cut) & (gray.mean(axis=1) < 0.85)
    row_start, row_end = _longest_run(row_active)
    if row_end - row_start < 0.12 * (dy1 - dy0):
        return _fallback_crop(im)

    band = sub[row_start:row_end]
    col_grad = _col_gradient(band.mean(axis=2))
    col_cut = max(0.003, float(np.percentile(col_grad, 90)) * 0.15)
    col_start, col_end = _longest_run(col_grad > col_cut)
    if col_end - col_start < 0.12 * (dx1 - dx0):
        return _fallback_crop(im)

    box = (dx0 + col_start, dy0 + row_start, dx0 + col_end, dy0 + row_end)
    crop = im.crop(box).convert("RGB")
    if crop.width < 120 or crop.height < 80:
        return _fallback_crop(im)
    return crop


def _fallback_crop(im: Image.Image) -> Image.Image:
    w, h = im.size
    fx0, fy0, fx1, fy1 = FALLBACK_FRACTIONS
    return im.crop((int(w * fx0), int(h * fy0), int(w * fx1), int(h * fy1))).convert("RGB")


def extract_references(task_dir: Path, out_dir: Path, limit: int = 8) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    for shot in sorted(task_dir.glob("ScreenShot_*.png")):
        try:
            im = Image.open(shot)
            crop = crop_dialog_image(im)
        except OSError:
            continue
        if crop is None:
            continue
        arr = np.asarray(crop)
        if arr.std() < 12:  # 纯色/页面截图，跳过
            continue
        out = out_dir / f"ref_{len(saved) + 1:02d}.png"
        crop.save(out)
        saved.append(str(out))
        if len(saved) >= limit:
            break
    return saved
