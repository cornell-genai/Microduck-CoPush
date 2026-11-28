"""Rendering of review clips: two camera views, told-apart ducks, outlines and labels. Needs the simulator (mujoco, PIL).

Everything here is render-only. The replay runs first and only copies `qpos` every clip frame (read only); the frames are
drawn afterwards from a SECOND MjData, so nothing here can touch the episode. Colours are changed on materials and on the
box geom's rgba (the physics never reads them); no mass, friction, geometry or contact parameter is changed.

    ClipRenderer(model)         one renderer, reused for every clip of the process
    ClipRenderer.render(qposes, data, outdir)   writes <outdir>/follow/NNNN.jpg and <outdir>/top/NNNN.jpg
"""
from __future__ import annotations

import math
import os

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = (560, 420)                       # one view; the page shows two of them side by side
VIEWS = ("follow", "top")
DUCK_RGB = {"duck_a": (0.20, 0.52, 0.98), "duck_b": (1.00, 0.60, 0.08)}   # blue and orange (the page uses the same pair)
DUCK_PX = {"a": (90, 170, 255), "b": (255, 165, 40)}                       # the same colours for the label badges
BOX_RGBA = (0.52, 0.52, 0.50, 1.0)      # the box was the same orange as duck B: a mid grey now, so the outline shows
OUTLINE_BOX = (1.0, 1.0, 1.0, 1.0)
OUTLINE_TARGET = (0.35, 1.0, 0.45, 1.0)
MARK_BOX = (0.08, 0.08, 0.08, 1.0)
JPEG_QUALITY = 80
BOX_HALF = (0.14, 0.05)                 # the box's half sizes (copush.sim.BOX_HALF)
LINE_R = 0.0045                         # outline thickness (m, capsule radius)


def recolor(m: mujoco.MjModel) -> None:
    """Duck A blue, duck B orange, the box pale. Only mat_rgba / geom_rgba change (render side): the brightness of each
    part is kept, so the ducks keep their shading and details, with a new hue."""
    for mid in range(m.nmat):
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MATERIAL, mid) or ""
        duck = {"a_": "duck_a", "b_": "duck_b"}.get(name[:2])
        if not duck:
            continue
        r, g, b, a = m.mat_rgba[mid]
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        k = 0.30 + 0.85 * lum
        m.mat_rgba[mid] = [min(1.0, DUCK_RGB[duck][0] * k), min(1.0, DUCK_RGB[duck][1] * k), min(1.0, DUCK_RGB[duck][2] * k), a]
    gid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, "box_geom")
    if gid >= 0:
        m.geom_rgba[gid] = BOX_RGBA


def _line(scn, p0, p1, rgba, r=LINE_R) -> None:
    if scn.ngeom >= scn.maxgeom:
        return
    g = scn.geoms[scn.ngeom]
    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.zeros(9), np.asarray(rgba, np.float32))
    mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, r, np.asarray(p0, float), np.asarray(p1, float))
    g.emission = 0.6
    scn.ngeom += 1


def _rect(scn, cx, cy, yaw_deg, hx, hy, z, rgba, r=LINE_R) -> None:
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    pts = [(cx + c * x - s * y, cy + s * x + c * y, z) for x, y in ((hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy))]
    for k in range(4):
        _line(scn, pts[k], pts[(k + 1) % 4], rgba, r)


def _arrow(scn, cx, cy, yaw_deg, length, z, rgba, r=LINE_R) -> None:
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    tip = (cx + c * length, cy + s * length, z)
    _line(scn, (cx, cy, z), tip, rgba, r)
    for sign in (1, -1):                                   # the two sides of the arrow head
        a = math.radians(yaw_deg + 180 + sign * 28)
        _line(scn, tip, (tip[0] + 0.07 * math.cos(a), tip[1] + 0.07 * math.sin(a), z), rgba, r)


def _font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:                                      # Pillow older than 10.1
        return ImageFont.load_default()


def _smooth(a: np.ndarray, w: int) -> np.ndarray:
    """Centred moving average along axis 0, same length (edges use what exists)."""
    out = np.empty_like(a)
    for i in range(len(a)):
        out[i] = a[max(0, i - w):i + w + 1].mean(axis=0)
    return out


class ClipRenderer:
    def __init__(self, model: mujoco.MjModel, size=SIZE):
        self.m, self.size = model, size
        recolor(model)
        self.d = mujoco.MjData(model)                      # the renderer's own data: the env's is never touched
        self.r = mujoco.Renderer(model, height=size[1], width=size[0])
        self.fovy = float(model.vis.global_.fovy)
        self.f_big, self.f_small = _font(26), _font(15)
        self.qa = {}
        for duck, pre in (("duck_a", "a_"), ("duck_b", "b_")):
            j = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, pre + "trunk_base_freejoint")
            self.qa[duck] = int(model.jnt_qposadr[j])
        self.qb = int(model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "box_free")])

    def close(self) -> None:
        self.r.close()

    # camera paths for the whole clip, decided after the replay (the frames are known)
    def _cameras(self, data: dict):
        n = data["frames"]
        box = np.array([[b[0], b[1]] for b in data["box"]])
        pa = np.array([[p[0], p[1]] for p in data["duck_a"]])
        pb = np.array([[p[0], p[1]] for p in data["duck_b"]])
        t = data["target"]
        centre = (box + pa + pb) / 3.0
        spread = np.max(np.stack([np.linalg.norm(x - centre, axis=1) for x in (box, pa, pb)]), axis=0)
        w = max(1, int(round(0.5 * data["fps"])))
        look = _smooth(np.column_stack([0.5 * centre + 0.5 * box]), w)
        dist = np.clip(0.55 + 2.4 * _smooth(spread[:, None], w)[:, 0], 0.85, 2.2)
        # behind the box looking toward the target, fixed for the clip so the picture does not swing around
        az = math.degrees(math.atan2(t["y"] - box[0][1], t["x"] - box[0][0]))
        follow = [(look[i], float(dist[i]), az, -45.0) for i in range(n)]
        # top-down: one fixed frame around everything that moves and the whole target, for the entire clip
        hx, hy = t["size"][0] / 2, t["size"][1] / 2
        c, s = math.cos(math.radians(t["yaw_deg"])), math.sin(math.radians(t["yaw_deg"]))
        corners = [(t["x"] + c * x - s * y, t["y"] + s * x + c * y) for x in (hx, -hx) for y in (hy, -hy)]
        pts = np.vstack([box, pa, pb, np.array(corners)])
        lo, hi = pts.min(axis=0) - 0.22, pts.max(axis=0) + 0.22
        aspect = self.size[0] / self.size[1]
        tan = math.tan(math.radians(self.fovy) / 2)
        height = max((hi[1] - lo[1]), (hi[0] - lo[0]) / aspect, 0.8)
        top_dist = (height / 2) / tan + 0.12                   # + the height of the objects above the floor
        top = [(np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]), top_dist, 90.0, -90.0)] * n
        return {"follow": follow, "top": top}

    def _project(self, scn, p) -> tuple:
        cam = scn.camera[0]
        pos, fwd, up = np.array(cam.pos), np.array(cam.forward), np.array(cam.up)
        right = np.cross(fwd, up)
        v = np.asarray(p, float) - pos
        z = float(v @ fwd)
        f = (self.size[1] / 2) / math.tan(math.radians(self.fovy) / 2)
        return (self.size[0] / 2 + f * float(v @ right) / z, self.size[1] / 2 - f * float(v @ up) / z)

    def _draw_scene(self, view: str, cam_args, q: np.ndarray, data: dict, i: int) -> Image.Image:
        d, m = self.d, self.m
        d.qpos[:] = q
        mujoco.mj_forward(m, d)
        look, dist, az, el = cam_args
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = [look[0], look[1], 0.04]
        cam.distance, cam.azimuth, cam.elevation = dist, az, el
        self.r.update_scene(d, cam)
        scn = self.r.scene
        t = data["target"]
        bx, by, byaw = data["box"][i]
        zt = 0.004
        _rect(scn, t["x"], t["y"], t["yaw_deg"], t["size"][0] / 2, t["size"][1] / 2, zt, OUTLINE_TARGET, LINE_R * 1.3)
        _arrow(scn, t["x"], t["y"], t["yaw_deg"], max(t["size"]) * 0.42, zt, OUTLINE_TARGET, LINE_R * 1.3)
        ztop = 2 * float(self.m.geom_size[mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_GEOM, "box_geom")][2]) + 0.004
        _rect(scn, bx, by, byaw, BOX_HALF[0], BOX_HALF[1], ztop, OUTLINE_BOX, LINE_R * 1.3)
        c, s = math.cos(math.radians(byaw)), math.sin(math.radians(byaw))
        _line(scn, (bx - c * BOX_HALF[0], by - s * BOX_HALF[0], ztop), (bx + c * BOX_HALF[0], by + s * BOX_HALF[0], ztop), MARK_BOX, LINE_R * 0.8)
        img = Image.fromarray(self.r.render())
        draw = ImageDraw.Draw(img)
        for L, duck in (("A", "duck_a"), ("B", "duck_b")):
            x, y, _ = data[duck][i]
            z = float(d.qpos[self.qa[duck] + 2])
            px, py = self._project(scn, (x, y, z + (0.0 if view == "top" else 0.16)))
            colour = DUCK_PX[L.lower()]
            ry = 30 if view == "top" else 24
            cy = py - ry
            if view == "top":
                draw.line([(px, py), (px, cy + 14)], fill=colour, width=3)
            rad = 15
            draw.ellipse([px - rad - 2, cy - rad - 2, px + rad + 2, cy + rad + 2], fill=(10, 10, 10))
            draw.ellipse([px - rad, cy - rad, px + rad, cy + rad], fill=colour)
            draw.text((px, cy), L, font=self.f_big, fill=(5, 5, 5), anchor="mm")
        label = f"t {data['t'][i]:5.1f} s" + (f"   {data['phase'][i]}" if data["phase"] else "")
        draw.text((9, 9), label, font=self.f_small, fill=(0, 0, 0))
        draw.text((8, 8), label, font=self.f_small, fill=(255, 255, 255))
        draw.text((self.size[0] - 8, 8), "close view" if view == "follow" else "top view", font=self.f_small,
                  fill=(255, 255, 255), anchor="ra")
        return img

    def render(self, qposes: list, data: dict, outdir: str) -> int:
        """Write every frame of both views, one at a time. -> the number of frames."""
        cams = self._cameras(data)
        for view in VIEWS:
            os.makedirs(os.path.join(outdir, view), exist_ok=True)
        for i, q in enumerate(qposes):
            for view in VIEWS:
                img = self._draw_scene(view, cams[view][i], q, data, i)
                img.save(os.path.join(outdir, view, f"{i:04d}.jpg"), quality=JPEG_QUALITY)
        return len(qposes)
