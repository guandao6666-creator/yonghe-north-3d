"""Extract 2D calligraphy contour polygons for '固始永和高级中学' and '姜春云题'
from the real front-gate photograph using Blender image loader + NumPy marching squares."""
import json
import math
import os
import sys
import bpy
import numpy as np

DEFAULT_OUT_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate_calligraphy_paths.json")
PHOTO_PATH = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else "gate_photo.jpg"
OUT_JSON = DEFAULT_OUT_JSON


def _box_blur(img: np.ndarray, radius: int = 1) -> np.ndarray:
    """Fast 2D separable box blur using numpy."""
    out = img.copy()
    for _ in range(radius):
        padded = np.pad(out, 1, mode="edge")
        out = (
            padded[:-2, :-2] + padded[:-2, 1:-1] + padded[:-2, 2:]
            + padded[1:-1, :-2] + padded[1:-1, 1:-1] + padded[1:-1, 2:]
            + padded[2:, :-2] + padded[2:, 1:-1] + padded[2:, 2:]
        ) / 9.0
    return out


def _marching_squares(field: np.ndarray, level: float = 0.5) -> list[list[tuple[float, float]]]:
    """Extract closed contour loops from a 2D scalar field (H, W) using marching squares.
    Coordinates are returned as (x, y) in pixel space (x in [0, W-1], y in [0, H-1], y increases upward)."""
    h, w = field.shape
    # Pad with 0 on all sides so every contour closes cleanly
    f = np.pad(field, 1, mode="constant", constant_values=0.0)
    H, W = f.shape

    # Edge table for marching squares (cell corners: bl=0, br=1, tr=2, tl=3)
    # Edges: 0=bottom(bl-br), 1=right(br-tr), 2=top(tr-tl), 3=left(tl-bl)
    SEG_TABLE = {
        0: [],
        1: [(3, 0)],
        2: [(0, 1)],
        3: [(3, 1)],
        4: [(1, 2)],
        5: [(3, 0), (1, 2)],
        6: [(0, 2)],
        7: [(3, 2)],
        8: [(2, 3)],
        9: [(2, 0)],
        10: [(0, 1), (2, 3)],
        11: [(2, 1)],
        12: [(1, 3)],
        13: [(1, 0)],
        14: [(0, 3)],
        15: [],
    }

    def interp(v0, v1):
        d = v1 - v0
        if abs(d) < 1e-8:
            return 0.5
        return max(0.0, min(1.0, (level - v0) / d))

    # Build adjacency map of directed/undirected segments keyed by quantized edge-point ID
    # Key each grid edge uniquely:
    # Horizontal edge (row r, col c -> c+1): ('h', r, c)
    # Vertical edge (row r -> r+1, col c): ('v', r, c)
    adj: dict[tuple, list[tuple]] = {}
    pts: dict[tuple, tuple[float, float]] = {}

    # Vectorize cell classification to skip empty cells fast
    b0 = (f[:-1, :-1] >= level).astype(np.uint8)
    b1 = (f[:-1, 1:] >= level).astype(np.uint8)
    b2 = (f[1:, 1:] >= level).astype(np.uint8)
    b3 = (f[1:, :-1] >= level).astype(np.uint8)
    code = b0 | (b1 << 1) | (b2 << 2) | (b3 << 3)
    rows, cols = np.nonzero((code > 0) & (code < 15))

    for r, c in zip(rows.tolist(), cols.tolist()):
        v0 = float(f[r, c])
        v1 = float(f[r, c + 1])
        v2 = float(f[r + 1, c + 1])
        v3 = float(f[r + 1, c])
        cd = int(code[r, c])

        def edge_key_pt(e):
            if e == 0:
                k = ("h", r, c)
                if k not in pts:
                    pts[k] = (c - 1 + interp(v0, v1), r - 1)
                return k
            elif e == 1:
                k = ("v", r, c + 1)
                if k not in pts:
                    pts[k] = (c, r - 1 + interp(v1, v2))
                return k
            elif e == 2:
                k = ("h", r + 1, c)
                if k not in pts:
                    pts[k] = (c - 1 + interp(v3, v2), r)
                return k
            else:
                k = ("v", r, c)
                if k not in pts:
                    pts[k] = (c - 1, r - 1 + interp(v0, v3))
                return k

        for e_a, e_b in SEG_TABLE[cd]:
            ka = edge_key_pt(e_a)
            kb = edge_key_pt(e_b)
            adj.setdefault(ka, []).append(kb)
            adj.setdefault(kb, []).append(ka)

    visited = set()
    loops: list[list[tuple[float, float]]] = []
    for start in adj:
        if start in visited:
            continue
        loop_keys = [start]
        visited.add(start)
        cur = start
        prev = None
        while True:
            nbs = adj.get(cur, [])
            nxt = None
            for nb in nbs:
                if nb != prev and nb not in visited:
                    nxt = nb
                    break
            if nxt is None:
                break
            visited.add(nxt)
            loop_keys.append(nxt)
            prev = cur
            cur = nxt
        if len(loop_keys) >= 6:
            loops.append([pts[k] for k in loop_keys])
    return loops


def _rdp(pts: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    """Ramer-Douglas-Peucker polyline simplification."""
    if len(pts) <= 3:
        return pts
    x0, y0 = pts[0]
    x1, y1 = pts[-1]
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    max_d = -1.0
    idx = 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        if ln < 1e-9:
            d = math.hypot(px - x0, py - y0)
        else:
            d = abs(dy * px - dx * py + x1 * y0 - y1 * x0) / ln
        if d > max_d:
            max_d = d
            idx = i
    if max_d > eps:
        left = _rdp(pts[: idx + 1], eps)
        right = _rdp(pts[idx:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def _simplify_closed(loop: list[tuple[float, float]], eps: float = 0.75) -> list[tuple[float, float]]:
    if len(loop) < 4:
        return loop
    half = len(loop) // 2
    p1 = _rdp(loop[: half + 1], eps)
    p2 = _rdp(loop[half:] + [loop[0]], eps)
    res = p1[:-1] + p2[:-1]
    return res if len(res) >= 3 else loop


def _poly_area(loop: list[tuple[float, float]]) -> float:
    a = 0.0
    n = len(loop)
    for i in range(n):
        x0, y0 = loop[i]
        x1, y1 = loop[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def main():
    img = bpy.data.images.load(PHOTO_PATH)
    w, h = img.size[0], img.size[1]
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    # Blender image pixels have row 0 at bottom (y=0 bottom, y=h-1 top)
    rgb = px[:, :, :3]
    # Gold/champagne calligraphy score: bright + warm yellow-ivory (high R, G, moderate B)
    lum = 0.40 * rgb[:, :, 0] + 0.45 * rgb[:, :, 1] + 0.15 * rgb[:, :, 2]
    warmth = (rgb[:, :, 0] + rgb[:, :, 1]) * 0.5 - rgb[:, :, 2]
    score = lum + 0.35 * np.clip(warmth, 0.0, 1.0)
    print(f"Loaded photo {w}x{h}, score min={score.min():.3f}, max={score.max():.3f}")

    # Inspect stone wall region:
    # From visual inspection of the photo (y=0 is bottom, y=1 is top):
    # - Main title '固始永和高级中学': x in [0.06, 0.90], y in [0.27, 0.54]
    # - Signature '姜春云题':           x in [0.59, 0.92], y in [0.11, 0.27]
    regions = {
        "title": (int(w * 0.065), int(w * 0.895), int(h * 0.275), int(h * 0.535), 0.50, 12.0, 0.52),
        "signature": (int(w * 0.595), int(w * 0.920), int(h * 0.115), int(h * 0.268), 0.48, 7.0, 0.42),
    }

    result = {"source_size": [w, h]}
    for key, (x0, x1, y0, y1, thresh, min_area, rdp_eps) in regions.items():
        roi = score[y0:y1, x0:x1]
        # Local background subtraction so uneven lighting across granite doesn't affect threshold
        smooth = _box_blur(roi, radius=1)
        # Estimate dark granite median
        bg = float(np.percentile(smooth, 35))
        peak = float(np.percentile(smooth, 99.5))
        norm = np.clip((smooth - bg) / max(peak - bg, 0.15), 0.0, 1.0)
        loops = _marching_squares(norm, level=thresh)
        clean_loops = []
        all_xs, all_ys = [], []
        for lp in loops:
            area = abs(_poly_area(lp))
            if area < min_area:
                continue
            simp = _simplify_closed(lp, eps=rdp_eps)
            if len(simp) < 3:
                continue
            # Convert to full-image normalized coords (0..1)
            norm_lp = [[round((x0 + p[0]) / w, 5), round((y0 + p[1]) / h, 5)] for p in simp]
            clean_loops.append(norm_lp)
            for nx, ny in norm_lp:
                all_xs.append(nx)
                all_ys.append(ny)
        bbox = [min(all_xs), min(all_ys), max(all_xs), max(all_ys)] if all_xs else [0, 0, 1, 1]
        total_pts = sum(len(l) for l in clean_loops)
        print(f"Region '{key}': {len(clean_loops)} loops, {total_pts} pts, bbox={bbox}, bg={bg:.3f}, peak={peak:.3f}")
        result[key] = {"bbox": bbox, "loops": clean_loops}

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(result, f, separators=(",", ":"))
    print(f"Saved {OUT_JSON} ({os.path.getsize(OUT_JSON)} bytes)")


if __name__ == "__main__":
    main()
