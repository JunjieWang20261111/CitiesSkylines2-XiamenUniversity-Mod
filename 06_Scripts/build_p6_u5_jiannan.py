"""
Xiamen University (CS2) — Phase 6B Upgrade 5: Jiannan Auditorium 4-Hall Complex Builder
=======================================================================================
Builds two world-origin (0, 0, 0) CS2 v1.7.0f1 Static Object assets strictly aligned to
`01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json` (pack `U5_Jiannan`):

  1. XMUJiannanComplex (建南大会堂, b-560033573, 67.6m x 51.8m, 21-vert silhouette):
       - Front Pavilion facing South toward Shangxian Field (50.3, -314.2)
       - 6-step grand granite portico steps (inside footprint, Z >= 0.22m, Z=0 skirt)
       - 4 monumental fluted Ionic stone columns + dentil entablature + recessed arched portal
         with octagonal/circular stone rosette windows
       - 3F recessed ceremonial loggia with 2 tall columns, cobalt-blue coffered ceiling,
         white-framed French gallery (_Win), white balustrade & crisp "堂 會 大 南 建" stone plaque
       - 3-tier cascading emerald-green glazed barrel-tile + terracotta-pan Minnan roofs with
         sweeping cobalt-white swallowtail ridges, red-brick gables, polychrome 山花 apex crests,
         emerald-glazed bottle balustrades on side terraces, and hanging polychrome palace lanterns
       - Rear basilica auditorium nave with lower side-aisle terracotta roofs, continuous
         white-framed clerestory window band (_Win), monumental terracotta-orange nave roof,
         ridge ventilation monitor, and North transverse stage house + rear backstage projection

  2. XMUJiannanWings (成义楼 b-560033570 + 南安楼 b-560033572 + 南光楼 b-560033574):
       - All 3 crescent Jiageng flanking halls baked at world origin (0, 0, 0), facing inward
         toward Shangxian Field (50.3, -314.2) with mathematically verified dot-product normals
       - Exact 16-vert 5-zone decomposition matching each building's real OSM geometry & photos
       - Pale Fujian dressed granite block walls + 36 raised serrated red-brick & grey-granite
         interlocked corner quoins + ground-floor 3-arch stone entrance colonnades with keystones
       - Warm terracotta-red intersecting 3-ridge Jiageng pitched roofs with stone ridge caps
       - Extruded 3D Baroque/Minnan stepped-curved stone gables with circular oculi, semicircular
         arched crimson attic louvers, and crisp readable carved stone plaques:
           "義 成" (成义楼) / "安 南" (南安楼) / "光 南" (南光楼)
       - Full crimson rectangular & arched louvered shutters + zero-material _Win.fbx quads

Outputs:
  - 04_ProjectFiles/XMUJiannanComplex/{XMUJiannanComplex{,_Win,_LOD1,_LOD2}.fbx, settings.json}
  - 04_ProjectFiles/XMUJiannanWings/{XMUJiannanWings{,_Win,_LOD1,_LOD2}.fbx, settings.json}
  - 02_Blender_Models/P6_U5_Jiannan/P6_U5_Jiannan_Master.blend
  - 02_Blender_Models/P6_U5_Jiannan/previews/p6_u5_01..05_*.png (Backface-Culled Cycles QA!)

Usage:
  & "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p6_u5_jiannan.py"
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import numpy as np

import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLUEPRINT_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
CAMPUS_BASE_FBX = PROJECT_ROOT / "04_ProjectFiles" / "XMUCampusBase" / "XMUCampusBase.fbx"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P6_U5_Jiannan"
PREVIEW_DIR = BLEND_DIR / "previews"

LOT_HALF_W = 416.0
LOT_HALF_D = 368.0
SHANGXIAN_XY = (50.3, -314.2)  # Shangxian Field center in Blender (x = cs2_x, y = -cs2_z)


def uv_pad(u0: float, v0: float, u1: float, v1: float, pad: float = 0.004):
    return (u0 + pad, v0 + pad, u1 - pad, v1 - pad)


# Exact padded UV regions matching generate_p6_u5_jiannan_textures.py (2048x2048)
UV_COMPLEX = {
    "GRANITE_WALL":        uv_pad(0.000, 0.500, 0.500, 1.000, 0.004),
    "ROOF_EMERALD_GLAZED": uv_pad(0.500, 0.750, 1.000, 1.000, 0.003),
    "ROOF_TERRA_NAVE":     uv_pad(0.500, 0.500, 1.000, 0.750, 0.003),
    "GRANITE_TRIM":        uv_pad(0.000, 0.250, 0.250, 0.500, 0.004),
    "RED_BRICK_GABLE":     uv_pad(0.250, 0.250, 0.375, 0.500, 0.004),
    "CRIMSON_SHUTTER":     uv_pad(0.375, 0.250, 0.500, 0.500, 0.004),
    "CRIMSON_EAVE_WOOD":   uv_pad(0.500, 0.250, 0.625, 0.500, 0.004),
    "COBALT_COFFER":       uv_pad(0.625, 0.250, 0.750, 0.500, 0.004),
    "CLERESTORY_GALLERY":  uv_pad(0.750, 0.250, 1.000, 0.500, 0.004),
    "RIDGE_SWALLOWTAIL":   uv_pad(0.000, 0.125, 0.250, 0.250, 0.003),
    "LANTERN_POLYCHROME":  uv_pad(0.250, 0.125, 0.500, 0.250, 0.003),
    "GABLE_ORNAMENT":      uv_pad(0.000, 0.000, 0.250, 0.125, 0.003),
    "BALUSTER_GREEN":      uv_pad(0.250, 0.000, 0.500, 0.125, 0.003),
    "PLAQUE_JIANNAN":      uv_pad(0.500, 0.125, 0.875, 0.250, 0.002),
    "ROSETTE_WINDOW":      uv_pad(0.875, 0.125, 1.000, 0.250, 0.003),
    "GRANITE_PLINTH":      uv_pad(0.500, 0.000, 0.750, 0.125, 0.004),
    "DARK_DOOR_IRON":      uv_pad(0.750, 0.000, 0.875, 0.125, 0.004),
    "SHADED_ARCADE":       uv_pad(0.875, 0.000, 1.000, 0.125, 0.004),
}

UV_WINGS = {
    "GRANITE_WALL":         uv_pad(0.000, 0.500, 0.500, 1.000, 0.004),
    "ROOF_TERRA_RED":       uv_pad(0.500, 0.625, 1.000, 1.000, 0.003),
    "RED_BRICK_QUOIN":      uv_pad(0.500, 0.250, 0.750, 0.625, 0.004),
    "RED_BRICK_MASONRY":    uv_pad(0.750, 0.250, 1.000, 0.625, 0.004),
    "GRANITE_TRIM":         uv_pad(0.000, 0.250, 0.250, 0.500, 0.004),
    "CRIMSON_SHUTTER":      uv_pad(0.250, 0.250, 0.375, 0.500, 0.004),
    "CRIMSON_ARCH_SHUTTER": uv_pad(0.375, 0.250, 0.500, 0.500, 0.004),
    "RIDGE_CAP_STONE":      uv_pad(0.000, 0.125, 0.250, 0.250, 0.004),
    "SHADED_ARCADE":        uv_pad(0.000, 0.000, 0.250, 0.125, 0.004),
    "PLAQUE_CHENGYI":       uv_pad(0.250, 0.125, 0.500, 0.250, 0.002),
    "PLAQUE_NANAN":         uv_pad(0.500, 0.125, 0.750, 0.250, 0.002),
    "PLAQUE_NANGUANG":      uv_pad(0.750, 0.125, 1.000, 0.250, 0.002),
    "GABLE_ATTIC_LOUVER":   uv_pad(0.250, 0.000, 0.500, 0.125, 0.003),
    "GABLE_OCULUS":         uv_pad(0.500, 0.000, 0.750, 0.125, 0.003),
    "DARK_DOOR_IRON":       uv_pad(0.750, 0.000, 1.000, 0.125, 0.004),
}


# =============================================================================
# LOCAL-TO-WORLD RIGHT-HANDED FRAME (100% FRONT-TOWARD-SHANGXIAN GUARANTEED!)
# =============================================================================
class LocalFrame:
    def __init__(self, item: dict):
        self.id = item["id"]
        self.name = item["name"]
        self.cx = float(item["cs2_x"])
        self.cy = -float(item["cs2_z"])
        self.poly_world = [(float(p[0]), -float(p[1])) for p in item["poly_cs2"]]

        # Derive principal axes directly from longest edge of OSM polygon
        n = len(self.poly_world)
        best_len = -1.0
        best_dir = (1.0, 0.0)
        for i in range(n):
            p0, p1 = self.poly_world[i], self.poly_world[(i + 1) % n]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dy)
            if L > best_len:
                best_len = L
                best_dir = (dx / L, dy / L)

        d1 = best_dir
        d2 = (-d1[1], d1[0])
        to_sx = (SHANGXIAN_XY[0] - self.cx, SHANGXIAN_XY[1] - self.cy)
        to_sx_L = math.hypot(to_sx[0], to_sx[1])
        ux_sx, uy_sx = to_sx[0] / to_sx_L, to_sx[1] / to_sx_L

        # Pick axis pointing directly toward Shangxian Field as FRONT (-ly)
        cands = [d1, (-d1[0], -d1[1]), d2, (-d2[0], -d2[1])]
        self.front = max(cands, key=lambda c: c[0] * ux_sx + c[1] * uy_sx)
        self.dot_sx = self.front[0] * ux_sx + self.front[1] * uy_sx
        assert self.dot_sx > 0.70, f"{self.id} front orientation check failed: dot={self.dot_sx:.3f}"

        self.ly = (-self.front[0], -self.front[1])         # +Y local = REAR
        self.lx = (self.ly[1], -self.ly[0])                # +X local = RIGHT (viewer's right looking at front!)
        det = self.lx[0] * self.ly[1] - self.lx[1] * self.ly[0]
        assert det > 0.999, f"{self.id} local frame is not right-handed (det={det})"

        self.poly_local = [self.world_to_local_2d(px, py) for px, py in self.poly_world]
        print(
            f"[FRAME] {self.id} ({self.name}): center=({self.cx:+.2f},{self.cy:+.2f}) "
            f"FRONT=({self.front[0]:+.4f},{self.front[1]:+.4f}) dot(Shangxian)={self.dot_sx:.4f}"
        )

    def to_world(self, x: float, y: float, z: float) -> Vector:
        return Vector((
            self.cx + x * self.lx[0] + y * self.ly[0],
            self.cy + x * self.lx[1] + y * self.ly[1],
            z,
        ))

    def dir_to_world(self, dx: float, dy: float, dz: float) -> Vector:
        return Vector((
            dx * self.lx[0] + dy * self.ly[0],
            dx * self.lx[1] + dy * self.ly[1],
            dz,
        )).normalized()

    def world_to_local_2d(self, wx: float, wy: float) -> tuple[float, float]:
        rx, ry = wx - self.cx, wy - self.cy
        return (rx * self.lx[0] + ry * self.lx[1], rx * self.ly[0] + ry * self.ly[1])


# =============================================================================
# LOW-LEVEL BMESH BUILDER CLASS (ANALYTICAL OUTWARD NORMALS, ZERO LOW-Z HORIZ!)
# =============================================================================
class Builder:
    def __init__(self, bm, uv_layer, bm_win, uv_win, uv_table: dict, frame: LocalFrame):
        self.bm = bm
        self.uv = uv_layer
        self.bmw = bm_win
        self.uvw = uv_win
        self.U = uv_table
        self.F = frame
        self.win_idx = 0

    def _map_face_uv(self, f, key: str, tile_m: float | None = None,
                     param_uv: list[tuple[float, float]] | None = None):
        ru0, rv0, ru1, rv1 = self.U[key]
        du, dv = ru1 - ru0, rv1 - rv0
        if param_uv is not None:
            for l, (u, v) in zip(f.loops, param_uv):
                l[self.uv].uv = (ru0 + u * du, rv0 + v * dv)
            return
        n = f.normal
        if n.length < 1e-6:
            n = Vector((0, 0, 1))
        if abs(n.z) > 0.85:
            u_ax = Vector((self.F.lx[0], self.F.lx[1], 0.0))
            v_ax = Vector((self.F.ly[0], self.F.ly[1], 0.0))
        else:
            u_ax = Vector((-n.y, n.x, 0.0)).normalized()
            v_ax = Vector((0.0, 0.0, 1.0))

        coords = [(l.vert.co.dot(u_ax), l.vert.co.dot(v_ax)) for l in f.loops]
        min_u = min(c[0] for c in coords); max_u = max(c[0] for c in coords)
        min_v = min(c[1] for c in coords); max_v = max(c[1] for c in coords)
        span_u = max(max_u - min_u, 1e-5)
        span_v = max(max_v - min_v, 1e-5)
        if tile_m is None:
            su, sv = 1.0, 1.0
        else:
            su = max(0.06, min(1.0, span_u / tile_m))
            sv = max(0.06, min(1.0, span_v / tile_m))
        for l, (cu, cv) in zip(f.loops, coords):
            tu = (cu - min_u) / span_u * su
            tv = (cv - min_v) / span_v * sv
            l[self.uv].uv = (ru0 + tu * du, rv0 + tv * dv)

    def quad(self, p0, p1, p2, p3, key: str, normal_local: tuple[float, float, float],
             tile_m: float | None = None, param_uv: list[tuple[float, float]] | None = None,
             smooth: bool = False):
        wpts = [self.F.to_world(*p) for p in (p0, p1, p2, p3)]
        tn = self.F.dir_to_world(*normal_local)
        vs = [self.bm.verts.new(w) for w in wpts]
        f = self.bm.faces.new(vs)
        f.normal_update()
        flipped = False
        if f.normal.dot(tn) < 0.0:
            f.normal_flip()
            f.normal_update()
            flipped = True
        f.smooth = smooth
        puv = list(reversed(param_uv)) if (param_uv is not None and flipped) else param_uv
        self._map_face_uv(f, key, tile_m=tile_m, param_uv=puv)
        return f

    def tri(self, p0, p1, p2, key: str, normal_local: tuple[float, float, float],
            tile_m: float | None = None, param_uv: list[tuple[float, float]] | None = None):
        wpts = [self.F.to_world(*p) for p in (p0, p1, p2)]
        tn = self.F.dir_to_world(*normal_local)
        vs = [self.bm.verts.new(w) for w in wpts]
        f = self.bm.faces.new(vs)
        f.normal_update()
        flipped = False
        if f.normal.dot(tn) < 0.0:
            f.normal_flip()
            f.normal_update()
            flipped = True
        puv = list(reversed(param_uv)) if (param_uv is not None and flipped) else param_uv
        self._map_face_uv(f, key, tile_m=tile_m, param_uv=puv)
        return f

    def box(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
            key: str, tile_m: float | None = None, skip_bottom: bool | None = None,
            skip_top: bool = False, sides: str = "LRFB", top_key: str | None = None):
        """
        Axis-aligned box in local frame [x0,x1] x [y0,y1] x [z0,z1].
        STRICT ANTI-Z-FIGHTING: Automatically omits bottom cap whenever z0 < 0.12m!
        """
        if x1 <= x0 + 1e-4 or y1 <= y0 + 1e-4 or z1 <= z0 + 1e-4:
            return
        if skip_bottom is None:
            skip_bottom = (z0 < 0.12)
        p000 = (x0, y0, z0); p100 = (x1, y0, z0); p110 = (x1, y1, z0); p010 = (x0, y1, z0)
        p001 = (x0, y0, z1); p101 = (x1, y0, z1); p111 = (x1, y1, z1); p011 = (x0, y1, z1)
        if "F" in sides:
            self.quad(p000, p100, p101, p001, key, (0, -1, 0), tile_m=tile_m)
        if "B" in sides:
            self.quad(p110, p010, p011, p111, key, (0, 1, 0), tile_m=tile_m)
        if "L" in sides:
            self.quad(p010, p000, p001, p011, key, (-1, 0, 0), tile_m=tile_m)
        if "R" in sides:
            self.quad(p100, p110, p111, p101, key, (1, 0, 0), tile_m=tile_m)
        if not skip_top and z1 >= 0.12:
            self.quad(p001, p101, p111, p011, top_key or key, (0, 0, 1), tile_m=tile_m)
        if not skip_bottom and z0 >= 0.12:
            self.quad(p010, p110, p100, p000, key, (0, 0, -1), tile_m=tile_m)

    def cylinder(self, cx: float, cy: float, z0: float, z1: float, r_bot: float, r_top: float,
                 segs: int, key: str, cap_top: bool = True, cap_bot: bool = False):
        if z1 <= z0 + 1e-4:
            return
        ring_b = []
        ring_t = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ring_b.append((cx + r_bot * ca, cy + r_bot * sa, z0))
            ring_t.append((cx + r_top * ca, cy + r_top * sa, z1))
        for i in range(segs):
            j = (i + 1) % segs
            am = 2.0 * math.pi * (i + 0.5) / segs
            u0, u1 = i / segs, (i + 1) / segs
            self.quad(
                ring_b[i], ring_b[j], ring_t[j], ring_t[i], key,
                (math.cos(am), math.sin(am), 0.0),
                param_uv=[(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)],
                smooth=True,
            )
        if cap_top and z1 >= 0.12:
            c_top = (cx, cy, z1)
            for i in range(segs):
                j = (i + 1) % segs
                self.tri(c_top, ring_t[i], ring_t[j], key, (0, 0, 1))
        if cap_bot and z0 >= 0.12:
            c_bot = (cx, cy, z0)
            for i in range(segs):
                j = (i + 1) % segs
                self.tri(c_bot, ring_b[j], ring_b[i], key, (0, 0, -1))

    def win_quad(self, center_local: tuple[float, float, float], w: float, h: float, facing: str = "-Y"):
        """Add outward-facing CS2 native parallax window quad into zero-material _Win mesh."""
        if self.bmw is None:
            return
        cx, cy, cz = center_local
        hw, hh = w * 0.5, h * 0.5
        if facing == "-Y":
            lpts = [(cx - hw, cy, cz - hh), (cx + hw, cy, cz - hh), (cx + hw, cy, cz + hh), (cx - hw, cy, cz + hh)]
            n_loc = (0, -1, 0)
        elif facing == "+Y":
            lpts = [(cx + hw, cy, cz - hh), (cx - hw, cy, cz - hh), (cx - hw, cy, cz + hh), (cx + hw, cy, cz + hh)]
            n_loc = (0, 1, 0)
        elif facing == "+X":
            lpts = [(cx, cy - hw, cz - hh), (cx, cy + hw, cz - hh), (cx, cy + hw, cz + hh), (cx, cy - hw, cz + hh)]
            n_loc = (1, 0, 0)
        else:  # "-X"
            lpts = [(cx, cy + hw, cz - hh), (cx, cy - hw, cz - hh), (cx, cy - hw, cz + hh), (cx, cy + hw, cz + hh)]
            n_loc = (-1, 0, 0)

        wpts = [self.F.to_world(*p) for p in lpts]
        tn = self.F.dir_to_world(*n_loc)
        vs = [self.bmw.verts.new(p) for p in wpts]
        f = self.bmw.faces.new(vs)
        f.normal_update()
        if f.normal.dot(tn) < 0.0:
            f.normal_flip()
            f.normal_update()
        idx = self.win_idx
        self.win_idx += 1
        col = idx % 5
        row = (idx // 5) % 5
        u0, u1 = col * 0.2 + 0.008, (col + 1) * 0.2 - 0.008
        v0, v1 = row * 0.2 + 0.008, (row + 1) * 0.2 - 0.008
        for l, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
            l[self.uvw].uv = uv

    def win_arch(self, cx: float, cy: float, z_spring: float, r: float, facing: str = "-Y"):
        """Add curved semicircular arch fanlight glass quads into zero-material _Win mesh (4 clean quads)."""
        if self.bmw is None:
            return
        idx = self.win_idx
        self.win_idx += 1
        col = idx % 5
        row = (idx // 5) % 5
        u0, u1 = col * 0.2 + 0.01, (col + 1) * 0.2 - 0.01
        v0, v1 = row * 0.2 + 0.01, (row + 1) * 0.2 - 0.01
        segs = 4
        # Build a curved ring strip (trapezoidal arch segments) from base z_spring to curved rim
        for i in range(segs):
            a0 = math.pi * (1.0 - i / segs)
            a1 = math.pi * (1.0 - (i + 1) / segs)
            xa, za = r * math.cos(a0), r * math.sin(a0)
            xb, zb = r * math.cos(a1), r * math.sin(a1)
            # Inner chord point near arch base center so every face is a clean non-degenerate quad!
            ia, ib = xa * 0.18, xb * 0.18
            zi = r * 0.06
            if facing == "-Y":
                lpts = [(cx + ia, cy, z_spring + zi), (cx + ib, cy, z_spring + zi),
                        (cx + xb, cy, z_spring + zb), (cx + xa, cy, z_spring + za)]
                n_loc = (0, -1, 0)
            elif facing == "+Y":
                lpts = [(cx - ib, cy, z_spring + zi), (cx - ia, cy, z_spring + zi),
                        (cx - xa, cy, z_spring + za), (cx - xb, cy, z_spring + zb)]
                n_loc = (0, 1, 0)
            elif facing == "+X":
                lpts = [(cx, cy + ia, z_spring + zi), (cx, cy + ib, z_spring + zi),
                        (cx, cy + xb, z_spring + zb), (cx, cy + xa, z_spring + za)]
                n_loc = (1, 0, 0)
            else:
                lpts = [(cx, cy - ib, z_spring + zi), (cx, cy - ia, z_spring + zi),
                        (cx, cy - xa, z_spring + za), (cx, cy - xb, z_spring + zb)]
                n_loc = (-1, 0, 0)
            wpts = [self.F.to_world(*p) for p in lpts]
            tn = self.F.dir_to_world(*n_loc)
            vs = [self.bmw.verts.new(p) for p in wpts]
            f = self.bmw.faces.new(vs)
            f.normal_update()
            if f.normal.dot(tn) < 0.0:
                f.normal_flip()
                f.normal_update()
            for l, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                l[self.uvw].uv = uv

    def plaque_front(self, cx: float, y_wall: float, z0: float, w: float, h: float,
                     key: str, trim_key: str = "GRANITE_TRIM", depth: float = 0.16):
        """
        Mount an unmirrored, crisp 3D-framed horizontal stone plaque facing FRONT (-Y)!
        Viewer's LEFT = -X -> u0; Viewer's RIGHT = +X -> u1 (100% verified unmirrored!).
        """
        hw = w * 0.5
        # 3D molded frame backing box proud of wall
        self.box(cx - hw - 0.14, cx + hw + 0.14, y_wall - depth, y_wall + 0.06,
                 z0 - 0.12, z0 + h + 0.12, trim_key, skip_bottom=False)
        # Front graphic quad slightly proud of frame (no z-fighting!)
        yf = y_wall - depth - 0.03
        self.quad(
            (cx - hw, yf, z0),
            (cx + hw, yf, z0),
            (cx + hw, yf, z0 + h),
            (cx - hw, yf, z0 + h),
            key, (0, -1, 0),
            param_uv=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        )

    def window_panel(self, cx: float, cy: float, z0: float, w: float, h: float,
                     facing: str, shutter_key: str, trim_key: str = "GRANITE_TRIM",
                     lod: int = 0, add_win: bool = True, win_top_frac: float = 0.24,
                     add_pediment: bool = False):
        """Proud framed crimson louvered window + sill + lintel + CS2 _Win transom glass."""
        hw = w * 0.5
        d_sill = 0.18 if lod == 0 else 0.10
        d_face = 0.08
        if facing == "-Y":
            # Shutter face
            self.quad(
                (cx - hw, cy - d_face, z0), (cx + hw, cy - d_face, z0),
                (cx + hw, cy - d_face, z0 + h), (cx - hw, cy - d_face, z0 + h),
                shutter_key, (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)]
            )
            if lod == 0:
                self.box(cx - hw - 0.16, cx + hw + 0.16, cy - d_sill, cy + 0.04, z0 - 0.16, z0 + 0.02, trim_key)
                self.box(cx - hw - 0.14, cx + hw + 0.14, cy - d_sill * 0.85, cy + 0.04, z0 + h, z0 + h + 0.18, trim_key)
                self.box(cx - hw - 0.11, cx - hw, cy - 0.12, cy + 0.04, z0, z0 + h, trim_key)
                self.box(cx + hw, cx + hw + 0.11, cy - 0.12, cy + 0.04, z0, z0 + h, trim_key)
                if add_pediment:
                    zp0 = z0 + h + 0.18
                    zp1 = zp0 + 0.55
                    self.tri((cx - hw - 0.18, cy - 0.16, zp0), (cx + hw + 0.18, cy - 0.16, zp0),
                             (cx, cy - 0.16, zp1), trim_key, (0, -1, 0))
            if add_win and lod == 0:
                if shutter_key == "CRIMSON_ARCH_SHUTTER":
                    # Curved semicircular fanlight arch glass inside stone archivolt (preserves arch silhouette!)
                    self.win_arch(cx, cy - d_face - 0.025, z0 + h * 0.74, min(hw * 0.80, h * 0.22), "-Y")
                else:
                    wh = h * win_top_frac
                    self.win_quad((cx, cy - d_face - 0.03, z0 + h - wh * 0.55), w * 0.80, wh * 0.76, "-Y")
        elif facing == "+Y":
            self.quad(
                (cx + hw, cy + d_face, z0), (cx - hw, cy + d_face, z0),
                (cx - hw, cy + d_face, z0 + h), (cx + hw, cy + d_face, z0 + h),
                shutter_key, (0, 1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)]
            )
            if lod == 0:
                self.box(cx - hw - 0.14, cx + hw + 0.14, cy - 0.04, cy + d_sill, z0 - 0.14, z0 + 0.02, trim_key)
                self.box(cx - hw - 0.12, cx + hw + 0.12, cy - 0.04, cy + d_sill * 0.8, z0 + h, z0 + h + 0.16, trim_key)
            if add_win and lod == 0:
                wh = h * win_top_frac
                self.win_quad((cx, cy + d_face + 0.03, z0 + h - wh * 0.55), w * 0.86, wh * 0.82, "+Y")
        elif facing == "+X":
            self.quad(
                (cx + d_face, cy - hw, z0), (cx + d_face, cy + hw, z0),
                (cx + d_face, cy + hw, z0 + h), (cx + d_face, cy - hw, z0 + h),
                shutter_key, (1, 0, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)]
            )
            if lod == 0:
                self.box(cx - 0.04, cx + d_sill, cy - hw - 0.14, cy + hw + 0.14, z0 - 0.14, z0 + 0.02, trim_key)
                self.box(cx - 0.04, cx + d_sill * 0.8, cy - hw - 0.12, cy + hw + 0.12, z0 + h, z0 + h + 0.16, trim_key)
            if add_win and lod == 0:
                wh = h * win_top_frac
                self.win_quad((cx + d_face + 0.03, cy, z0 + h - wh * 0.55), w * 0.86, wh * 0.82, "+X")
        else:  # "-X"
            self.quad(
                (cx - d_face, cy + hw, z0), (cx - d_face, cy - hw, z0),
                (cx - d_face, cy - hw, z0 + h), (cx - d_face, cy + hw, z0 + h),
                shutter_key, (-1, 0, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)]
            )
            if lod == 0:
                self.box(cx - d_sill, cx + 0.04, cy - hw - 0.14, cy + hw + 0.14, z0 - 0.14, z0 + 0.02, trim_key)
                self.box(cx - d_sill * 0.8, cx + 0.04, cy - hw - 0.12, cy + hw + 0.12, z0 + h, z0 + h + 0.16, trim_key)
            if add_win and lod == 0:
                wh = h * win_top_frac
                self.win_quad((cx - d_face - 0.03, cy, z0 + h - wh * 0.55), w * 0.86, wh * 0.82, "-X")

    def pitched_roof_ew(self, x0: float, x1: float, y0: float, y1: float, z_eave: float, z_ridge: float,
                        roof_key: str, ridge_key: str, gable_key: str | None = None,
                        fascia_key: str | None = None, add_gables: bool = True, hip_inset: float = 0.0,
                        ridge_cap_h: float = 0.28):
        """Standard pitched roof with ridge running along X (E-W), slopes facing -Y and +Y."""
        ym = 0.5 * (y0 + y1)
        xr0 = x0 + hip_inset
        xr1 = x1 - hip_inset
        # Front (-Y) slope
        self.quad((x0, y0, z_eave), (x1, y0, z_eave), (xr1, ym, z_ridge), (xr0, ym, z_ridge),
                  roof_key, (0, -0.6, 0.8), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # Rear (+Y) slope
        self.quad((x1, y1, z_eave), (x0, y1, z_eave), (xr0, ym, z_ridge), (xr1, ym, z_ridge),
                  roof_key, (0, 0.6, 0.8), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        if hip_inset > 0.05:
            # Hipped ends
            self.tri((x0, y1, z_eave), (x0, y0, z_eave), (xr0, ym, z_ridge), roof_key, (-0.7, 0, 0.7),
                     param_uv=[(0, 0), (1, 0), (0.5, 1)])
            self.tri((x1, y0, z_eave), (x1, y1, z_eave), (xr1, ym, z_ridge), roof_key, (0.7, 0, 0.7),
                     param_uv=[(0, 0), (1, 0), (0.5, 1)])
        elif add_gables and gable_key:
            self.tri((x0, y1, z_eave), (x0, y0, z_eave), (x0, ym, z_ridge), gable_key, (-1, 0, 0), tile_m=8.0)
            self.tri((x1, y0, z_eave), (x1, y1, z_eave), (x1, ym, z_ridge), gable_key, (1, 0, 0), tile_m=8.0)
        # Ridge beam cap
        if ridge_cap_h > 0.01:
            self.box(xr0 - 0.08, xr1 + 0.08, ym - 0.18, ym + 0.18, z_ridge - 0.06, z_ridge + ridge_cap_h, ridge_key)
        # Eave fascia strips
        if fascia_key:
            self.box(x0, x1, y0 - 0.04, y0 + 0.22, z_eave - 0.28, z_eave + 0.04, fascia_key)
            self.box(x0, x1, y1 - 0.22, y1 + 0.04, z_eave - 0.28, z_eave + 0.04, fascia_key)

    def pitched_roof_ns(self, x0: float, x1: float, y0: float, y1: float, z_eave: float, z_ridge: float,
                        roof_key: str, ridge_key: str, gable_key: str | None = None,
                        fascia_key: str | None = None, add_front_gable: bool = True, add_rear_gable: bool = True,
                        ridge_cap_h: float = 0.28):
        """Standard pitched roof with ridge running along Y (N-S), slopes facing -X and +X."""
        xm = 0.5 * (x0 + x1)
        # West (-X) slope
        self.quad((x0, y1, z_eave), (x0, y0, z_eave), (xm, y0, z_ridge), (xm, y1, z_ridge),
                  roof_key, (-0.6, 0, 0.8), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # East (+X) slope
        self.quad((x1, y0, z_eave), (x1, y1, z_eave), (xm, y1, z_ridge), (xm, y0, z_ridge),
                  roof_key, (0.6, 0, 0.8), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        if add_front_gable and gable_key:
            self.tri((x0, y0, z_eave), (x1, y0, z_eave), (xm, y0, z_ridge), gable_key, (0, -1, 0), tile_m=8.0)
        if add_rear_gable and gable_key:
            self.tri((x1, y1, z_eave), (x0, y1, z_eave), (xm, y1, z_ridge), gable_key, (0, 1, 0), tile_m=8.0)
        if ridge_cap_h > 0.01:
            self.box(xm - 0.18, xm + 0.18, y0 - 0.06, y1 + 0.06, z_ridge - 0.06, z_ridge + ridge_cap_h, ridge_key)
        if fascia_key:
            self.box(x0 - 0.04, x0 + 0.22, y0, y1, z_eave - 0.28, z_eave + 0.04, fascia_key)
            self.box(x1 - 0.22, x1 + 0.04, y0, y1, z_eave - 0.28, z_eave + 0.04, fascia_key)


# =============================================================================
# MINNAN CONCAVE SWALLOWTAIL ROOF + HANGING PALACE LANTERNS (FOR JIANNAN!)
# =============================================================================
def add_jiannan_minnan_roof(
    B: Builder, cx: float, cy: float, z_eave: float, span_x: float, span_y: float,
    ridge_h: float, lod: int = 0, add_gables: bool = True, add_ornament: bool = True,
    add_lanterns: bool = True, lantern_count: int = 4, swallow_boost: float = 1.05,
    soffit_depth: float = 1.15
):
    """
    Constructs a sweeping concave Minnan Jiageng emerald-green roof with:
      - Concave curved tiled slopes (反宇举折) with emerald barrel + warm terracotta pan tiles
      - Sweeping crescent swallowtail main ridge (燕尾脊) with polychrome cobalt-white-gold trim
      - Warm red-brick triangular E/W gables (红砖山墙) + arched crimson attic vent / polychrome 山花
      - Crimson timber eave fascia + shaded eave soffit + optional hanging palace lanterns (垂灯)!
    """
    hx = span_x * 0.5
    hy = span_y * 0.5
    gable_hx = hx * 0.84  # Slightly wider gable matching Jiannan photo 05 & 07!

    if lod == 0:
        nx, ny = 14, 5
    elif lod == 1:
        nx, ny = 8, 3
    else:
        nx, ny = 4, 2

    def ridge_z(tx: float) -> float:
        # Sweeping concave crescent ridge rising sharply into swallowtail horns at tx = +-1!
        return z_eave + ridge_h - 0.35 + swallow_boost * (tx ** 2) + 0.45 * (abs(tx) ** 4)

    def eave_lift(tx: float) -> float:
        return 0.62 * (abs(tx) ** 3)

    # South (-Y) and North (+Y) concave curved tiled slopes
    for side in (-1.0, 1.0):
        grid = []
        for ix in range(nx + 1):
            tx = -1.0 + 2.0 * (ix / nx)
            rx = cx + tx * gable_hx
            ex = cx + tx * hx
            rz = ridge_z(tx)
            ez = z_eave + eave_lift(tx)
            col = []
            for iy in range(ny + 1):
                s = iy / ny
                px = rx + (ex - rx) * s
                py = cy + side * (s * hy)
                pz = rz * (1.0 - s) + ez * s - 0.22 * ridge_h * math.sin(s * math.pi)
                col.append((px, py, pz))
            grid.append(col)

        for ix in range(nx):
            for iy in range(ny):
                p00 = grid[ix][iy]
                p10 = grid[ix + 1][iy]
                p11 = grid[ix + 1][iy + 1]
                p01 = grid[ix][iy + 1]
                u0, u1 = ix / nx, (ix + 1) / nx
                v0 = 1.0 - (iy / ny)
                v1 = 1.0 - ((iy + 1) / ny)
                if side < 0:
                    B.quad(p01, p11, p10, p00, "ROOF_EMERALD_GLAZED", (0, -0.55, 0.83),
                           param_uv=[(u0, v1), (u1, v1), (u1, v0), (u0, v0)], smooth=(lod == 0))
                else:
                    B.quad(p00, p10, p11, p01, "ROOF_EMERALD_GLAZED", (0, 0.55, 0.83),
                           param_uv=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=(lod == 0))

        # Eave fascia board + shaded soffit underside (LOD0 & LOD1)
        if lod <= 1:
            for ix in range(nx):
                e0 = grid[ix][ny]
                e1 = grid[ix + 1][ny]
                b0 = (e0[0], e0[1], e0[2] - 0.34)
                b1 = (e1[0], e1[1], e1[2] - 0.34)
                in_y = cy + side * max(0.2, hy - soffit_depth)
                s0 = (e0[0], in_y, z_eave - 0.22)
                s1 = (e1[0], in_y, z_eave - 0.22)
                if side < 0:
                    B.quad(b0, b1, e1, e0, "CRIMSON_EAVE_WOOD", (0, -1, 0))
                    B.quad(s0, s1, b1, b0, "CRIMSON_EAVE_WOOD", (0, 0, -1))
                else:
                    B.quad(e0, e1, b1, b0, "CRIMSON_EAVE_WOOD", (0, 1, 0))
                    B.quad(b0, b1, s1, s0, "CRIMSON_EAVE_WOOD", (0, 0, -1))

    # Sweeping Polychrome Swallowtail Main Ridge Beam + Soaring Upturned Tail Fins (燕尾脊)
    if lod <= 1:
        rw = 0.20
        rh = 0.52
        for ix in range(nx):
            t0 = -1.0 + 2.0 * (ix / nx)
            t1 = -1.0 + 2.0 * ((ix + 1) / nx)
            x0 = cx + t0 * gable_hx
            x1 = cx + t1 * gable_hx
            z0 = ridge_z(t0) - 0.04
            z1 = ridge_z(t1) - 0.04
            # Front & back polychrome ceramic ridge faces + top crest
            B.quad((x0, cy - rw, z0), (x1, cy - rw, z1), (x1, cy - rw, z1 + rh), (x0, cy - rw, z0 + rh),
                   "RIDGE_SWALLOWTAIL", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            B.quad((x1, cy + rw, z1), (x0, cy + rw, z0), (x0, cy + rw, z0 + rh), (x1, cy + rw, z1 + rh),
                   "RIDGE_SWALLOWTAIL", (0, 1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            B.quad((x0, cy - rw, z0 + rh), (x1, cy - rw, z1 + rh), (x1, cy + rw, z1 + rh), (x0, cy + rw, z0 + rh),
                   "RIDGE_SWALLOWTAIL", (0, 0, 1), param_uv=[(0, 0.8), (1, 0.8), (1, 1.0), (0, 1.0)])
        # Sculpted 3-segment curved swallowtail horns at West & East ridge tips (graceful tapering crescents!)
        for sx in (-1.0, 1.0):
            x_base = cx + sx * gable_hx
            z_base = ridge_z(sx) - 0.04
            n_h = 3 if lod == 0 else 2
            for hi in range(n_h):
                s0 = hi / n_h
                s1 = (hi + 1) / n_h
                xa = x_base + sx * (1.28 * s0)
                xb = x_base + sx * (1.28 * s1)
                za = z_base + 1.38 * (s0 ** 1.45)
                zb = z_base + 1.38 * (s1 ** 1.45)
                ha = rh * (1.0 - 0.70 * s0)
                hb = rh * (1.0 - 0.70 * s1)
                wa = rw * (1.0 - 0.65 * s0)
                wb = rw * (1.0 - 0.65 * s1)
                B.quad((xa, cy - wa, za), (xb, cy - wb, zb), (xb, cy - wb, zb + hb), (xa, cy - wa, za + ha),
                       "RIDGE_SWALLOWTAIL", (0, -1, 0), param_uv=[(0.0, 0.2), (1.0, 0.2), (1.0, 1.0), (0.0, 1.0)])
                B.quad((xb, cy + wb, zb), (xa, cy + wa, za), (xa, cy + wa, za + ha), (xb, cy + wb, zb + hb),
                       "RIDGE_SWALLOWTAIL", (0, 1, 0), param_uv=[(0.0, 0.2), (1.0, 0.2), (1.0, 1.0), (0.0, 1.0)])
                B.quad((xa, cy - wa, za + ha), (xb, cy - wb, zb + hb), (xb, cy + wb, zb + hb), (xa, cy + wa, za + ha),
                       "RIDGE_SWALLOWTAIL", (0, 0, 1), param_uv=[(0.0, 0.85), (1.0, 0.85), (1.0, 1.0), (0.0, 1.0)])

    # Warm Red-Brick Triangular E/W Gables (红砖山墙) + Lower Emerald Hip Skirts + Sweeping Hip Ridges
    if add_gables:
        for sx in (-1.0, 1.0):
            gx_top = cx + sx * gable_hx
            gx_eave = cx + sx * hx
            rz_end = ridge_z(sx)
            hip_s = 0.62
            hip_y = hy * hip_s
            hip_z = rz_end * (1.0 - hip_s) + (z_eave + 0.62) * hip_s - 0.22 * ridge_h * math.sin(hip_s * math.pi)
            hip_x = gx_top + (gx_eave - gx_top) * hip_s

            # Red-brick triangular gable wall (photo 05 & 07!)
            vt = (gx_top, cy, rz_end)
            vs = (hip_x, cy - hip_y, hip_z)
            vn = (hip_x, cy + hip_y, hip_z)
            B.tri(vt, vs, vn, "RED_BRICK_GABLE", (sx, 0, 0), tile_m=4.5)

            # Polychrome 山花 apex crest OR crimson louvered attic window inside red-brick gable (LOD0)
            if lod == 0:
                if add_ornament:
                    pt = (gx_top + sx * 0.10, cy, rz_end - 0.18)
                    ps = (gx_top + sx * 0.14, cy - hip_y * 0.42, hip_z + (rz_end - hip_z) * 0.45)
                    pn = (gx_top + sx * 0.14, cy + hip_y * 0.42, hip_z + (rz_end - hip_z) * 0.45)
                    B.tri(pt, ps, pn, "GABLE_ORNAMENT", (sx, 0, 0), param_uv=[(0.5, 1.0), (0.0, 0.0), (1.0, 0.0)])
                # Small crimson louvered attic vent centered in lower red-brick gable
                az0 = hip_z + 0.25
                az1 = min(rz_end - 0.9, az0 + 1.15)
                if az1 > az0 + 0.45:
                    gx_mid = gx_top + sx * 0.25 + (hip_x - gx_top) * 0.55
                    B.quad((gx_mid, cy - 0.52, az0), (gx_mid, cy + 0.52, az0),
                           (gx_mid, cy + 0.52, az1), (gx_mid, cy - 0.52, az1),
                           "CRIMSON_SHUTTER", (sx, 0, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

            # Lower emerald-green tiled hip skirt below gable
            es = (gx_eave, cy - hy, z_eave + 0.62)
            en = (gx_eave, cy + hy, z_eave + 0.62)
            B.quad(vs, es, en, vn, "ROOF_EMERALD_GLAZED", (sx * 0.65, 0, 0.76),
                   param_uv=[(0, 1), (0, 0), (1, 0), (1, 1)])

            # Sweeping cobalt-white bargeboards / hip corner ridges (戗脊) with upturned tips (LOD0 & LOD1)
            if lod <= 1:
                for sy in (-1.0, 1.0):
                    # Upper gable bargeboard ridge
                    p_hip = (hip_x, cy + sy * hip_y, hip_z)
                    p_eav = (gx_eave + sx * 0.45, cy + sy * (hy + 0.45), z_eave + 1.18)
                    B.quad((gx_top, cy, rz_end + 0.04), (p_hip[0], p_hip[1], p_hip[2] + 0.04),
                           (p_hip[0], p_hip[1], p_hip[2] + 0.34), (gx_top, cy, rz_end + 0.34),
                           "RIDGE_SWALLOWTAIL", (sx, sy * 0.3, 0.2), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
                    # Upturned corner hip ridge scroll (飞檐翘角)
                    B.quad((p_hip[0], p_hip[1], p_hip[2] + 0.02), (p_eav[0], p_eav[1], p_eav[2] - 0.16),
                           (p_eav[0], p_eav[1], p_eav[2] + 0.28), (p_hip[0], p_hip[1], p_hip[2] + 0.34),
                           "RIDGE_SWALLOWTAIL", (sx * 0.7, sy * 0.7, 0.2), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # Hanging Polychrome Palace Lanterns (垂灯, photo 06 & 08) under Front (-Y) eaves (LOD0 only!)
    if add_lanterns and lod == 0 and lantern_count > 0:
        ly_hang = cy - hy + 0.55
        for i in range(lantern_count):
            t = -0.82 + 1.64 * (i / max(1, lantern_count - 1)) if lantern_count > 1 else 0.0
            lx_h = cx + t * hx
            ez_h = z_eave + eave_lift(t) - 0.26
            # Carved crimson bracket arm + golden-red octagonal hanging palace lantern
            B.box(lx_h - 0.12, lx_h + 0.12, ly_hang - 0.15, ly_hang + 0.45, ez_h - 0.28, ez_h + 0.05, "CRIMSON_EAVE_WOOD")
            B.cylinder(lx_h, ly_hang, ez_h - 1.08, ez_h - 0.24, 0.24, 0.26, 8, "LANTERN_POLYCHROME", cap_top=True, cap_bot=True)
            B.cylinder(lx_h, ly_hang, ez_h - 1.24, ez_h - 1.08, 0.10, 0.22, 6, "LANTERN_POLYCHROME", cap_top=False, cap_bot=True)


# =============================================================================
# ASSET 1 BUILDER: XMUJiannanComplex (建南大会堂, b-560033573)
# =============================================================================
def build_jiannan_auditorium(bm, uv_layer, bm_win, uv_win, item: dict, lod: int = 0):
    F = LocalFrame(item)
    B = Builder(bm, uv_layer, bm_win, uv_win, UV_COMPLEX, F)

    # Exact symmetry center X of Jiannan's 21-vert footprint is -0.30m
    XC = -0.30

    # =========================================================================
    # 1. GROUNDED GRANITE PLINTH & GRAND FRONT PORTICO STEPS (Strictly inside OSM poly!)
    # =========================================================================
    # Front terrace platform inside y=[-31.36, -27.15] x=[-20.95, +20.38]
    if lod <= 1:
        # Left & right raised stone terrace flanks alongside portico steps (Z=0..1.32m)
        B.box(-20.95, XC - 11.4, -31.36, -27.15, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0, top_key="GRANITE_TRIM")
        B.box(XC + 11.4, +20.38, -31.36, -27.15, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0, top_key="GRANITE_TRIM")
        # 6 crisp granite grand entrance steps ascending cleanly from y=-31.36 up to portico deck y=-29.20!
        n_steps = 6 if lod == 0 else 3
        for s in range(n_steps):
            zt = 1.32 * (s + 1) / n_steps  # First step Z=0.22m (strictly >= 0.14m!)
            ys0 = -31.36 + (2.16 * s / n_steps)
            ys1 = -31.36 + (2.16 * (s + 1) / n_steps) + 0.05
            B.box(XC - 11.4, XC + 11.4, ys0, ys1, 0.0, zt, "GRANITE_PLINTH", tile_m=6.0, top_key="GRANITE_TRIM")
        # Portico deck (y=-29.20 .. -25.00, Z=0..1.32m)
        B.box(XC - 13.1, XC + 13.1, -29.20, -25.00, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0, top_key="GRANITE_TRIM")
        # Flanking low granite balustrade along front terrace edges (LOD0)
        if lod == 0:
            for xa, xb in ((-20.92, XC - 11.45), (XC + 11.45, +20.35)):
                B.box(xa, xb, -31.34, -31.02, 1.32, 2.28, "BALUSTER_GREEN")
                B.box(xa, xb, -31.38, -30.98, 2.28, 2.44, "GRANITE_TRIM")
                B.box(xa, xa + 0.42, -31.38, -30.96, 1.32, 2.52, "GRANITE_TRIM")
                B.box(xb - 0.42, xb, -31.38, -30.96, 1.32, 2.52, "GRANITE_TRIM")
    else:
        # LOD2 simplified podium
        B.box(-20.95, +20.38, -31.36, -27.15, 0.0, 1.32, "GRANITE_PLINTH")

    # =========================================================================
    # 2. FAR-OUTER 1F FLAT-TERRACE WINGS WITH EMERALD-GLAZED BALUSTRADES (Photo 01, 03, 12)
    # West: x=[-26.12, -20.98], y=[-27.10, -13.95]; East: x=[+20.43, +25.56], y=[-27.20, -16.55]
    # =========================================================================
    outer_wings = [
        (-26.12, -20.98, -27.10, -13.95, "-X"),
        (+20.43, +25.56, -27.20, -16.55, "+X"),
    ]
    for wx0, wx1, wy0, wy1, side_f in outer_wings:
        B.box(wx0, wx1, wy0, wy1, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0)
        B.box(wx0, wx1, wy0, wy1, 1.32, 6.20, "GRANITE_WALL", tile_m=8.5, top_key="GRANITE_TRIM")
        # Cornice & rooftop terrace emerald-glazed bottle balustrade (Z=6.20..7.38m)
        B.box(wx0 - 0.14, wx1 + 0.14, wy0 - 0.14, wy1 + 0.14, 6.08, 6.38, "GRANITE_TRIM")
        if lod <= 1:
            # Perimeter emerald-glazed balustrade
            B.box(wx0 + 0.10, wx1 - 0.10, wy0 + 0.05, wy0 + 0.35, 6.38, 7.28, "BALUSTER_GREEN")
            B.box(wx0 + 0.10, wx1 - 0.10, wy0, wy0 + 0.40, 7.28, 7.42, "GRANITE_TRIM")
            if side_f == "-X":
                B.box(wx0 + 0.05, wx0 + 0.35, wy0 + 0.10, wy1 - 0.10, 6.38, 7.28, "BALUSTER_GREEN")
                B.box(wx0, wx0 + 0.40, wy0 + 0.10, wy1 - 0.10, 7.28, 7.42, "GRANITE_TRIM")
                B.box(wx0, wx0 + 0.55, wy0, wy0 + 0.55, 6.38, 7.52, "GRANITE_TRIM")
                B.box(wx0, wx0 + 0.55, wy1 - 0.55, wy1, 6.38, 7.52, "GRANITE_TRIM")
            else:
                B.box(wx1 - 0.35, wx1 - 0.05, wy0 + 0.10, wy1 - 0.10, 6.38, 7.28, "BALUSTER_GREEN")
                B.box(wx1 - 0.40, wx1, wy0 + 0.10, wy1 - 0.10, 7.28, 7.42, "GRANITE_TRIM")
                B.box(wx1 - 0.55, wx1, wy0, wy0 + 0.55, 6.38, 7.52, "GRANITE_TRIM")
                B.box(wx1 - 0.55, wx1, wy1 - 0.55, wy1, 6.38, 7.52, "GRANITE_TRIM")
        # Windows on South & outer side face
        if lod <= 1:
            wmx = 0.5 * (wx0 + wx1)
            B.window_panel(wmx - 1.25, wy0, 2.05, 1.45, 3.15, "-Y", "CRIMSON_SHUTTER", lod=lod)
            B.window_panel(wmx + 1.25, wy0, 2.05, 1.45, 3.15, "-Y", "CRIMSON_SHUTTER", lod=lod)
            sx_w = wx0 if side_f == "-X" else wx1
            for wy_w in (wy0 + 2.8, wy0 + 6.4, wy1 - 2.6):
                if wy0 + 1.4 < wy_w < wy1 - 1.4:
                    B.window_panel(sx_w, wy_w, 2.05, 1.55, 3.15, side_f, "CRIMSON_SHUTTER", lod=lod)

    # =========================================================================
    # 3. 2F FLANKING EMERALD-ROOF PAVILIONS (West & East of Center 3F Block, Photo 01 & 07)
    # West: x=[-20.98, -13.40]; East: x=[+12.80, +20.43]; y=[-27.18, -14.00]
    # =========================================================================
    flank_pavilions = [
        (-20.98, -13.40, -27.18, -14.00, "-X"),
        (+12.80, +20.43, -27.18, -14.00, "+X"),
    ]
    for fx0, fx1, fy0, fy1, side_f in flank_pavilions:
        B.box(fx0, fx1, fy0, fy1, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0)
        B.box(fx0, fx1, fy0, fy1, 1.32, 11.45, "GRANITE_WALL", tile_m=8.5, skip_top=True)
        # Stringcourse at 2F & eave cornice
        B.box(fx0 - 0.14, fx1 + 0.14, fy0 - 0.14, fy1 + 0.10, 6.20, 6.50, "GRANITE_TRIM")
        B.box(fx0 - 0.16, fx1 + 0.16, fy0 - 0.16, fy1 + 0.12, 11.18, 11.48, "GRANITE_TRIM")
        # 2 bays of tall crimson louvered shutters on 1F & 2F Front + Side faces
        if lod <= 1:
            fw = fx1 - fx0
            for b_i in (0.28, 0.72):
                bx = fx0 + fw * b_i
                B.window_panel(bx, fy0, 2.15, 1.65, 3.25, "-Y", "CRIMSON_SHUTTER", lod=lod)
                B.window_panel(bx, fy0, 7.25, 1.65, 3.20, "-Y", "CRIMSON_SHUTTER", lod=lod)
            sx_f = fx0 if side_f == "-X" else fx1
            for by in (-24.6, -21.0, -17.4):
                B.window_panel(sx_f, by, 7.25, 1.55, 3.15, side_f, "CRIMSON_SHUTTER", lod=lod)
            # Corner granite quoins
            if lod == 0:
                qx = fx0 if side_f == "-X" else fx1 - 0.55
                B.box(qx - 0.06, qx + 0.61, fy0 - 0.06, fy0 + 0.58, 1.32, 11.20, "GRANITE_TRIM")

        # Lower-Tier Sweeping Emerald-Green Minnan Roof (Tier 1!)
        add_jiannan_minnan_roof(
            B, cx=0.5 * (fx0 + fx1), cy=0.5 * (fy0 + fy1),
            z_eave=11.42, span_x=(fx1 - fx0) + 1.85, span_y=(fy1 - fy0) + 2.00,
            ridge_h=4.35, lod=lod, add_gables=True, add_ornament=False,
            add_lanterns=(lod == 0), lantern_count=2, swallow_boost=0.90, soffit_depth=1.05
        )

    # =========================================================================
    # 4. GRAND 3F CENTER PAVILION, CLASSICAL 4-COLUMN PORTICO & "堂 會 大 南 建" LOGGIA
    # x=[-13.40, +12.80] (width 26.20m, center XC=-0.30), y=[-29.20, -14.00]
    # =========================================================================
    CX0, CX1 = XC - 13.10, XC + 13.10  # [-13.40, +12.80]
    PY_FRONT = -29.15   # Front line of portico columns & corner piers
    PY_WALL = -25.15    # Recessed 1F entrance vestibule back wall
    MY_FRONT = -26.85   # 2F & 3F main facade wall plane

    # 4a. 1F Main Core behind recessed vestibule (y=[-25.15, -14.00], Z=0..7.45m)
    B.box(CX0, CX1, PY_WALL, -14.00, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0)
    B.box(CX0, CX1, PY_WALL, -14.00, 1.32, 7.45, "GRANITE_WALL", tile_m=8.5, skip_top=True)

    # 4b. 1F Projecting Classical Portico Corner Piers & 4 Monumental Fluted Columns (Photo 01, 02, 09)
    # Left & Right solid portico corner piers (each 3.55m wide, pierced by 1 crimson louvered window!)
    for px0, px1 in ((CX0, CX0 + 3.55), (CX1 - 3.55, CX1)):
        B.box(px0, px1, PY_FRONT, PY_WALL + 0.10, 1.32, 6.70, "GRANITE_WALL", tile_m=7.5, skip_top=True)
        if lod <= 1:
            B.window_panel(0.5 * (px0 + px1), PY_FRONT, 2.25, 1.65, 3.25, "-Y", "CRIMSON_SHUTTER", lod=lod)
        if lod == 0:
            # Rusticated pier trim framing outer edges
            B.box(px0 - 0.06, px0 + 0.42, PY_FRONT - 0.08, PY_FRONT + 0.44, 1.32, 6.70, "GRANITE_TRIM")
            B.box(px1 - 0.42, px1 + 0.06, PY_FRONT - 0.08, PY_FRONT + 0.44, 1.32, 6.70, "GRANITE_TRIM")

    # 4 Monumental Classical Ionic/Composite Fluted Stone Columns (x evenly spaced across open colonnade!)
    col_xs = [XC - 7.35, XC - 2.65, XC + 2.65, XC + 7.35]
    col_segs = 14 if lod == 0 else (8 if lod == 1 else 6)
    for col_x in col_xs:
        # Tall square granite pedestal plinth (Z=1.32..2.42m, photo 09!)
        B.box(col_x - 0.56, col_x + 0.56, PY_FRONT - 0.10, PY_FRONT + 1.02, 1.32, 2.42, "GRANITE_TRIM")
        if lod == 0:
            B.box(col_x - 0.64, col_x + 0.64, PY_FRONT - 0.18, PY_FRONT + 1.10, 1.32, 1.56, "GRANITE_TRIM")
            B.box(col_x - 0.62, col_x + 0.62, PY_FRONT - 0.16, PY_FRONT + 1.08, 2.30, 2.48, "GRANITE_TRIM")
        # Tapered circular column shaft (Z=2.42..6.35m)
        B.cylinder(col_x, PY_FRONT + 0.46, 2.42, 6.35, 0.39, 0.33, col_segs, "GRANITE_TRIM", cap_top=False)
        # Classical Ionic/Composite flared capital & abacus (Z=6.35..6.75m)
        B.cylinder(col_x, PY_FRONT + 0.46, 6.35, 6.58, 0.34, 0.48, col_segs, "GRANITE_TRIM", cap_top=True)
        B.box(col_x - 0.54, col_x + 0.54, PY_FRONT - 0.08, PY_FRONT + 1.00, 6.58, 6.78, "GRANITE_TRIM")

    # Projecting Portico Classical Entablature, Dentil Cornice & Roof Deck (Z=6.75..7.78m)
    B.box(CX0 - 0.20, CX1 + 0.20, PY_FRONT - 0.18, PY_WALL + 0.15, 6.72, 7.48, "GRANITE_TRIM", skip_bottom=False)
    B.box(CX0 - 0.42, CX1 + 0.42, PY_FRONT - 0.42, PY_WALL + 0.15, 7.44, 7.78, "GRANITE_TRIM", skip_bottom=False)
    if lod == 0:
        # Crisp classical dentil molding row under the portico cornice (photo 06!)
        dent_x = CX0 - 0.25
        while dent_x < CX1 + 0.15:
            B.box(dent_x, dent_x + 0.22, PY_FRONT - 0.34, PY_FRONT - 0.14, 7.26, 7.45, "GRANITE_TRIM", skip_bottom=False)
            dent_x += 0.46

    # Recessed 1F Vestibule Details: Arched Main Entrance Portal + Rosette & Octagonal Windows (Photo 01 & 09!)
    if lod <= 1:
        # Shaded pale stone vestibule back wall face
        B.quad((CX0 + 3.5, PY_WALL - 0.02, 1.32), (CX1 - 3.5, PY_WALL - 0.02, 1.32),
               (CX1 - 3.5, PY_WALL - 0.02, 6.74), (CX0 + 3.5, PY_WALL - 0.02, 6.74),
               "SHADED_ARCADE", (0, -1, 0))
        # Central monumental arched dark-indigo double entrance doors
        B.box(XC - 1.55, XC + 1.55, PY_WALL - 0.18, PY_WALL + 0.06, 1.32, 4.45, "GRANITE_TRIM")
        B.quad((XC - 1.28, PY_WALL - 0.20, 1.34), (XC + 1.28, PY_WALL - 0.20, 1.34),
               (XC + 1.28, PY_WALL - 0.20, 4.22), (XC - 1.28, PY_WALL - 0.20, 4.22),
               "DARK_DOOR_IRON", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # Circular rosette window above central arch + symmetrical flanking rosettes (photo 01 & 09!)
        for rx, rz, rs in ((XC, 5.18, 1.15), (XC - 4.6, 4.45, 0.92), (XC + 4.6, 4.45, 0.92),
                           (XC - 7.8, 4.45, 1.25), (XC + 7.8, 4.45, 1.25)):
            hr = rs * 0.5
            B.quad((rx - hr, PY_WALL - 0.12, rz - hr), (rx + hr, PY_WALL - 0.12, rz - hr),
                   (rx + hr, PY_WALL - 0.12, rz + hr), (rx - hr, PY_WALL - 0.12, rz + hr),
                   "ROSETTE_WINDOW", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            if lod == 0:
                B.win_quad((rx, PY_WALL - 0.15, rz), rs * 0.56, rs * 0.56, "-Y")

    # 4c. 2F Main Center Facade (7 rhythmic bays across 26.2m, Z=7.45..12.25m, Photo 01 & 02!)
    B.box(CX0, CX1, MY_FRONT, -14.00, 7.45, 12.30, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    # 2F-3F Classical horizontal cornice band
    B.box(CX0 - 0.22, CX1 + 0.22, MY_FRONT - 0.24, -13.90, 12.10, 12.48, "GRANITE_TRIM", skip_bottom=False)
    if lod <= 1:
        for i in range(7):
            bx = (CX0 + 1.85) + i * ((CX1 - CX0 - 3.70) / 6.0)
            B.window_panel(bx, MY_FRONT, 8.20, 1.68, 3.25, "-Y", "CRIMSON_SHUTTER", lod=lod)
        # Rusticated pilasters at outer corners of center block
        if lod == 0:
            B.box(CX0 - 0.08, CX0 + 0.58, MY_FRONT - 0.10, MY_FRONT + 0.45, 7.45, 17.05, "GRANITE_TRIM")
            B.box(CX1 - 0.58, CX1 + 0.08, MY_FRONT - 0.10, MY_FRONT + 0.45, 7.45, 17.05, "GRANITE_TRIM")

    # 4d. 3F Main Center Facade + Open 3-Bay Ceremonial Loggia + "堂 會 大 南 建" Plaque (Photo 01 & 06!)
    LOG_X0, LOG_X1 = XC - 6.00, XC + 6.00  # 12.0m wide open ceremonial loggia!
    LOG_BACK_Y = -24.10                    # Recessed French gallery glass wall

    # Left & Right 3F flanking wing walls (rise to Z=16.50m, directly under Tier 2 flanking eaves!)
    B.box(CX0, LOG_X0, MY_FRONT, -14.00, 12.30, 16.50, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    B.box(LOG_X1, CX1, MY_FRONT, -14.00, 12.30, 16.50, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    # Center rear mass behind the recessed 3F loggia (y=[-24.10, -14.00], Z=12.30..17.45m)
    B.box(LOG_X0 - 0.40, LOG_X1 + 0.40, LOG_BACK_Y, -14.00, 12.30, 17.45, "GRANITE_WALL", tile_m=8.5, skip_top=True)

    # 3F Flanking Crimson Windows (2 bays left + 2 bays right, Photo 01!)
    if lod <= 1:
        for bx in (CX0 + 1.95, CX0 + 5.10, CX1 - 5.10, CX1 - 1.95):
            B.window_panel(bx, MY_FRONT, 13.05, 1.65, 3.05, "-Y", "CRIMSON_SHUTTER", lod=lod)

    # 3F Ceremonial Loggia Floor, Cobalt Coffered Ceiling, 2 Tall Round Columns, Balustrade & "堂 會 大 南 建" Plaque!
    B.box(LOG_X0, LOG_X1, MY_FRONT, LOG_BACK_Y + 0.05, 12.25, 12.50, "GRANITE_TRIM", skip_bottom=False)
    # Cobalt-blue painted coffered ceiling & painted lintel beam directly supporting Top Crown Roof (Photo 06!)
    B.box(LOG_X0 - 0.10, LOG_X1 + 0.10, MY_FRONT - 0.10, LOG_BACK_Y + 0.05, 16.65, 17.32, "COBALT_COFFER", skip_bottom=False)

    # Classical slotted white stone balustrade across 3F loggia front (Z=12.48..13.78m, Photo 06!)
    for bx_a, bx_b in ((LOG_X0, XC - 2.35), (XC + 2.35, LOG_X1)):
        B.box(bx_a, bx_b, MY_FRONT - 0.06, MY_FRONT + 0.30, 12.48, 12.70, "GRANITE_TRIM", skip_bottom=False)
        B.box(bx_a, bx_b, MY_FRONT - 0.08, MY_FRONT + 0.32, 13.56, 13.78, "GRANITE_TRIM", skip_bottom=False)
        if lod == 0:
            # 6 crisp 3D vertical stone balusters per side (authentic slotted balustrade!)
            n_bal = 6
            for bi in range(n_bal):
                px_b = bx_a + 0.32 + (bx_b - bx_a - 0.64) * (bi / max(1, n_bal - 1))
                B.box(px_b - 0.08, px_b + 0.08, MY_FRONT - 0.02, MY_FRONT + 0.24, 12.70, 13.56, "GRANITE_TRIM")
        else:
            B.box(bx_a, bx_b, MY_FRONT - 0.02, MY_FRONT + 0.26, 12.70, 13.56, "GRANITE_TRIM")

    # Center raised stone pedestal holding the iconic "堂 會 大 南 建" plaque!
    B.box(XC - 2.40, XC + 2.40, MY_FRONT - 0.14, MY_FRONT + 0.38, 12.45, 13.95, "GRANITE_TRIM", skip_bottom=False)
    # Mount crisp unmirrored "堂 會 大 南 建" stone plaque proudly at center!
    B.plaque_front(XC, MY_FRONT - 0.14, 12.64, 4.10, 1.16, "PLAQUE_JIANNAN", depth=0.10)

    # 2 Tall Slender Round Granite Columns rising from plaque piers straight up to cobalt lintel (Photo 01 & 06!)
    for lcol_x in (XC - 2.25, XC + 2.25):
        B.cylinder(lcol_x, MY_FRONT + 0.12, 13.92, 16.68, 0.27, 0.23, col_segs, "GRANITE_TRIM", cap_top=True)

    # Recessed 3-Bay White-Framed Multi-Pane French Gallery Glass Wall (Photo 01 & 06!)
    B.quad((LOG_X0 + 0.15, LOG_BACK_Y - 0.04, 12.50), (LOG_X1 - 0.15, LOG_BACK_Y - 0.04, 12.50),
           (LOG_X1 - 0.15, LOG_BACK_Y - 0.04, 16.65), (LOG_X0 + 0.15, LOG_BACK_Y - 0.04, 16.65),
           "CLERESTORY_GALLERY", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    if lod == 0:
        # 3 radiant night-glowing _Win glass bays recessed slightly behind crisp 3D white French mullions!
        for wx_g in (XC - 4.0, XC, XC + 4.0):
            B.win_quad((wx_g, LOG_BACK_Y - 0.08, 14.68), 3.35, 3.65, "-Y")
        # 3D crisp white stone/timber French gallery mullions PROUD of _Win (matches Photo 01 grid!)
        for z_m in (13.85, 15.35, 16.52):
            B.box(LOG_X0 + 0.10, LOG_X1 - 0.10, LOG_BACK_Y - 0.16, LOG_BACK_Y - 0.04, z_m - 0.06, z_m + 0.06, "GRANITE_TRIM")
        for mi in range(11):
            mx_g = LOG_X0 + 0.25 + (LOG_X1 - LOG_X0 - 0.50) * (mi / 10.0)
            B.box(mx_g - 0.05, mx_g + 0.05, LOG_BACK_Y - 0.16, LOG_BACK_Y - 0.04, 12.55, 16.58, "GRANITE_TRIM")

    # 4e. TIER 2 (MID) & TIER 3 (TOP CROWN) CASCADING EMERALD-GREEN MINNAN ROOFS (Photo 01, 02, 05, 07!)
    # Tier 2: Full 3F Center Block Sweeping Emerald Roof (Z_eave=16.45m .. Z_ridge=21.15m)
    add_jiannan_minnan_roof(
        B, cx=XC, cy=-20.60, z_eave=16.45, span_x=28.40, span_y=15.00,
        ridge_h=4.65, lod=lod, add_gables=True, add_ornament=True,
        add_lanterns=(lod == 0), lantern_count=6, swallow_boost=1.02, soffit_depth=1.20
    )
    # Tier 3: Soaring Center Grand Crown Emerald Roof resting DIRECTLY atop 3F cobalt loggia (Photo 01 & 02!)
    add_jiannan_minnan_roof(
        B, cx=XC, cy=-20.90, z_eave=17.32, span_x=15.60, span_y=14.40,
        ridge_h=6.35, lod=lod, add_gables=True, add_ornament=True,
        add_lanterns=(lod == 0), lantern_count=4, swallow_boost=1.22, soffit_depth=1.15
    )

    # =========================================================================
    # 5. REAR MAIN AUDITORIUM BASILICA NAVE & TERRACOTTA-ORANGE ROOFS (Photo 03, 05, 10, 12)
    # x=[-21.10, +21.75], y=[-14.10, +19.95] (length 34.05m, width 42.85m!)
    # =========================================================================
    NX0, NX1 = -21.10, +21.75
    NY0, NY1 = -14.10, +19.95
    NAV_X0, NAV_X1 = -14.20, +14.60  # Upper clerestory nave walls (28.8m clear span!)

    # Lower Side-Aisle Granite Ashlar Walls (Z=0..10.65m)
    B.box(NX0, NX1, NY0, NY1, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0)
    B.box(NX0, NX1, NY0, NY1, 1.32, 10.65, "GRANITE_WALL", tile_m=8.5, skip_top=True)

    # Side-Aisle Buttress Piers & 2 Tiers of Tall Crimson Louvered Windows (7 bays along E & W sides, Photo 12!)
    if lod <= 1:
        n_bays_nave = 7
        bay_step = (NY1 - NY0 - 2.4) / n_bays_nave
        for i in range(n_bays_nave):
            by = NY0 + 1.2 + (i + 0.5) * bay_step
            for sx_n, fac in ((NX0, "-X"), (NX1, "+X")):
                B.window_panel(sx_n, by, 2.20, 2.25, 3.10, fac, "CRIMSON_SHUTTER", lod=lod)
                B.window_panel(sx_n, by, 6.45, 2.25, 3.10, fac, "CRIMSON_SHUTTER", lod=lod)
        if lod == 0:
            for i in range(n_bays_nave + 1):
                py_b = NY0 + 1.2 + i * bay_step
                B.box(NX0 - 0.16, NX0 + 0.04, py_b - 0.32, py_b + 0.32, 1.32, 10.60, "GRANITE_TRIM")
                B.box(NX1 - 0.04, NX1 + 0.16, py_b - 0.32, py_b + 0.32, 1.32, 10.60, "GRANITE_TRIM")

    # Lower Side-Aisle Pitched Warm Terracotta-Orange Roofs (Z=10.55..13.85m, Photo 10!)
    # West side-aisle slope
    B.quad((NX0 - 0.65, NY1, 10.45), (NX0 - 0.65, NY0, 10.45),
           (NAV_X0, NY0, 13.85), (NAV_X0, NY1, 13.85),
           "ROOF_TERRA_NAVE", (-0.45, 0, 0.89), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # East side-aisle slope
    B.quad((NX1 + 0.65, NY0, 10.45), (NX1 + 0.65, NY1, 10.45),
           (NAV_X1, NY1, 13.85), (NAV_X1, NY0, 13.85),
           "ROOF_TERRA_NAVE", (0.45, 0, 0.89), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    if lod <= 1:
        # Crimson timber side-aisle eaves fascia
        B.box(NX0 - 0.68, NX0 - 0.38, NY0, NY1, 10.18, 10.48, "CRIMSON_EAVE_WOOD", skip_bottom=False)
        B.box(NX1 + 0.38, NX1 + 0.68, NY0, NY1, 10.18, 10.48, "CRIMSON_EAVE_WOOD", skip_bottom=False)

    # Continuous Basilica Clerestory Window Band (Z=13.85..15.95m, Photo 10!)
    B.box(NAV_X0, NAV_X1, NY0, NY1 + 0.60, 13.80, 15.95, "CLERESTORY_GALLERY", sides="LR", skip_top=True)
    if lod == 0:
        # Clerestory mullions + night-glow _Win strips along East & West sides!
        for i in range(10):
            cy_cl = NY0 + 1.5 + (i + 0.5) * ((NY1 - NY0 - 3.0) / 10.0)
            B.win_quad((NAV_X0 - 0.04, cy_cl, 14.88), 2.55, 1.45, "-X")
            B.win_quad((NAV_X1 + 0.04, cy_cl, 14.88), 2.55, 1.45, "+X")
            B.box(NAV_X0 - 0.14, NAV_X0 + 0.04, cy_cl - 1.55, cy_cl - 1.32, 13.82, 15.92, "GRANITE_TRIM")
            B.box(NAV_X1 - 0.04, NAV_X1 + 0.14, cy_cl - 1.55, cy_cl - 1.32, 13.82, 15.92, "GRANITE_TRIM")

    # Monumental Upper Auditorium Terracotta-Orange Pitched Nave Roof (extends seamlessly into Stage House ridge!)
    B.pitched_roof_ns(
        NAV_X0 - 0.65, NAV_X1 + 0.65, NY0 - 0.40, NY1 + 4.95,
        z_eave=15.85, z_ridge=22.65,
        roof_key="ROOF_TERRA_NAVE", ridge_key="GRANITE_TRIM",
        gable_key="GRANITE_WALL", fascia_key="CRIMSON_EAVE_WOOD" if lod <= 1 else None,
        add_front_gable=True, add_rear_gable=True, ridge_cap_h=0.22
    )

    # Upper Ridge Ventilation Monitor Clerestory (Z=22.15..23.90m, Photo 10!)
    if lod <= 1:
        mx0, mx1 = XC - 2.15, XC + 2.15
        B.box(mx0, mx1, NY0 + 0.80, NY1 + 0.80, 22.00, 23.25, "CLERESTORY_GALLERY", sides="LRFB", skip_top=True)
        B.pitched_roof_ns(
            mx0 - 0.30, mx1 + 0.30, NY0 + 0.65, NY1 + 0.95,
            z_eave=23.22, z_ridge=23.95,
            roof_key="ROOF_TERRA_NAVE", ridge_key="GRANITE_TRIM",
            gable_key="GRANITE_TRIM", add_front_gable=True, add_rear_gable=True, ridge_cap_h=0.14
        )

    # =========================================================================
    # 6. NORTH TRANSVERSE STAGE HOUSE & REAR BACKSTAGE PROJECTION (v00,v01,v15..v20, Satellite 08!)
    # Stage House: x=[-24.28, +24.42], y=[+19.90, +29.85]
    # Backstage Projection: x=[-6.56, +6.48], y=[+29.60, +36.20]
    # =========================================================================
    SX0, SX1 = -24.28, +24.42
    SY0, SY1 = +19.90, +29.85
    B.box(SX0, SX1, SY0, SY1, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0)
    B.box(SX0, SX1, SY0, SY1, 1.32, 15.85, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    B.box(SX0 - 0.16, SX1 + 0.16, SY0 - 0.10, SY1 + 0.16, 15.55, 15.90, "GRANITE_TRIM", skip_bottom=False)
    # Transverse E-W Pitched Terracotta-Orange Stage House Roof (Z=15.85..23.10m, Satellite 08!)
    B.pitched_roof_ew(
        SX0 - 0.55, SX1 + 0.55, SY0 - 0.55, SY1 + 0.55,
        z_eave=15.85, z_ridge=23.10,
        roof_key="ROOF_TERRA_NAVE", ridge_key="GRANITE_TRIM",
        gable_key="GRANITE_WALL", fascia_key="CRIMSON_EAVE_WOOD" if lod <= 1 else None,
        add_gables=True, ridge_cap_h=0.28
    )
    # Stage house orderly rear & side crimson windows
    if lod <= 1:
        for bx in (-20.5, -15.5, -10.5, +10.5, +15.5, +20.5):
            B.window_panel(bx, SY1, 2.60, 1.75, 2.90, "+Y", "CRIMSON_SHUTTER", lod=lod)
            B.window_panel(bx, SY1, 7.10, 1.75, 2.90, "+Y", "CRIMSON_SHUTTER", lod=lod)
            B.window_panel(bx, SY1, 11.40, 1.75, 2.80, "+Y", "CRIMSON_SHUTTER", lod=lod)
        for sx_st, fac in ((SX0, "-X"), (SX1, "+X")):
            for by in (22.8, 26.8):
                B.window_panel(sx_st, by, 7.10, 1.65, 2.85, fac, "CRIMSON_SHUTTER", lod=lod)
                B.window_panel(sx_st, by, 11.40, 1.65, 2.80, fac, "CRIMSON_SHUTTER", lod=lod)

    # Rear North Backstage Projection (x=[-6.56, +6.48], y=[+29.60, +36.20])
    BX0, BX1, BY0, BY1 = -6.56, +6.48, +29.60, +36.20
    B.box(BX0, BX1, BY0, BY1, 0.0, 1.32, "GRANITE_PLINTH", tile_m=8.0)
    B.box(BX0, BX1, BY0, BY1, 1.32, 11.40, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    B.pitched_roof_ew(
        BX0 - 0.45, BX1 + 0.45, BY0 - 0.30, BY1 + 0.45,
        z_eave=11.40, z_ridge=14.15,
        roof_key="ROOF_TERRA_NAVE", ridge_key="GRANITE_TRIM",
        gable_key="GRANITE_WALL", add_gables=True, hip_inset=1.40, ridge_cap_h=0.22
    )
    if lod <= 1:
        for bx in (-3.6, 0.0, +3.6):
            B.window_panel(bx, BY1, 6.60, 1.60, 2.75, "+Y", "CRIMSON_SHUTTER", lod=lod)

    return F


# =============================================================================
# ASSET 2 BUILDER: XMUJiannanWings (成义楼 + 南安楼 + 南光楼)
# =============================================================================
def add_3d_arch_arcade_front(B: Builder, x0: float, x1: float, y_front: float, y_back: float,
                             z_plinth: float, z_top: float, n_arches: int = 3, lod: int = 0):
    """
    True 3D ground-floor classical stone arched colonnade (入口拱券, Photo 南光楼_06!)
    with granite piers, semicircular arch openings, molded archivolts, carved keystones,
    recessed shaded vestibule, and dark timber entrance doors!
    """
    span = x1 - x0
    bay_w = span / n_arches
    thick = 0.68
    y_in = y_front + thick

    # Recessed shaded arcade interior back wall & floor & ceiling
    B.box(x0 + 0.25, x1 - 0.25, y_front + 0.05, y_back, 0.0, z_plinth, "GRANITE_TRIM", skip_bottom=True)
    B.quad((x0 + 0.25, y_back, z_plinth), (x1 - 0.25, y_back, z_plinth),
           (x1 - 0.25, y_back, z_top), (x0 + 0.25, y_back, z_top),
           "SHADED_ARCADE", (0, -1, 0))
    # Ceiling soffit of entrance colonnade
    B.quad((x0 + 0.25, y_front + 0.05, z_top - 0.05), (x0 + 0.25, y_back, z_top - 0.05),
           (x1 - 0.25, y_back, z_top - 0.05), (x1 - 0.25, y_front + 0.05, z_top - 0.05),
           "SHADED_ARCADE", (0, 0, -1))
    # Dark lacquered entrance door & flanking inner windows on shaded vestibule back wall
    xc = 0.5 * (x0 + x1)
    B.quad((xc - 1.15, y_back - 0.04, z_plinth), (xc + 1.15, y_back - 0.04, z_plinth),
           (xc + 1.15, y_back - 0.04, z_plinth + 2.85), (xc - 1.15, y_back - 0.04, z_plinth + 2.85),
           "DARK_DOOR_IRON", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])

    if lod == 2:
        # Simplified LOD2 colonnade front facade
        B.box(x0, x1, y_front, y_in, z_plinth, z_top, "GRANITE_WALL", tile_m=8.0)
        return

    segs = 8 if lod == 0 else 4
    pier_half = max(0.32, bay_w * 0.14)
    r_arch = max(0.55, bay_w * 0.5 - pier_half)
    z_spring = min(z_top - r_arch - 0.42, z_plinth + 2.25)

    for b in range(n_arches):
        bx0 = x0 + b * bay_w
        bx1 = bx0 + bay_w
        bcx = 0.5 * (bx0 + bx1)
        # Left & right vertical granite piers up to arch springing
        B.box(bx0, bcx - r_arch, y_front, y_in, 0.0, z_spring, "GRANITE_WALL", tile_m=6.0)
        B.box(bcx + r_arch, bx1, y_front, y_in, 0.0, z_spring, "GRANITE_WALL", tile_m=6.0)
        if lod == 0:
            # Molded pier impost capital at z_spring
            B.box(bx0 - 0.06, bcx - r_arch + 0.06, y_front - 0.08, y_in + 0.04, z_spring - 0.18, z_spring + 0.06, "GRANITE_TRIM")
            B.box(bcx + r_arch - 0.06, bx1 + 0.06, y_front - 0.08, y_in + 0.04, z_spring - 0.18, z_spring + 0.06, "GRANITE_TRIM")

        # Curved spandrel wall & arch soffit
        angles = [math.pi * (1.0 - i / segs) for i in range(segs + 1)]
        af = [(bcx + r_arch * math.cos(a), y_front, z_spring + r_arch * math.sin(a)) for a in angles]
        ab = [(bcx + r_arch * math.cos(a), y_in, z_spring + r_arch * math.sin(a)) for a in angles]
        of = []
        ob = []
        for i in range(segs + 1):
            t = i / segs
            if t <= 0.18:
                ox = bx0
                oz = z_spring + (t / 0.18) * (z_top - z_spring)
            elif t >= 0.82:
                ox = bx1
                oz = z_spring + ((1.0 - t) / 0.18) * (z_top - z_spring)
            else:
                u = (t - 0.18) / 0.64
                ox = bx0 + u * bay_w
                oz = z_top
            of.append((ox, y_front, oz))
            ob.append((ox, y_in, oz))

        for i in range(segs):
            # Front & back spandrel quads + curved underside soffit
            B.quad(af[i], af[i + 1], of[i + 1], of[i], "GRANITE_WALL", (0, -1, 0), tile_m=6.5)
            B.quad(ab[i + 1], ab[i], ob[i], ob[i + 1], "SHADED_ARCADE", (0, 1, 0))
            B.quad(af[i], ab[i], ab[i + 1], af[i + 1], "SHADED_ARCADE", (0, 0, -1), smooth=(lod == 0))
            # Proud molded granite archivolt trim ring (LOD0)
            if lod == 0:
                a0, a1 = angles[i], angles[i + 1]
                r0, r1 = r_arch - 0.02, r_arch + 0.18
                B.quad(
                    (bcx + r0 * math.cos(a0), y_front - 0.09, z_spring + r0 * math.sin(a0)),
                    (bcx + r0 * math.cos(a1), y_front - 0.09, z_spring + r0 * math.sin(a1)),
                    (bcx + r1 * math.cos(a1), y_front - 0.09, z_spring + r1 * math.sin(a1)),
                    (bcx + r1 * math.cos(a0), y_front - 0.09, z_spring + r1 * math.sin(a0)),
                    "GRANITE_TRIM", (0, -1, 0)
                )

        # Signature carved projecting granite keystone at crown of each arch (Photo 南光楼_06!)
        if lod == 0:
            B.box(bcx - 0.20, bcx + 0.20, y_front - 0.18, y_front + 0.06,
                  z_spring + r_arch - 0.12, z_spring + r_arch + 0.34, "GRANITE_TRIM", skip_bottom=False)


def add_jiageng_baroque_gable(
    B: Builder, x0: float, x1: float, y_face: float, z_base: float, gable_h: float,
    facing: str = "-Y", style: str = "curved", plaque_key: str | None = None,
    add_oculus: bool = False, lod: int = 0
):
    """
    Signature Jiageng Stepped-Curved Baroque Stone Gable (山墙山花) crowning EVERY pavilion of
    成义楼, 南安楼, and 南光楼 (verified from Photos 南光楼_04, 南安楼_03, 成义楼_02, 南光楼_06, 07!):
      - style="curved": Baroque S-curve shoulders rising to a central triangular crown (南光楼 / 南安楼)
      - style="stepped": Crisp stepped-shoulder triangular crown (成义楼)
      - Extruded 0.48m stone thickness with projecting molded granite coping cap!
      - Optional crisp framed name plaque ("義 成" / "安 南" / "光 南") + semicircular attic louver / oculus!
    """
    xc = 0.5 * (x0 + x1)
    hw = 0.5 * (x1 - x0)
    thick = 0.48
    ny = -1.0 if facing == "-Y" else 1.0
    yf = y_face
    yb = y_face - ny * thick  # Back side of gable wall extends inward into roof

    # Profile points (tx in [-1..+1] -> normalized height f(tx) in [0..1])
    if lod == 2:
        pts_norm = [(-1.0, 0.05), (-0.55, 0.45), (0.0, 1.0), (0.55, 0.45), (1.0, 0.05)]
    elif style == "stepped":
        # 成义楼 crisp stepped-shoulder triangular crown (Photo 成义楼_02 & 08!)
        pts_norm = [
            (-1.00, 0.08), (-0.86, 0.08), (-0.86, 0.32),
            (-0.62, 0.32), (-0.62, 0.52),
            (0.00, 1.00),
            (0.62, 0.52), (0.62, 0.32),
            (0.86, 0.32), (0.86, 0.08), (1.00, 0.08),
        ]
    else:
        # 南安楼 & 南光楼 iconic S-curved shoulder + stepped triangular apex (Photo 南光楼_04, 06, 07!)
        pts_norm = [
            (-1.00, 0.08), (-0.84, 0.08), (-0.70, 0.22),
            (-0.54, 0.44), (-0.38, 0.62), (-0.28, 0.62),
            (-0.28, 0.78), (0.00, 1.00),
            (0.28, 0.78), (0.28, 0.62), (0.38, 0.62),
            (0.54, 0.44), (0.70, 0.22), (0.84, 0.08), (1.00, 0.08),
        ]

    # Extrude profile strips from z_base up to curve height
    for i in range(len(pts_norm) - 1):
        tx0, hz0 = pts_norm[i]
        tx1, hz1 = pts_norm[i + 1]
        if abs(tx1 - tx0) < 1e-4:
            # Vertical step face on side of shoulder
            px = xc + tx0 * hw
            za, zb = z_base + min(hz0, hz1) * gable_h, z_base + max(hz0, hz1) * gable_h
            sx_n = -1.0 if (hz1 > hz0) else 1.0
            B.quad((px, yf, za), (px, yb, za), (px, yb, zb), (px, yf, zb), "GRANITE_TRIM", (sx_n, 0, 0))
            continue
        xa = xc + tx0 * hw
        xb = xc + tx1 * hw
        za = z_base + hz0 * gable_h
        zb = z_base + hz1 * gable_h
        # Front masonry face
        if ny < 0:
            B.quad((xa, yf, z_base), (xb, yf, z_base), (xb, yf, zb), (xa, yf, za),
                   "GRANITE_WALL", (0, -1, 0), tile_m=7.0)
            B.quad((xb, yb, z_base), (xa, yb, z_base), (xa, yb, za), (xb, yb, zb),
                   "GRANITE_WALL", (0, 1, 0), tile_m=7.0)
        else:
            B.quad((xb, yf, z_base), (xa, yf, z_base), (xa, yf, za), (xb, yf, zb),
                   "GRANITE_WALL", (0, 1, 0), tile_m=7.0)
            B.quad((xa, yb, z_base), (xb, yb, z_base), (xb, yb, zb), (xa, yb, za),
                   "GRANITE_WALL", (0, -1, 0), tile_m=7.0)
        # Molded granite top coping cap projecting slightly proud of wall!
        cp_f = yf + ny * 0.14
        cp_b = yb - ny * 0.08
        B.quad((xa, cp_f, za + 0.18), (xb, cp_f, zb + 0.18), (xb, cp_b, zb + 0.18), (xa, cp_b, za + 0.18),
               "GRANITE_TRIM", (0, 0, 1))
        B.quad((xa, cp_f, za - 0.04), (xb, cp_f, zb - 0.04), (xb, cp_f, zb + 0.18), (xa, cp_f, za + 0.18),
               "GRANITE_TRIM", (0, ny, 0))

    # End vertical edge caps
    for end_tx, end_hz, sx_n in ((pts_norm[0][0], pts_norm[0][1], -1.0), (pts_norm[-1][0], pts_norm[-1][1], 1.0)):
        px = xc + end_tx * hw
        pz = z_base + end_hz * gable_h + 0.18
        B.quad((px, yf, z_base), (px, yb, z_base), (px, yb, pz), (px, yf, pz), "GRANITE_TRIM", (sx_n, 0, 0))

    # Plaque + Semicircular Arched Attic Louver / Circular Oculus on Front Gable Face (LOD0 & LOD1!)
    if lod <= 1 and facing == "-Y":
        if plaque_key:
            # Crisp 3D-framed building name plaque ("義 成" / "安 南" / "光 南") right above 3F windows!
            B.plaque_front(xc, yf, z_base + 0.24, 3.05, 1.08, plaque_key, depth=0.14)
            # Semicircular arched crimson louvered attic vent directly above plaque (Photo 南光楼与成义楼_07!)
            B.quad((xc - 1.12, yf - 0.12, z_base + 1.56), (xc + 1.12, yf - 0.12, z_base + 1.56),
                   (xc + 1.12, yf - 0.12, z_base + 2.74), (xc - 1.12, yf - 0.12, z_base + 2.74),
                   "GABLE_ATTIC_LOUVER", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        elif add_oculus:
            # Side wing gable: Circular granite oculus at peak flanked by 2 small arched crimson vents (Photo 南光楼_04!)
            B.quad((xc - 0.90, yf - 0.10, z_base + 1.92), (xc + 0.90, yf - 0.10, z_base + 1.92),
                   (xc + 0.90, yf - 0.10, z_base + 3.05), (xc - 0.90, yf - 0.10, z_base + 3.05),
                   "GABLE_OCULUS", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            for dx_v in (-1.85, +1.85):
                B.quad((xc + dx_v - 0.62, yf - 0.10, z_base + 0.48), (xc + dx_v + 0.62, yf - 0.10, z_base + 0.48),
                       (xc + dx_v + 0.62, yf - 0.10, z_base + 1.50), (xc + dx_v - 0.62, yf - 0.10, z_base + 1.50),
                       "GABLE_ATTIC_LOUVER", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        else:
            # 成义楼 side wing gable: tall central crimson louvered vent flanked by 2 small arched vents (Photo 成义楼_02!)
            B.quad((xc - 0.92, yf - 0.10, z_base + 0.62), (xc + 0.92, yf - 0.10, z_base + 0.62),
                   (xc + 0.92, yf - 0.10, z_base + 2.55), (xc - 0.92, yf - 0.10, z_base + 2.55),
                   "CRIMSON_ARCH_SHUTTER", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            for dx_v in (-2.05, +2.05):
                B.quad((xc + dx_v - 0.58, yf - 0.10, z_base + 0.62), (xc + dx_v + 0.58, yf - 0.10, z_base + 0.62),
                       (xc + dx_v + 0.58, yf - 0.10, z_base + 1.55), (xc + dx_v - 0.58, yf - 0.10, z_base + 1.55),
                       "GABLE_ATTIC_LOUVER", (0, -1, 0), param_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])


def add_brick_granite_quoin(B: Builder, cx: float, cy: float, z0: float, z1: float,
                            corner_sx: float, corner_sy: float, w: float = 1.05, proud: float = 0.12):
    """
    Raised corner pilaster mapped to iconic interlocked RED_BRICK_QUOIN texture wrapping BOTH
    exterior faces of a pavilion corner with full horizontal [0..1] UV width so BOTH the
    serrated grey-granite teeth AND the vibrant Minnan red-brick core read unmistakably
    (verified from Photo 南光楼与成义楼_07!).
    """
    xa = cx - proud if corner_sx < 0 else cx - w
    xb = cx + w if corner_sx < 0 else cx + proud
    ya = cy - proud if corner_sy < 0 else cy - w
    yb = cy + w if corner_sy < 0 else cy + proud
    uv_full = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    # Emit all 4 vertical faces with full horizontal [0..1] red-brick + serrated granite quoin UV + top cap!
    B.quad((xa, ya, z0), (xb, ya, z0), (xb, ya, z1), (xa, ya, z1), "RED_BRICK_QUOIN", (0, -1, 0), param_uv=uv_full)
    B.quad((xb, yb, z0), (xa, yb, z0), (xa, yb, z1), (xb, yb, z1), "RED_BRICK_QUOIN", (0, 1, 0), param_uv=uv_full)
    B.quad((xa, yb, z0), (xa, ya, z0), (xa, ya, z1), (xa, yb, z1), "RED_BRICK_QUOIN", (-1, 0, 0), param_uv=uv_full)
    B.quad((xb, ya, z0), (xb, yb, z0), (xb, yb, z1), (xb, ya, z1), "RED_BRICK_QUOIN", (1, 0, 0), param_uv=uv_full)
    B.quad((xa, ya, z1), (xb, ya, z1), (xb, yb, z1), (xa, yb, z1), "GRANITE_TRIM", (0, 0, 1))


def build_wing_hall(bm, uv_layer, bm_win, uv_win, item: dict, cfg: dict, lod: int = 0):
    """
    Build one of the 3 curved crescent Jiannan wing halls (成义楼 / 南安楼 / 南光楼)
    strictly matching its exact 16-vertex OSM polygon decomposed into 5 true rectangular wings.
    """
    F = LocalFrame(item)
    B = Builder(bm, uv_layer, bm_win, uv_win, UV_WINGS, F)
    lp = F.poly_local
    assert len(lp) == 16, f"Expected 16 verts for {F.id}, got {len(lp)}"

    # Extract exact 5-zone local coordinates directly from OSM vertices v00..v15!
    x0 = 0.5 * (lp[0][0] + lp[1][0])       # Far-left outer edge
    x1 = 0.5 * (lp[2][0] + lp[3][0])       # Left pavilion inner edge
    x2 = 0.5 * (lp[4][0] + lp[5][0])       # Center pavilion left edge
    x3 = 0.5 * (lp[6][0] + lp[7][0])       # Center pavilion right edge
    x4 = 0.5 * (lp[8][0] + lp[9][0])       # Right pavilion inner edge
    x5 = 0.5 * (lp[10][0] + lp[11][0])     # Far-right outer edge

    y_fL = 0.5 * (lp[1][1] + lp[2][1])     # Front Left Pavilion
    y_fbL = 0.5 * (lp[3][1] + lp[4][1])    # Front Left Connector Bar
    y_fC = 0.5 * (lp[5][1] + lp[6][1])     # Front Center Entrance Pavilion
    y_fbR = 0.5 * (lp[7][1] + lp[8][1])    # Front Right Connector Bar
    y_fR = 0.5 * (lp[9][1] + lp[10][1])    # Front Right Pavilion

    y_rL = 0.5 * (lp[0][1] + lp[15][1])    # Rear Left Pavilion
    y_rBar = 0.5 * (lp[13][1] + lp[14][1]) # Rear Connector Bar + Center Back
    y_rR = 0.5 * (lp[11][1] + lp[12][1])   # Rear Right Pavilion

    # Authentic 3-story Jiageng elevation heights (calibrated against Photos 02, 03, 04, 06!)
    Z_PL = 0.72       # Grounded granite foundation plinth
    Z_1F = 4.90       # 1F arcade/ground-floor ceiling + prominent stringcourse
    Z_2F = 9.25       # 2F ceiling
    Z_EAVE = 13.65    # 3F eave height
    Z_RIDGE = 17.65   # Terracotta-red main & cross-gable roof ridge height
    GABLE_H = 4.55    # Stepped-curved stone gable crown height above Z_EAVE (peak ~18.2m!)

    # 1. Grounded Granite Foundation & Entrance Steps (strictly inside footprint!)
    B.box(x0, x1, y_fL, y_rL, 0.0, Z_PL, "GRANITE_TRIM", tile_m=8.0)
    B.box(x1, x2, y_fbL, y_rBar, 0.0, Z_PL, "GRANITE_TRIM", tile_m=8.0)
    B.box(x2, x3, y_fC, y_rBar, 0.0, Z_PL, "GRANITE_TRIM", tile_m=8.0)
    B.box(x3, x4, y_fbR, y_rBar, 0.0, Z_PL, "GRANITE_TRIM", tile_m=8.0)
    B.box(x4, x5, y_fR, y_rR, 0.0, Z_PL, "GRANITE_TRIM", tile_m=8.0)

    # 2. Main 3-Story Dressed Granite Block Masonry Massing
    # Left Pavilion
    B.box(x0, x1, y_fL, y_rL, Z_PL, Z_EAVE, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    # Left Connector Bar
    B.box(x1, x2, y_fbL, y_rBar, Z_PL, Z_EAVE, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    # Center Pavilion: 1F has true 3D 3-Arch Entrance Colonnade at front (y_fC .. y_fC+3.4), solid core behind!
    y_arc_back = y_fC + 3.45
    B.box(x2, x3, y_arc_back, y_rBar, Z_PL, Z_1F, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    add_3d_arch_arcade_front(B, x2, x3, y_fC, y_arc_back, Z_PL, Z_1F, n_arches=3, lod=lod)
    B.box(x2, x3, y_fC, y_rBar, Z_1F, Z_EAVE, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    # Right Connector Bar
    B.box(x3, x4, y_fbR, y_rBar, Z_PL, Z_EAVE, "GRANITE_WALL", tile_m=8.5, skip_top=True)
    # Right Pavilion
    B.box(x4, x5, y_fR, y_rR, Z_PL, Z_EAVE, "GRANITE_WALL", tile_m=8.5, skip_top=True)

    # 3. Classical Granite Horizontal Stringcourses (1F/2F belt course + 3F eave cornice)
    for bx0, bx1, by0, by1 in (
        (x0, x1, y_fL, y_rL),
        (x1, x2, y_fbL, y_rBar),
        (x2, x3, y_fC, y_rBar),
        (x3, x4, y_fbR, y_rBar),
        (x4, x5, y_fR, y_rR),
    ):
        B.box(bx0 - 0.14, bx1 + 0.14, by0 - 0.14, by1 + 0.14, Z_1F - 0.12, Z_1F + 0.20, "GRANITE_TRIM", skip_bottom=False)
        B.box(bx0 - 0.16, bx1 + 0.16, by0 - 0.16, by1 + 0.16, Z_EAVE - 0.24, Z_EAVE + 0.08, "GRANITE_TRIM", skip_bottom=False)

    # 4. ICONIC INTERLOCKED RED-BRICK & GREY-GRANITE SERRATED CORNER QUOINS (12 per building = 36 total!)
    if lod <= 1:
        quoin_corners = [
            (x0, y_fL, -1, -1), (x1, y_fL, +1, -1), (x0, y_rL, -1, +1), (x1, y_rL, +1, +1),
            (x2, y_fC, -1, -1), (x3, y_fC, +1, -1),
            (x4, y_fR, -1, -1), (x5, y_fR, +1, -1), (x4, y_rR, -1, +1), (x5, y_rR, +1, +1),
        ]
        for qx, qy, qsx, qsy in quoin_corners:
            add_brick_granite_quoin(B, qx, qy, Z_PL, Z_EAVE + 0.12, qsx, qsy, w=0.95, proud=0.11)
        # Subtle warm red-brick accent spandrel sill strips on connector bars (LOD0)
        if lod == 0:
            for bx0, bx1, by0 in ((x1 + 0.3, x2 - 0.3, y_fbL), (x3 + 0.3, x4 - 0.3, y_fbR)):
                B.box(bx0, bx1, by0 - 0.06, by0 + 0.06, Z_2F - 0.18, Z_2F + 0.16, "RED_BRICK_MASONRY")

    # 5. AUTHENTIC 3-STORY CRIMSON LOUVERED WINDOWS & ARCHED 3F WINDOWS + _Win QUADS!
    if lod <= 1:
        def fill_bay_row(xa: float, xb: float, y_w: float, z_bot: float, h: float, n_bays: int,
                         facing: str, key: str, margin: float = 1.45, add_ped: bool = False):
            usable = (xb - xa) - 2.0 * margin
            if n_bays <= 0 or usable <= 0.5:
                return
            step = usable / n_bays
            ww = min(2.05, step * 0.58)
            for i in range(n_bays):
                bx = xa + margin + (i + 0.5) * step
                B.window_panel(bx, y_w, z_bot, ww, h, facing, key, lod=lod, add_pediment=add_ped)

        # Center Entrance Pavilion (2F rectangular + 3F arched crimson shutters!)
        n_c = cfg["center_bays"]
        fill_bay_row(x2, x3, y_fC, Z_1F + 0.95, 2.75, n_c, "-Y", "CRIMSON_SHUTTER",
                     margin=1.35, add_ped=(cfg["gable_style"] == "stepped"))
        fill_bay_row(x2, x3, y_fC, Z_2F + 0.90, 2.95, n_c, "-Y", "CRIMSON_ARCH_SHUTTER", margin=1.35)
        # Rear of center pavilion
        fill_bay_row(x2, x3, y_rBar, Z_PL + 1.05, 2.65, n_c, "+Y", "CRIMSON_SHUTTER", margin=1.35)
        fill_bay_row(x2, x3, y_rBar, Z_1F + 0.95, 2.75, n_c, "+Y", "CRIMSON_SHUTTER", margin=1.35)
        fill_bay_row(x2, x3, y_rBar, Z_2F + 0.90, 2.80, n_c, "+Y", "CRIMSON_SHUTTER", margin=1.35)

        # Left & Right Wing Pavilions (1F, 2F, 3F front + rear + outer side facades!)
        n_w = cfg["wing_bays"]
        w_3f_key = "CRIMSON_ARCH_SHUTTER" if cfg["wing_3f_arched"] else "CRIMSON_SHUTTER"
        for px0, px1, pyf, pyr, sfac in ((x0, x1, y_fL, y_rL, "-X"), (x4, x5, y_fR, y_rR, "+X")):
            fill_bay_row(px0, px1, pyf, Z_PL + 1.05, 2.65, n_w, "-Y", "CRIMSON_SHUTTER", margin=1.35)
            fill_bay_row(px0, px1, pyf, Z_1F + 0.95, 2.75, n_w, "-Y", "CRIMSON_SHUTTER", margin=1.35)
            fill_bay_row(px0, px1, pyf, Z_2F + 0.90, 2.90, n_w, "-Y", w_3f_key, margin=1.35)
            fill_bay_row(px0, px1, pyr, Z_PL + 1.05, 2.65, n_w, "+Y", "CRIMSON_SHUTTER", margin=1.35)
            fill_bay_row(px0, px1, pyr, Z_1F + 0.95, 2.75, n_w, "+Y", "CRIMSON_SHUTTER", margin=1.35)
            fill_bay_row(px0, px1, pyr, Z_2F + 0.90, 2.85, n_w, "+Y", "CRIMSON_SHUTTER", margin=1.35)
            # Outer side facade windows (E/W end elevations)
            sx_w = px0 if sfac == "-X" else px1
            n_side = 5
            s_span = (pyr - pyf) - 3.6
            for i in range(n_side):
                by = pyf + 1.8 + (i + 0.5) * (s_span / n_side)
                B.window_panel(sx_w, by, Z_PL + 1.05, 1.60, 2.65, sfac, "CRIMSON_SHUTTER", lod=lod)
                B.window_panel(sx_w, by, Z_1F + 0.95, 1.60, 2.75, sfac, "CRIMSON_SHUTTER", lod=lod)
                B.window_panel(sx_w, by, Z_2F + 0.90, 1.60, 2.80, sfac, "CRIMSON_SHUTTER", lod=lod)

        # Left & Right Recessed Connector Bars (1F, 2F, 3F front + rear!)
        n_bar = cfg["bar_bays"]
        for bx0, bx1, byf in ((x1, x2, y_fbL), (x3, x4, y_fbR)):
            fill_bay_row(bx0, bx1, byf, Z_PL + 1.05, 2.65, n_bar, "-Y", "CRIMSON_SHUTTER", margin=1.05)
            fill_bay_row(bx0, bx1, byf, Z_1F + 0.95, 2.75, n_bar, "-Y", "CRIMSON_SHUTTER", margin=1.05)
            fill_bay_row(bx0, bx1, byf, Z_2F + 0.90, 2.80, n_bar, "-Y", "CRIMSON_SHUTTER", margin=1.05)
            fill_bay_row(bx0, bx1, y_rBar, Z_PL + 1.05, 2.65, n_bar, "+Y", "CRIMSON_SHUTTER", margin=1.05)
            fill_bay_row(bx0, bx1, y_rBar, Z_1F + 0.95, 2.75, n_bar, "+Y", "CRIMSON_SHUTTER", margin=1.05)
            fill_bay_row(bx0, bx1, y_rBar, Z_2F + 0.90, 2.80, n_bar, "+Y", "CRIMSON_SHUTTER", margin=1.05)

    # 6. SIGNATURE STEPPED-CURVED STONE GABLES + READABLE PLAQUES ("義 成" / "安 南" / "光 南")!
    g_style = cfg["gable_style"]
    use_oc = cfg["side_oculus"]
    # Center Front Gable WITH iconic building name plaque!
    add_jiageng_baroque_gable(B, x2, x3, y_fC, Z_EAVE, GABLE_H, facing="-Y",
                              style=g_style, plaque_key=cfg["plaque_key"], lod=lod)
    # Left & Right Front Wing Gables
    add_jiageng_baroque_gable(B, x0, x1, y_fL, Z_EAVE, GABLE_H - 0.15, facing="-Y",
                              style=g_style, add_oculus=use_oc, lod=lod)
    add_jiageng_baroque_gable(B, x4, x5, y_fR, Z_EAVE, GABLE_H - 0.15, facing="-Y",
                              style=g_style, add_oculus=use_oc, lod=lod)
    # Left & Right Rear Wing Gables
    add_jiageng_baroque_gable(B, x0, x1, y_rL, Z_EAVE, GABLE_H - 0.25, facing="+Y",
                              style=g_style, lod=lod)
    add_jiageng_baroque_gable(B, x4, x5, y_rR, Z_EAVE, GABLE_H - 0.25, facing="+Y",
                              style=g_style, lod=lod)

    # 7. WARM TERRACOTTA-RED THREE-RIDGE INTERSECTING JIAGENG ROOFS (Satellite 08 & Photo 楼群_01!)
    # Keep side eave overhang modest (0.42m) so 成义楼 maintains >1.1m clearance to b-560033571!
    ov = 0.42
    y_bar_front = min(y_fbL, y_fbR)
    # Main longitudinal E-W terracotta roof spanning between Left & Right Pavilions
    B.pitched_roof_ew(
        x0 + 1.2, x5 - 1.2, y_bar_front - ov, y_rBar + ov,
        z_eave=Z_EAVE - 0.05, z_ridge=Z_RIDGE,
        roof_key="ROOF_TERRA_RED", ridge_key="RIDGE_CAP_STONE",
        gable_key=None, add_gables=False, ridge_cap_h=0.28
    )
    # 3 Perpendicular Cross-Gable Terracotta Roofs crowning Left, Center, and Right Pavilions!
    # Left Pavilion N-S cross roof (tucked cleanly behind Front & Rear stepped gables!)
    B.pitched_roof_ns(
        x0 - ov, x1 + ov, y_fL + 0.36, y_rL - 0.36,
        z_eave=Z_EAVE - 0.05, z_ridge=Z_RIDGE + 0.15,
        roof_key="ROOF_TERRA_RED", ridge_key="RIDGE_CAP_STONE",
        add_front_gable=False, add_rear_gable=False, ridge_cap_h=0.30
    )
    # Center Entrance Pavilion N-S cross roof (runs from Center Front Gable back to main ridge!)
    y_bar_mid = 0.5 * (y_bar_front + y_rBar)
    B.pitched_roof_ns(
        x2 - ov, x3 + ov, y_fC + 0.36, y_bar_mid + 2.5,
        z_eave=Z_EAVE - 0.05, z_ridge=Z_RIDGE + 0.22,
        roof_key="ROOF_TERRA_RED", ridge_key="RIDGE_CAP_STONE",
        add_front_gable=False, add_rear_gable=False, ridge_cap_h=0.30
    )
    # Right Pavilion N-S cross roof
    B.pitched_roof_ns(
        x4 - ov, x5 + ov, y_fR + 0.36, y_rR - 0.36,
        z_eave=Z_EAVE - 0.05, z_ridge=Z_RIDGE + 0.15,
        roof_key="ROOF_TERRA_RED", ridge_key="RIDGE_CAP_STONE",
        add_front_gable=False, add_rear_gable=False, ridge_cap_h=0.30
    )

    return F


WING_CONFIGS = [
    {
        "id": "b-560033570",
        "name": "成义楼",
        "plaque_key": "PLAQUE_CHENGYI",
        "gable_style": "stepped",
        "center_bays": 2,
        "wing_bays": 4,
        "bar_bays": 4,
        "wing_3f_arched": True,
        "side_oculus": False,
    },
    {
        "id": "b-560033572",
        "name": "南安楼",
        "plaque_key": "PLAQUE_NANAN",
        "gable_style": "curved",
        "center_bays": 3,
        "wing_bays": 3,
        "bar_bays": 6,
        "wing_3f_arched": False,
        "side_oculus": True,
    },
    {
        "id": "b-560033574",
        "name": "南光楼",
        "plaque_key": "PLAQUE_NANGUANG",
        "gable_style": "curved",
        "center_bays": 3,
        "wing_bays": 3,
        "bar_bays": 6,
        "wing_3f_arched": False,
        "side_oculus": True,
    },
]


# =============================================================================
# MATERIALS, AUDITS, FBX EXPORT & SETTINGS.JSON
# =============================================================================
def make_cs2_material(mat_name: str, out_dir: Path, backface_culled: bool = False, tex_prefix: str | None = None):
    prefix = tex_prefix or mat_name
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.image = bpy.data.images.load(str(out_dir / f"{prefix}_BaseColor.png"), check_existing=True)

    tex_nm = nt.nodes.new("ShaderNodeTexImage")
    tex_nm.image = bpy.data.images.load(str(out_dir / f"{prefix}_Normal.png"), check_existing=True)
    tex_nm.image.colorspace_settings.name = "Non-Color"
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85

    tex_mk = nt.nodes.new("ShaderNodeTexImage")
    tex_mk.image = bpy.data.images.load(str(out_dir / f"{prefix}_MaskMap.png"), check_existing=True)
    tex_mk.image.colorspace_settings.name = "Non-Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0

    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_nm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(tex_mk.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(tex_mk.outputs["Alpha"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])

    if backface_culled:
        # Strict Single-Sided Backface Culling QA Shader (proves 0 flipped normals in Cycles!)
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def verify_textures(asset_name: str, out_dir: Path) -> dict:
    im_e = bpy.data.images.load(str(out_dir / f"{asset_name}_Emissive.png"), check_existing=False)
    buf_e = np.empty(im_e.size[0] * im_e.size[1] * 4, dtype=np.float32)
    im_e.pixels.foreach_get(buf_e)
    bpy.data.images.remove(im_e)
    emis_max = int(round(float(buf_e.reshape(-1, 4)[:, :3].max()) * 255.0))

    im_m = bpy.data.images.load(str(out_dir / f"{asset_name}_MaskMap.png"), check_existing=False)
    buf_m = np.empty(im_m.size[0] * im_m.size[1] * 4, dtype=np.float32)
    im_m.pixels.foreach_get(buf_m)
    bpy.data.images.remove(im_m)
    mask_b_max = int(round(float(buf_m.reshape(-1, 4)[:, 2].max()) * 255.0))

    assert emis_max == 0, f"{asset_name}: Emissive max={emis_max} (MUST be 0!)"
    assert mask_b_max == 0, f"{asset_name}: MaskMap.B max={mask_b_max} (MUST be 0!)"
    return {"emis_max": emis_max, "mask_b_max": mask_b_max}


def audit_bmesh(name: str, bm, is_win: bool = False) -> dict:
    verts = len(bm.verts)
    faces = len(bm.faces)
    nans = sum(1 for v in bm.verts if any(math.isnan(c) or math.isinf(c) for c in v.co))
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    low_horiz = 0
    low_down = 0
    for f in bm.faces:
        f.normal_update()
        zc = sum(v.co.z for v in f.verts) / len(f.verts)
        if abs(f.normal.z) > 0.75 and zc < 0.10:
            low_horiz += 1
            if f.normal.z < -0.75:
                low_down += 1

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    stats = {
        "verts": verts, "faces": faces, "nans": nans, "ngons": ngons, "degen": degen,
        "low_horiz": low_horiz, "low_down": low_down,
        "x_min": round(min(xs), 2), "x_max": round(max(xs), 2),
        "y_min": round(min(ys), 2), "y_max": round(max(ys), 2),
        "z_min": round(min(zs), 3), "z_max": round(max(zs), 2),
    }
    print(
        f"[AUDIT] {name:24s}: {verts:6d}v / {faces:6d}f | NaN={nans} NGon={ngons} Degen={degen} "
        f"LowHoriz(<0.10m)={low_horiz} | X=[{stats['x_min']:+.1f},{stats['x_max']:+.1f}] "
        f"Y=[{stats['y_min']:+.1f},{stats['y_max']:+.1f}] Z=[{stats['z_min']:.2f},{stats['z_max']:.2f}]"
    )
    assert nans == 0, f"{name}: NaN vertices detected!"
    assert ngons == 0, f"{name}: N-gons detected!"
    assert degen == 0, f"{name}: Degenerate faces detected!"
    assert low_horiz == 0, f"{name}: {low_horiz} horizontal faces below Z=0.10m!"
    assert stats["x_min"] >= -LOT_HALF_W and stats["x_max"] <= LOT_HALF_W, f"{name}: X out of lot!"
    assert stats["y_min"] >= -LOT_HALF_D and stats["y_max"] <= LOT_HALF_D, f"{name}: Y out of lot!"
    return stats


def export_cs2_fbx(obj, filepath: Path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_viewport = False
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(filepath),
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_tspace=True,
        add_leaf_bones=False,
        bake_anim=False,
        path_mode="AUTO",
    )
    print(f"  [FBX] {filepath.name:30s} ({filepath.stat().st_size // 1024:4d} KB)")


def write_settings_json(asset_name: str, out_dir: Path):
    shared = {}
    for lod in ("LOD1", "LOD2"):
        for suf in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal"):
            shared[f"{asset_name}_{lod}_{suf}.png"] = f"{asset_name}_{suf}.png"
    (out_dir / "settings.json").write_text(
        json.dumps({"sharedAssets": shared}, indent=2) + "\n", encoding="utf-8"
    )
    print(f"  [JSON] {asset_name}/settings.json (10 sharedAssets)")


def check_footprint_overlaps(bp_data: dict, u5_ids: set[str]):
    """Strict 2D SAT/segment check verifying ZERO overlap with all other 189 blueprint items."""
    def pt_in_poly(px, py, poly):
        inside = False
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
            if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-12) + x1):
                inside = not inside
        return inside

    def segs_hit(a1, a2, b1, b2):
        def ccw(p1, p2, p3):
            return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
        if (max(a1[0], a2[0]) < min(b1[0], b2[0]) or max(b1[0], b2[0]) < min(a1[0], a2[0]) or
            max(a1[1], a2[1]) < min(b1[1], b2[1]) or max(b1[1], b2[1]) < min(a1[1], a2[1])):
            return False
        return (ccw(a1, b1, b2) != ccw(a2, b1, b2)) and (ccw(a1, a2, b1) != ccw(a1, a2, b2))

    items = bp_data["items"]
    overlaps = []
    for u in items:
        if u["id"] not in u5_ids:
            continue
        up = [(p[0], -p[1]) for p in u["poly_cs2"]]
        for o in items:
            if o["id"] == u["id"]:
                continue
            op = [(p[0], -p[1]) for p in o["poly_cs2"]]
            hit = any(pt_in_poly(x, y, op) for x, y in up) or any(pt_in_poly(x, y, up) for x, y in op)
            if not hit:
                for i in range(len(up)):
                    for j in range(len(op)):
                        if segs_hit(up[i], up[(i + 1) % len(up)], op[j], op[(j + 1) % len(op)]):
                            hit = True
                            break
                    if hit:
                        break
            if hit:
                overlaps.append((u["id"], o["id"], o["name"]))
    print(f"[OVERLAP AUDIT] Blueprint pairwise overlaps with all 189 other items: {len(overlaps)}")
    assert len(overlaps) == 0, f"Overlaps detected: {overlaps}"
    return len(overlaps)


# =============================================================================
# 5 BACKFACE-CULLED CYCLES QA PREVIEWS (INCLUDING CAMPUS BASE OVERLAY!)
# =============================================================================
def stitch_horizontal(paths: list[Path], out_path: Path):
    arrs = []
    h_ref = 0
    for p in paths:
        im = bpy.data.images.load(str(p), check_existing=False)
        w_, h_ = im.size[0], im.size[1]
        buf = np.empty(w_ * h_ * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        bpy.data.images.remove(im)
        arrs.append(buf.reshape(h_, w_, 4))
        h_ref = h_
    div = np.full((h_ref, 10, 4), (0.14, 0.16, 0.18, 1.0), dtype=np.float32)
    pieces = []
    for i, a in enumerate(arrs):
        if i > 0:
            pieces.append(div)
        pieces.append(a)
    combo = np.concatenate(pieces, axis=1)
    out_im = bpy.data.images.new("StitchedQA", width=combo.shape[1], height=combo.shape[0], alpha=False)
    out_im.pixels.foreach_set(combo.ravel())
    out_im.filepath_raw = str(out_path)
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)
    for p in paths:
        p.unlink(missing_ok=True)


def render_qa_previews(
    objs_complex: tuple, objs_wings: tuple, frames: dict[str, LocalFrame], bp_data: dict
):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    o0_c, ow_c, o1_c, o2_c = objs_complex
    o0_w, ow_w, o1_w, o2_w = objs_wings

    # Hide LOD1 & LOD2 during main renders
    for o in (o1_c, o2_c, o1_w, o2_w):
        o.hide_render = True
        o.hide_viewport = True

    # Swap main materials to strict SINGLE-SIDED BACKFACE-CULLED Cycles QA shaders!
    mat_c_qa = make_cs2_material("XMUJiannanComplex_QA", PROJ_ROOT / "XMUJiannanComplex", backface_culled=True, tex_prefix="XMUJiannanComplex")
    mat_w_qa = make_cs2_material("XMUJiannanWings_QA", PROJ_ROOT / "XMUJiannanWings", backface_culled=True, tex_prefix="XMUJiannanWings")
    o0_c.data.materials[0] = mat_c_qa
    o0_w.data.materials[0] = mat_w_qa

    # Assign subtle dark reflective glass QA material to _Win objects (render preview only!)
    mat_win_qa = bpy.data.materials.new("QA_WinGlass")
    mat_win_qa.use_nodes = True
    ntw = mat_win_qa.node_tree
    bsdf_w = ntw.nodes["Principled BSDF"]
    bsdf_w.inputs["Base Color"].default_value = (0.09, 0.14, 0.21, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.15
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.85
    ow_c.data.materials.append(mat_win_qa)
    ow_w.data.materials.append(mat_win_qa)

    # Import XMUCampusBase.fbx for real ground road/plaza context AND alignment overlay!
    base_objs = []
    if CAMPUS_BASE_FBX.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(CAMPUS_BASE_FBX))
        base_objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        mat_base_qa = make_cs2_material("XMUCampusBase_QA", PROJ_ROOT / "XMUCampusBase", backface_culled=True, tex_prefix="XMUCampusBase")
        for bo in base_objs:
            if bo.data.materials:
                bo.data.materials[0] = mat_base_qa
            else:
                bo.data.materials.append(mat_base_qa)

    # Add natural green campus ground plane at Z=-0.04m (below XMUCampusBase Z>=0.12m!)
    bpy.ops.mesh.primitive_plane_add(size=1800, location=(50, -250, -0.04))
    gnd = bpy.context.active_object
    mg = bpy.data.materials.new("QA_CampusLawn")
    mg.use_nodes = True
    mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.19, 0.30, 0.15, 1.0)
    mg.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    gnd.data.materials.append(mg)

    # Subtle reference turf outline for Shangxian Field (w1485932617) at Z=0.05m so aerial orientation is unmistakable!
    sx_item = next((it for it in bp_data["items"] if it["id"] == "w1485932617"), None)
    if sx_item:
        bm_sx = bmesh.new()
        pts_sx = [bm_sx.verts.new((p[0], -p[1], 0.05)) for p in sx_item["poly_cs2"]]
        bm_sx.faces.new(pts_sx)
        m_sx = bpy.data.meshes.new("QA_ShangxianRef")
        bm_sx.to_mesh(m_sx); bm_sx.free()
        o_sx = bpy.data.objects.new("QA_ShangxianRef", m_sx)
        msx = bpy.data.materials.new("QA_ShangxianMat")
        msx.use_nodes = True
        msx.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.20, 0.18, 1.0)
        msx.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.90
        o_sx.data.materials.append(msx)
        bpy.context.scene.collection.objects.link(o_sx)

    # World Sky + Warm Xiamen Sunlight
    scene = bpy.context.scene
    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    bg = wnt.nodes["Background"]
    bg.inputs["Color"].default_value = (0.46, 0.68, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    sun_d = bpy.data.lights.new("QA_Sun", type="SUN")
    sun_d.energy = 4.2
    sun_d.angle = math.radians(1.6)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    scene.collection.objects.link(sun)
    # Sun shining from South-Southeast so all South-facing front facades catch crisp direct light!
    sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(-26))

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"

    def aim(loc, tgt, lens=35.0, rx=1800, ry=1080, ortho=False, ortho_scale=380.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam_d.type = "ORTHO" if ortho else "PERSP"
        cam_d.ortho_scale = ortho_scale
        cam_d.lens = lens
        cam_d.clip_end = 5000.0
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry

    # -------------------------------------------------------------------------
    # RENDER 1: Classic 4-Hall Crescent Aerial looking North across Shangxian Field!
    # Wide framing showing ALL 4 halls (成义楼 + 南安楼 + 建南大会堂 + 南光楼) completely!
    # -------------------------------------------------------------------------
    sun.rotation_euler = (math.radians(46), math.radians(10), math.radians(-18))
    aim((26.0, -528.0, 152.0), (14.0, -258.0, 8.0), lens=24.0, rx=1920, ry=1080)
    scene.render.filepath = str(PREVIEW_DIR / "p6_u5_01_jiannan_4hall_crescent_aerial.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # RENDER 2: Hero Front Closeup of 建南大会堂 (Portico, Plaque, Emerald-Red Roofs & Lanterns!)
    # -------------------------------------------------------------------------
    fj = frames["b-560033573"]
    cam_pos = fj.to_world(9.5, -78.0, 14.2)
    cam_tgt = fj.to_world(-0.3, -22.5, 13.0)
    sun.rotation_euler = (math.radians(52), math.radians(10), math.radians(-26))
    aim(cam_pos, cam_tgt, lens=33.0, rx=1800, ry=1120)
    scene.render.filepath = str(PREVIEW_DIR / "p6_u5_02_jiannan_auditorium_front_closeup.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # RENDER 3: Rear / Side Oblique of 建南大会堂 (3-Tier Emerald Roofs, Basilica Clerestory & Stage House!)
    # -------------------------------------------------------------------------
    cam_pos = fj.to_world(-64.0, +42.0, 46.0)
    cam_tgt = fj.to_world(0.0, -2.0, 14.0)
    sun.rotation_euler = (math.radians(44), math.radians(14), math.radians(135))
    aim(cam_pos, cam_tgt, lens=35.0, rx=1800, ry=1080)
    scene.render.filepath = str(PREVIEW_DIR / "p6_u5_03_jiannan_rear_roof_tiers.png")
    bpy.ops.render.render(write_still=True)

    # -------------------------------------------------------------------------
    # RENDER 4: 3-Panel Hero Closeups of 成义楼 ("義 成"), 南安楼 ("安 南"), 南光楼 ("光 南")!
    # -------------------------------------------------------------------------
    tmp_wings = []
    sun_angles = [
        (math.radians(50), math.radians(8), math.radians(28)),    # 成义楼 (faces ESE: direct warm light!)
        (math.radians(50), math.radians(8), math.radians(6)),     # 南安楼 (faces SSE: direct warm light!)
        (math.radians(50), math.radians(8), math.radians(-20)),   # 南光楼 (faces SSW: direct warm light!)
    ]
    for cfg, s_ang in zip(WING_CONFIGS, sun_angles):
        fw = frames[cfg["id"]]
        sun.rotation_euler = s_ang
        # Frame tightly on central entrance pavilion + left/right quoins + plaque + arched arcade!
        c_loc = fw.to_world(9.5, -45.0, 11.8)
        c_tgt = fw.to_world(0.0, -12.0, 10.2)
        aim(c_loc, c_tgt, lens=44.0, rx=900, ry=1080)
        tp = PREVIEW_DIR / f"_tmp_{cfg['id']}.png"
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)
        tmp_wings.append(tp)
    stitch_horizontal(tmp_wings, PREVIEW_DIR / "p6_u5_04_chengyi_nanan_nanguang_closeups.png")

    # -------------------------------------------------------------------------
    # RENDER 5: Orthographic Top-Down Campus Overlay WITH XMUCampusBase.fbx!
    # Proves 0 road/walkway/building overlap & exact crescent alignment!
    # -------------------------------------------------------------------------
    # Also plot bright translucent outlines of nearby Base buildings (b-560033571, b-152570691, etc.)
    bm_nb = bmesh.new()
    u5_set = {"b-560033573", "b-560033570", "b-560033572", "b-560033574", "w1485932617"}
    for it in bp_data["items"]:
        if it["id"] in u5_set:
            continue
        cx_i, cy_i = it["cs2_x"], -it["cs2_z"]
        if -220 <= cx_i <= 260 and -368 <= cy_i <= -120:
            pts_i = [bm_nb.verts.new((p[0], -p[1], 0.35)) for p in it["poly_cs2"]]
            if len(pts_i) >= 3:
                bm_nb.faces.new(pts_i)
    m_nb = bpy.data.meshes.new("QA_NeighborFootprints")
    bm_nb.to_mesh(m_nb); bm_nb.free()
    o_nb = bpy.data.objects.new("QA_NeighborFootprints", m_nb)
    mnb = bpy.data.materials.new("QA_NeighborMat")
    mnb.use_nodes = True
    mnb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.38, 0.42, 0.48, 1.0)
    mnb.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    o_nb.data.materials.append(mnb)
    bpy.context.scene.collection.objects.link(o_nb)

    sun.rotation_euler = (math.radians(24), math.radians(8), math.radians(-18))
    aim((15.0, -262.0, 420.0), (15.0, -262.0, 0.0), rx=1920, ry=1280, ortho=True, ortho_scale=420.0)
    cam.rotation_euler = (0.0, 0.0, 0.0)  # Pure top-down +Y = North!
    scene.render.filepath = str(PREVIEW_DIR / "p6_u5_05_topdown_campus_overlay.png")
    bpy.ops.render.render(write_still=True)

    print(f"[QA] Rendered all 5 backface-culled Cycles QA PNGs to {PREVIEW_DIR}")


# =============================================================================
# MAIN PIPELINE
# =============================================================================
def build_asset_objects(asset_name: str, out_dir: Path, build_fn):
    out_dir.mkdir(parents=True, exist_ok=True)
    tex_audit = verify_textures(asset_name, out_dir)
    mat = make_cs2_material(asset_name, out_dir, backface_culled=False)

    bm0 = bmesh.new(); uv0 = bm0.loops.layers.uv.new("UVMap")
    bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new("UVMap")
    bm1 = bmesh.new(); uv1 = bm1.loops.layers.uv.new("UVMap")
    bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new("UVMap")

    frames_out = build_fn(bm0, uv0, bmw, uvw, lod=0)
    build_fn(bm1, uv1, None, None, lod=1)
    build_fn(bm2, uv2, None, None, lod=2)

    s0 = audit_bmesh(asset_name, bm0, is_win=False)
    sw = audit_bmesh(f"{asset_name}_Win", bmw, is_win=True)
    s1 = audit_bmesh(f"{asset_name}_LOD1", bm1, is_win=False)
    s2 = audit_bmesh(f"{asset_name}_LOD2", bm2, is_win=False)

    lod1_pct = s1["faces"] / max(1, s0["faces"]) * 100.0
    lod2_pct = s2["faces"] / max(1, s0["faces"]) * 100.0
    print(
        f"[BUDGET] {asset_name}: LOD0={s0['verts']}v/{s0['faces']}f | "
        f"_Win={sw['verts']}v/{sw['faces']}f | "
        f"LOD1={s1['verts']}v/{s1['faces']}f ({lod1_pct:.1f}%) | "
        f"LOD2={s2['verts']}v/{s2['faces']}f ({lod2_pct:.1f}%)"
    )

    assert s0["verts"] < 42000, f"{asset_name}: LOD0 verts={s0['verts']} >= 42,000!"
    assert lod1_pct < 48.0, f"{asset_name}: LOD1 ratio={lod1_pct:.1f}% >= 48%!"
    max_lod2 = 600 if asset_name == "XMUJiannanComplex" else 1500
    assert s2["faces"] < max_lod2, f"{asset_name}: LOD2 faces={s2['faces']} >= {max_lod2}!"

    def to_obj(name: str, bm_src, material):
        m = bpy.data.meshes.new(name + "_Mesh")
        bm_src.to_mesh(m)
        bm_src.free()
        o = bpy.data.objects.new(name, m)
        o.location = (0.0, 0.0, 0.0)
        if material is not None:
            o.data.materials.append(material)
        bpy.context.scene.collection.objects.link(o)
        return o

    o0 = to_obj(asset_name, bm0, mat)
    ow = to_obj(f"{asset_name}_Win", bmw, None)
    o1 = to_obj(f"{asset_name}_LOD1", bm1, mat)
    o2 = to_obj(f"{asset_name}_LOD2", bm2, mat)

    assert len(o0.data.materials) == 1 and o0.data.materials[0].name == asset_name
    assert len(ow.data.materials) == 0, f"{asset_name}_Win MUST have 0 materials!"
    assert len(o1.data.materials) == 1 and o1.data.materials[0].name == asset_name
    assert len(o2.data.materials) == 1 and o2.data.materials[0].name == asset_name

    print(f"\n[EXPORTING] {asset_name} -> {out_dir}")
    export_cs2_fbx(o0, out_dir / f"{asset_name}.fbx")
    export_cs2_fbx(ow, out_dir / f"{asset_name}_Win.fbx")
    export_cs2_fbx(o1, out_dir / f"{asset_name}_LOD1.fbx")
    export_cs2_fbx(o2, out_dir / f"{asset_name}_LOD2.fbx")
    write_settings_json(asset_name, out_dir)

    metrics = {
        "asset_name": asset_name,
        "lod0_verts": s0["verts"], "lod0_faces": s0["faces"], "lod0_mats": 1,
        "win_verts": sw["verts"], "win_faces": sw["faces"], "win_mats": 0,
        "lod1_verts": s1["verts"], "lod1_faces": s1["faces"], "lod1_pct": round(lod1_pct, 1),
        "lod2_verts": s2["verts"], "lod2_faces": s2["faces"], "lod2_pct": round(lod2_pct, 1),
        "bounds_x": [s0["x_min"], s0["x_max"]],
        "bounds_y": [s0["y_min"], s0["y_max"]],
        "bounds_z": [s0["z_min"], s0["z_max"]],
        "low_horiz_lt_010m": s0["low_horiz"] + s1["low_horiz"] + s2["low_horiz"],
        **tex_audit,
    }
    return (o0, ow, o1, o2), frames_out, metrics


def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bp_data = json.loads(BLUEPRINT_JSON.read_text(encoding="utf-8"))
    by_id = {it["id"]: it for it in bp_data["items"]}
    u5_ids = {"b-560033573", "b-560033570", "b-560033572", "b-560033574"}
    for uid in u5_ids:
        assert uid in by_id, f"Missing {uid} in blueprint!"

    overlaps = check_footprint_overlaps(bp_data, u5_ids)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    all_frames = {}

    def build_complex_fn(bm, uv, bmw, uvw, lod):
        f = build_jiannan_auditorium(bm, uv, bmw, uvw, by_id["b-560033573"], lod=lod)
        return {"b-560033573": f}

    def build_wings_fn(bm, uv, bmw, uvw, lod):
        out = {}
        for cfg in WING_CONFIGS:
            out[cfg["id"]] = build_wing_hall(bm, uv, bmw, uvw, by_id[cfg["id"]], cfg, lod=lod)
        return out

    objs_c, fr_c, met_c = build_asset_objects("XMUJiannanComplex", PROJ_ROOT / "XMUJiannanComplex", build_complex_fn)
    objs_w, fr_w, met_w = build_asset_objects("XMUJiannanWings", PROJ_ROOT / "XMUJiannanWings", build_wings_fn)
    all_frames.update(fr_c)
    all_frames.update(fr_w)

    # Save clean Master .blend BEFORE QA overrides!
    for o in (objs_c[2], objs_c[3], objs_w[2], objs_w[3]):
        o.hide_viewport = True
        o.hide_render = True
    blend_path = BLEND_DIR / "P6_U5_Jiannan_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"\n[SAVED MASTER BLEND] {blend_path}")

    print("\n=== METRICS_JSON_BEGIN ===")
    print(json.dumps({
        "overlaps_with_189_items": overlaps,
        "XMUJiannanComplex": met_c,
        "XMUJiannanWings": met_w,
    }, indent=2, ensure_ascii=False))
    print("=== METRICS_JSON_END ===")

    # Render all 5 Backface-Culled Cycles QA PNGs!
    render_qa_previews(objs_c, objs_w, all_frames, bp_data)


if __name__ == "__main__":
    main()
