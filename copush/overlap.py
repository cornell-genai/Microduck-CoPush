"""How much of the box lies inside the target: the overlap fraction (h3, experiments/d2-heavybox/h3-overlap/).

The box footprint and the target zone are both rotated rectangles, so the overlap is exact polygon clipping
(Sutherland-Hodgman, the box clipped against the convex target): no sampling.

    overlap_fraction((bx, by), box_yaw, (0.28, 0.10), (tx, ty), target_yaw, (0.40, 0.20))     # 0.0 to 1.0

A rectangle is (centre x, centre y, yaw in radians, size = (length along the yaw direction, width across it)), as the
simulator builds both (copush.sim: BOX_HALF is half the box size; the target size is [length, width] along its own x, y).
"""
from __future__ import annotations

import math
from typing import List, Sequence, Tuple

Point = Tuple[float, float]
BOX_SIZE = (0.28, 0.10)                   # copush.sim.BOX_HALF x 2


def rect_corners(cx: float, cy: float, yaw: float, size: Sequence[float]) -> List[Point]:
    """The four corners, counter-clockwise."""
    c, s = math.cos(yaw), math.sin(yaw)
    hx, hy = size[0] / 2, size[1] / 2
    return [(cx + c * x - s * y, cy + s * x + c * y) for x, y in ((hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy))]


def polygon_area(poly: Sequence[Point]) -> float:
    """Area of a simple polygon (shoelace), absolute value."""
    a = 0.0
    for (x0, y0), (x1, y1) in zip(poly, list(poly[1:]) + list(poly[:1])):
        a += x0 * y1 - x1 * y0
    return abs(a) / 2


def clip_convex(subject: Sequence[Point], clip: Sequence[Point]) -> List[Point]:
    """subject clipped to the convex polygon clip (both counter-clockwise): Sutherland-Hodgman. [] when they do not meet."""
    out = list(subject)
    for (ax, ay), (bx, by) in zip(clip, list(clip[1:]) + list(clip[:1])):
        if not out:
            break
        ex, ey = bx - ax, by - ay

        def side(p: Point) -> float:                          # > 0: p is on the inside (left) of the clip edge
            return ex * (p[1] - ay) - ey * (p[0] - ax)
        src, out = out, []
        for i, p in enumerate(src):
            q = src[(i + 1) % len(src)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def overlap_fraction(box_xy: Point, box_yaw: float, box_size: Sequence[float],
                     target_xy: Point, target_yaw: float, target_size: Sequence[float]) -> float:
    """Fraction (0 to 1) of the box footprint that lies inside the target rectangle. A box larger than the target in one
    dimension can still reach at most target area / box area in that dimension; the fraction is of the BOX."""
    box = rect_corners(box_xy[0], box_xy[1], box_yaw, box_size)
    tgt = rect_corners(target_xy[0], target_xy[1], target_yaw, target_size)
    inter = clip_convex(box, tgt)
    if len(inter) < 3:
        return 0.0
    return max(0.0, min(1.0, polygon_area(inter) / (box_size[0] * box_size[1])))


def state_overlap(st: dict, box_size: Sequence[float] = BOX_SIZE) -> float:
    """The overlap of a copush.sim state dict (st["box"], st["goal"]), computed from the poses alone."""
    return overlap_fraction(st["box"]["position"], st["box"]["yaw"], box_size,
                            st["goal"]["position"], st["goal"]["yaw"], st["goal"]["size"])
