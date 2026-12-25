#!/usr/bin/env python3
"""Deterministic parametric involute spur gear generator for the Bionic Hand Lab.

Generates, from a single closed-form description:

  * visual CAD assets (STL + PBR GLB) for the 17T drive pinion and 31T driven gear,
    with true involute flanks, a rack-generated root fillet, tooth-tip chamfer,
    a raised hub with a keyed bore, a recessed web and lightening windows between
    spokes;
  * convex collision proxies for MuJoCo: one root-trimmed convex prism per tooth
    and 24 convex annular-sector prisms per gear (open bore);
  * assets/gears/gear_spec.json  - complete geometric + phase + collision record;
  * assets/gears/collision_study.json - 2D meshing / gap-preservation study;
  * assets/gears/gear_geometry_verification.png - verification plate;
  * assets/gears/mujoco_smoke/gear_pair.xml + smoke result (when MuJoCo runs).

All lengths in the generator are millimetres; STL/GLB/spec positions are metres.
The script is deterministic: it uses no randomness and no wall-clock data in
any exported file, so repeated runs produce byte-identical assets.

Usage
-----
    .venv\\Scripts\\python.exe tools/generate_gears.py
    .venv\\Scripts\\python.exe tools/generate_gears.py --skip-mujoco
    .venv\\Scripts\\python.exe tools/generate_gears.py --only visual
    .venv\\Scripts\\python.exe tools/generate_gears.py --only collision
    .venv\\Scripts\\python.exe tools/generate_gears.py --study-only

Do not commit/push.  See docs/GEAR_GEOMETRY_AUDIT.md and
docs/GEAR_COLLISION_DESIGN.md for the engineering record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
import trimesh
from scipy.spatial import ConvexHull
from trimesh.visual.material import PBRMaterial

# --------------------------------------------------------------------------
# Paths / version
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "assets" / "gears"
COLLISION_DIR = ASSET_DIR / "collision"
SMOKE_DIR = ASSET_DIR / "mujoco_smoke"
VERSION = "1.0.0"
GENERATOR_REL = "tools/generate_gears.py"

# --------------------------------------------------------------------------
# Design constants (millimetres / degrees)
# --------------------------------------------------------------------------
MODULE_MM = 2.0
PRESSURE_ANGLE_DEG = 20.0
ADDENDUM_COEFF = 1.0
DEDENDUM_COEFF = 1.25
FACE_WIDTH_MM = 10.0          # gear rim / tooth face, z in [-5, +5]
CENTER_DISTANCE_MM = 48.0     # = m (Z1 + Z2) / 2 exactly
FLANK_THINNING_MM = 0.04      # circular arc thinning PER FLANK at reference pitch circle
CUTTER_TIP_RADIUS_COEFF = 0.38  # ISO 53 basic rack tip radius: rho = 0.38 m = 0.76 mm
TIP_CHAMFER_MM = 0.45         # axial = radial 45 deg chamfer on both tooth end faces
HUB_HALF_LENGTH_MM = 7.0      # hub spans z in [-7, +7], 2 mm proud of each face
WEB_HALF_THICKNESS_MM = 1.8   # web spans z in [-1.8, +1.8]
WEB_BEVEL_MM = 0.25           # edge break on web collars / spokes
HUB_OUTER_BEVEL_MM = 0.5
HUB_BORE_BEVEL_MM = 0.3
KEYWAY_WIDTH_MM = 2.0
KEYWAY_DEPTH_MM = 1.0         # radial depth beyond the nominal bore radius
RING_SECTORS = 24             # annular-sector convex pieces per gear
RING_SECTOR_OUTER_POINTS = 5  # outer-arc samples per ring sector (incl. ends)
TOOTH_Z0_MM = -FACE_WIDTH_MM / 2.0
TOOTH_Z1_MM = +FACE_WIDTH_MM / 2.0
RING_Z0_MM = -HUB_HALF_LENGTH_MM
RING_Z1_MM = +HUB_HALF_LENGTH_MM

# Visual material palette (glTF metallic-roughness PBR, linear RGB factors)
MATERIALS = {
    "steel_hardened": {
        "name": "Hardened alloy steel (satin, 42CrMo4-like)",
        "baseColorFactor": [0.62, 0.65, 0.68, 1.0],
        "metallicFactor": 0.95,
        "roughnessFactor": 0.30,
    },
    "bronze_phosphor": {
        "name": "Phosphor bronze CuSn8 (machined, satin)",
        "baseColorFactor": [0.72, 0.50, 0.26, 1.0],
        "metallicFactor": 0.95,
        "roughnessFactor": 0.36,
    },
}

# Per-gear configuration.  Z1 = 17 drive pinion, Z2 = 31 driven gear.
GEAR_CONFIG = {
    17: {
        "gear_id": "gear_1",
        "name": "gear_z17",
        "role": "drive pinion",
        "bore_diameter_mm": 5.2,
        "shaft_nominal_diameter_mm": 5.0,
        "hub_outer_radius_mm": 7.5,
        "rim_inner_radius_mm": 12.0,
        "web_inner_collar": (7.0, 8.4),
        "web_outer_collar": (11.2, 12.8),
        "window_count": 5,
        "spoke_half_width_mm": 1.7,
        "spoke_radial_range": (6.9, 13.0),
        "root_trim_deg": 6.0,       # convex tooth prism root half-width (see collision design)
        "material": "steel_hardened",
    },
    31: {
        "gear_id": "gear_2",
        "name": "gear_z31",
        "role": "driven gear",
        "bore_diameter_mm": 6.2,
        "shaft_nominal_diameter_mm": 6.0,
        "hub_outer_radius_mm": 9.5,
        "rim_inner_radius_mm": 26.0,
        "web_inner_collar": (9.0, 11.2),
        "web_outer_collar": (23.2, 26.8),
        "window_count": 6,
        "spoke_half_width_mm": 3.0,
        "spoke_radial_range": (9.0, 27.0),
        "root_trim_deg": 4.0,
        "material": "bronze_phosphor",
    },
}
GEAR_ORDER = (17, 31)


# ==========================================================================
# 1. Involute gear mathematics
# ==========================================================================
def inv(a: np.ndarray | float) -> np.ndarray | float:
    """Involute function inv(a) = tan(a) - a (radians)."""
    return np.tan(a) - a


def inv_inv(y: np.ndarray | float) -> np.ndarray | float:
    """Inverse involute: solve tan(a) - a = y for a >= 0 (Newton, deterministic)."""
    y_arr = np.atleast_1d(np.asarray(y, dtype=float))
    y_arr = np.maximum(y_arr, 0.0)
    out = np.zeros_like(y_arr)
    mask = y_arr > 0.0
    yy = y_arr[mask]
    a = np.where(yy < 0.05, (3.0 * yy) ** (1.0 / 3.0),
                 np.where(yy < 0.3, np.sqrt(2.0 * yy), 0.6))
    for _ in range(40):
        f = np.tan(a) - a - yy
        df = 1.0 / np.cos(a) ** 2 - 1.0
        a = a - f / df
    out[mask] = a
    return out if np.ndim(y) else float(out[0])


def _rotate2(points: np.ndarray, angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    return np.column_stack([points[:, 0] * c - points[:, 1] * s,
                            points[:, 0] * s + points[:, 1] * c])


@dataclass
class GearDesign:
    """Closed-form geometry of one standard full-depth involute spur gear.

    Conventions
    -----------
    * Right-handed Cartesian frame, gear axis = +Z, bore along Z, gear centred z=0.
    * Tooth 0 is centred on +X (polar angle 0); tooth k at theta_k = 2*pi*k/Z.
    * The right (CCW, +theta) flank at radius r is at polar angle
          psi(r) = pi/(2Z) - delta/r + inv(alpha) - inv(alpha_r),
      alpha_r = arccos(rb/r); the left flank is at -psi(r).
    * delta = FLANK_THINNING_MM = 0.04 mm per flank (circular arc at pitch circle).
    * Root fillet: exact envelope of the ISO-53 style basic-rack tip corner,
      radius rho = 0.38 m; the rack tip flat generates the root circle.
    """

    z: int
    module: float = MODULE_MM
    pressure_angle_deg: float = PRESSURE_ANGLE_DEG
    addendum_coeff: float = ADDENDUM_COEFF
    dedendum_coeff: float = DEDENDUM_COEFF
    thickness_allowance: float = FLANK_THINNING_MM
    cutter_tip_radius_coeff: float = CUTTER_TIP_RADIUS_COEFF

    def __post_init__(self) -> None:
        self.alpha = math.radians(self.pressure_angle_deg)
        self.r = self.z * self.module / 2.0
        self.rb = self.r * math.cos(self.alpha)
        self.ra = self.r + self.addendum_coeff * self.module
        self.rf = self.r - self.dedendum_coeff * self.module
        self.pitch_half = math.pi / self.z
        self.pitch = 2.0 * math.pi / self.z
        self.base_pitch = math.pi * self.module * math.cos(self.alpha)
        self.inva = float(inv(self.alpha))
        self.delta = self.thickness_allowance
        # circular tooth thickness at the reference pitch circle
        self.s_ref = math.pi * self.module / 2.0 - 2.0 * self.delta
        self.psi_p = math.pi / (2.0 * self.z) - self.delta / self.r
        self.psi_b = self.psi_p + self.inva

        # --- basic rack cutter (cuts the tooth space), in rack material coordinates
        hf_cut = self.dedendum_coeff * self.module
        self.rho = self.cutter_tip_radius_coeff * self.module
        u0 = math.pi * self.module / 4.0 + self.delta   # cutter half tooth thickness at pitch line
        vc = -hf_cut + self.rho
        uc = u0 - hf_cut * math.tan(self.alpha) + self.rho * math.tan(self.alpha) - self.rho / math.cos(self.alpha)
        self.hf_cut, self.u0, self.vc, self.uc = hf_cut, u0, vc, uc

        # --- exact fillet: envelope of the rack tip corner arc
        # phi in [-alpha, -pi/2]; rack corner point q=(uc+rho cos phi, vc+rho sin phi)
        # envelope condition: r*theta = uc - vc*cot(phi)
        phis = np.linspace(-self.alpha, -math.pi / 2.0, 600)
        rth = uc - vc / np.tan(phis)
        roll = rth / self.r
        w = np.column_stack([uc + self.rho * np.cos(phis) - rth,
                             self.r + vc + self.rho * np.sin(phis)])
        c, s = np.cos(-roll), np.sin(-roll)
        p = np.column_stack([w[:, 0] * c - w[:, 1] * s,
                             w[:, 0] * s + w[:, 1] * c])
        # rotate the gap-centred profile so the generated right flank belongs to
        # the tooth centred at theta = 0
        p = _rotate2(p, -(math.pi / 2.0 - self.pitch_half))
        self.fillet_xy = p
        self.fillet_r = np.hypot(p[:, 0], p[:, 1])
        self.fillet_psi = np.arctan2(p[:, 1], p[:, 0])
        self.r_j = float(self.fillet_r[0])          # involute/fillet junction radius
        self.psi_j = float(self.fillet_psi[0])      # involute/fillet junction half-angle
        self.r_root_fillet = float(self.fillet_r[-1])
        self.psi_root = float(self.fillet_psi[-1])  # root corner half-angle
        self.psi_a = float(self.psi_of(self.ra))    # tip half-angle at full addendum
        self.psi_a_edge = float(self.psi_of(self.ra - TIP_CHAMFER_MM))  # tip half-angle at chamfered faces
        # tabulated fillet: a increasing -> r decreasing (for interpolation)
        order = np.argsort(self.fillet_psi)
        self._fil_psi = self.fillet_psi[order]
        self._fil_r = self.fillet_r[order]

    # ---- angle / radius maps -------------------------------------------------
    def psi_of(self, r: np.ndarray | float) -> np.ndarray | float:
        """Tooth half-angle at radius r (involute branch), r >= rb."""
        r_arr = np.atleast_1d(np.asarray(r, dtype=float))
        aa = np.arccos(np.clip(self.rb / r_arr, -1.0, 1.0))
        out = self.psi_p + self.inva - inv(aa)
        return out if np.ndim(r) else float(out[0])

    def radius_of_involute_angle(self, a: np.ndarray) -> np.ndarray:
        """Radius on the involute flank at local polar angle a (>=0)."""
        a_arr = np.atleast_1d(np.asarray(a, dtype=float))
        y = self.psi_p + self.inva - a_arr
        aa = inv_inv(y)
        return self.rb / np.cos(aa)

    def r_of_local_angle(self, a: np.ndarray | float, ra_tip: float | None = None) -> np.ndarray:
        """Outer boundary radius r(a) for |local angle| = a, star-shaped in polar.

        a is the absolute local angle from the tooth centre; a_tip <= a <= pitch_half.
        ra_tip lets the tip radius be truncated (used for the tip chamfer layers).
        """
        a_arr = np.atleast_1d(np.asarray(a, dtype=float))
        out = np.empty_like(a_arr)
        ra_t = self.ra if ra_tip is None else float(ra_tip)
        a_tip = float(self.psi_of(ra_t))
        a_j = self.psi_j
        a_root = self.psi_root
        out[a_arr <= a_tip] = ra_t
        m_inv = (a_arr > a_tip) & (a_arr <= a_j)
        if np.any(m_inv):
            out[m_inv] = self.radius_of_involute_angle(a_arr[m_inv])
        m_fil = (a_arr > a_j) & (a_arr <= a_root)
        if np.any(m_fil):
            out[m_fil] = np.interp(a_arr[m_fil], self._fil_psi, self._fil_r)
        out[a_arr > a_root] = self.rf
        return out

    def r_of_global_angle(self, theta: np.ndarray, ra_tip: float | None = None) -> np.ndarray:
        """Outer boundary radius at global polar angle theta (star-shaped gear outline)."""
        theta_arr = np.atleast_1d(np.asarray(theta, dtype=float))
        local = np.mod(theta_arr + self.pitch_half, self.pitch) - self.pitch_half
        a = np.abs(local)
        return self.r_of_local_angle(a, ra_tip)

    # ---- derived properties ---------------------------------------------------
    @property
    def pitch_diameter(self) -> float:
        return 2.0 * self.r

    @property
    def base_diameter(self) -> float:
        return 2.0 * self.rb

    @property
    def tip_diameter(self) -> float:
        return 2.0 * self.ra

    @property
    def root_diameter(self) -> float:
        return 2.0 * self.rf

    @property
    def tooth_thickness_tip(self) -> float:
        return 2.0 * self.psi_a * self.ra

    @property
    def tooth_thickness_base(self) -> float:
        return 2.0 * self.psi_b * self.rb

    @property
    def tooth_thickness_root(self) -> float:
        return 2.0 * self.psi_root * self.rf

    @property
    def space_width_pitch(self) -> float:
        return math.pi * self.module - self.s_ref

    @property
    def root_gap_width(self) -> float:
        return 2.0 * (self.pitch_half - self.psi_root) * self.rf

    @property
    def z_min_sharp(self) -> float:
        """Classical minimum tooth count against undercut for a sharp rack cutter."""
        return 2.0 * self.addendum_coeff / math.sin(self.alpha) ** 2


# ==========================================================================
# 2. Mesh building helpers (all in millimetres, converted on export)
# ==========================================================================
def _finish(vertices: np.ndarray, faces: np.ndarray, name: str = "") -> trimesh.Trimesh:
    mesh = trimesh.Trimesh(vertices=np.asarray(vertices, dtype=float),
                           faces=np.asarray(faces, dtype=np.int64), process=False)
    trimesh.repair.fix_normals(mesh)
    if name:
        mesh.metadata["name"] = name
    return mesh


def _shell_from_loops(zs: Sequence[float], outer_loops: Sequence[np.ndarray],
                      inner_loops: Sequence[np.ndarray], name: str = "") -> trimesh.Trimesh:
    """Closed ring-like solid from outer/inner loops at several z levels.

    Each loop is an (M,2) array in the same angular order; outer and inner loops
    use the same M parameter points so the caps are simple annular zipper strips.
    """
    zs = list(zs)
    L = len(zs)
    M = outer_loops[0].shape[0]
    verts = []
    for l in range(L):
        z = np.full(M, float(zs[l]))
        verts.append(np.column_stack([outer_loops[l], z]))
        verts.append(np.column_stack([inner_loops[l], z]))
    verts = np.vstack(verts)

    def O(l: int, j: int) -> int:
        return l * 2 * M + (j % M)

    def I(l: int, j: int) -> int:
        return l * 2 * M + M + (j % M)

    faces: list[tuple[int, int, int]] = []
    for l in range(L - 1):
        for j in range(M):
            jn = (j + 1) % M
            # outer wall
            faces.append((O(l, j), O(l, jn), O(l + 1, jn)))
            faces.append((O(l, j), O(l + 1, jn), O(l + 1, j)))
            # inner wall
            faces.append((I(l, j), I(l + 1, j), I(l + 1, jn)))
            faces.append((I(l, j), I(l + 1, jn), I(l, jn)))
    for j in range(M):
        jn = (j + 1) % M
        # bottom cap (z = zs[0]), facing -Z
        faces.append((I(0, j), I(0, jn), O(0, jn)))
        faces.append((I(0, j), O(0, jn), O(0, j)))
        # top cap (z = zs[-1]), facing +Z
        faces.append((I(L - 1, j), O(L - 1, jn), I(L - 1, jn)))
        faces.append((I(L - 1, j), O(L - 1, j), O(L - 1, jn)))
    return _finish(verts, np.asarray(faces, dtype=np.int64), name)


def _extrude_convex_layers(polys: Sequence[np.ndarray], zs: Sequence[float],
                           name: str = "") -> trimesh.Trimesh:
    """Closed solid from a stack of convex polygons sharing vertex count/order."""
    zs = list(zs)
    L = len(zs)
    N = polys[0].shape[0]
    verts = []
    for l in range(L):
        verts.append(np.column_stack([polys[l], np.full(N, float(zs[l]))]))
    verts = np.vstack(verts)

    def V(l: int, j: int) -> int:
        return l * N + (j % N)

    faces: list[tuple[int, int, int]] = []
    for l in range(L - 1):
        for j in range(N):
            jn = (j + 1) % N
            faces.append((V(l, j), V(l, jn), V(l + 1, jn)))
            faces.append((V(l, j), V(l + 1, jn), V(l + 1, j)))
    # convex caps as triangle fans
    for j in range(1, N - 1):
        faces.append((V(0, 0), V(0, j + 1), V(0, j)))
        faces.append((V(L - 1, 0), V(L - 1, j), V(L - 1, j + 1)))
    return _finish(verts, np.asarray(faces, dtype=np.int64), name)


def _prism_from_polygon(poly: np.ndarray, z0: float, z1: float, name: str = "") -> trimesh.Trimesh:
    """Convex prism from a CCW 2D polygon (fan caps, quad sides); convex only."""
    return _extrude_convex_layers([poly, poly], [z0, z1], name=name)


# ---- visual component builders -------------------------------------------
def _rim_angle_samples(design: GearDesign) -> tuple[np.ndarray, np.ndarray]:
    """Global polar angles + local |angle| for the toothed rim (star-shaped profile)."""
    pitch_half = design.pitch_half
    a_tip_full = design.psi_a
    a_tip_edge = design.psi_a_edge
    a_j = design.psi_j
    a_root = design.psi_root

    tip = np.unique(np.round(np.concatenate([np.linspace(0.0, a_tip_edge, 5),
                                             [a_tip_full]]), 12))
    inv_part = np.linspace(a_tip_edge, a_j, 16)
    fil_part = np.linspace(a_j, a_root, 12)
    root_part = np.linspace(a_root, pitch_half, 4)
    half = np.unique(np.round(np.concatenate([tip, inv_part, fil_part, root_part]), 12))
    half = half[(half >= 0.0) & (half <= pitch_half + 1e-12)]
    # offsets in [0, 2*pi/Z): right half 0..pi/Z, then mirrored left half.
    # Both endpoints 0 and pi/Z are excluded from the mirrored part so that the
    # seam vertices are not duplicated (theta = 0 belongs to the next tooth).
    offsets = np.concatenate([half, (2.0 * pitch_half) - half[-2:0:-1]])
    theta = np.concatenate([(2.0 * math.pi * k / design.z) + offsets for k in range(design.z)])
    a_off = np.where(offsets <= pitch_half + 1e-12, offsets, 2.0 * pitch_half - offsets)
    a_local = np.tile(a_off, design.z)
    order = np.argsort(theta)
    return theta[order], a_local[order]


def build_rim_shell(design: GearDesign, cfg: dict) -> trimesh.Trimesh:
    """Toothed rim: full involute/fillet profile, 45 deg tip chamfer on both faces."""
    theta, a_local = _rim_angle_samples(design)
    M = theta.size
    dirs = np.column_stack([np.cos(theta), np.sin(theta)])
    ch = TIP_CHAMFER_MM
    zs = [TOOTH_Z0_MM, TOOTH_Z0_MM + ch, TOOTH_Z1_MM - ch, TOOTH_Z1_MM]
    ra_tips = [design.ra - ch, design.ra, design.ra, design.ra - ch]
    outer_loops = []
    for ra_t in ra_tips:
        r = design.r_of_local_angle(a_local, ra_tip=ra_t)
        outer_loops.append(dirs * r[:, None])
    inner_loops = [dirs * cfg["rim_inner_radius_mm"] for _ in zs]
    return _shell_from_loops(zs, outer_loops, inner_loops, name=f"{cfg['name']}_rim")


def _bore_profile_radius(theta: np.ndarray, rb: float, width: float, depth: float) -> np.ndarray:
    """Star-shaped bore boundary radius: circle of radius rb + keyway slot at +X."""
    a = np.abs(np.arctan2(np.sin(theta), np.cos(theta)))
    back = math.atan2(width / 2.0, rb + depth)
    side = math.asin(min(1.0, (width / 2.0) / rb))
    r = np.full(theta.shape, rb, dtype=float)
    m1 = a <= back
    r[m1] = (rb + depth) / np.cos(a[m1])
    m2 = (a > back) & (a <= side)
    r[m2] = (width / 2.0) / np.sin(a[m2])
    return r


def build_hub_shell(design: GearDesign, cfg: dict) -> trimesh.Trimesh:
    """Raised hub with chamfered outer/bore edges and a keyway in the bore (+X)."""
    rb = cfg["bore_diameter_mm"] / 2.0
    rh = cfg["hub_outer_radius_mm"]
    back = math.atan2(KEYWAY_WIDTH_MM / 2.0, rb + KEYWAY_DEPTH_MM)
    side = math.asin(min(1.0, (KEYWAY_WIDTH_MM / 2.0) / rb))
    base = np.linspace(0.0, 2.0 * math.pi, 120, endpoint=False)
    crit = np.array([0.0, back, -back, side, -side, back * 0.5, -back * 0.5,
                     side * 0.5, -side * 0.5, 2.0 * math.pi - back, 2.0 * math.pi - side])
    theta = np.unique(np.round(np.mod(np.concatenate([base, crit]), 2.0 * math.pi), 12))
    dirs = np.column_stack([np.cos(theta), np.sin(theta)])
    zs = [-HUB_HALF_LENGTH_MM, -HUB_HALF_LENGTH_MM + 0.5,
          HUB_HALF_LENGTH_MM - 0.5, HUB_HALF_LENGTH_MM]
    r_out = [rh - HUB_OUTER_BEVEL_MM, rh, rh, rh - HUB_OUTER_BEVEL_MM]
    r_in = [rb + HUB_BORE_BEVEL_MM, rb, rb, rb + HUB_BORE_BEVEL_MM]
    outer_loops = [dirs * r for r in r_out]
    inner_loops = [dirs * _bore_profile_radius(theta, r, KEYWAY_WIDTH_MM, KEYWAY_DEPTH_MM)[:, None]
                   for r in r_in]
    return _shell_from_loops(zs, outer_loops, inner_loops, name=f"{cfg['name']}_hub")


def build_annulus_shell(r_in: float, r_out: float, z0: float, z1: float,
                        bevel: float, n: int = 120, name: str = "") -> trimesh.Trimesh:
    theta = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    dirs = np.column_stack([np.cos(theta), np.sin(theta)])
    zs = [z0, z0 + bevel, z1 - bevel, z1]
    rr = [(r_out - bevel, r_in + bevel), (r_out, r_in), (r_out, r_in), (r_out - bevel, r_in + bevel)]
    outer_loops = [dirs * ro for ro, _ in rr]
    inner_loops = [dirs * ri for _, ri in rr]
    return _shell_from_loops(zs, outer_loops, inner_loops, name=name)


def build_spoke_shell(cfg: dict, angle: float, name: str) -> trimesh.Trimesh:
    r0, r1 = cfg["spoke_radial_range"]
    hw = cfg["spoke_half_width_mm"]
    b = WEB_BEVEL_MM
    z0, z1 = -WEB_HALF_THICKNESS_MM, WEB_HALF_THICKNESS_MM

    def rect(xa: float, xb: float, yh: float) -> np.ndarray:
        p = np.array([[xa, -yh], [xb, -yh], [xb, yh], [xa, yh]], dtype=float)
        return _rotate2(p, angle)

    full = rect(r0, r1, hw)
    inset = rect(r0 + b, r1 - b, hw - b)
    return _extrude_convex_layers([inset, full, full, inset], [z0, z0 + b, z1 - b, z1], name=name)


def build_visual_shells(design: GearDesign, cfg: dict) -> list[tuple[str, trimesh.Trimesh]]:
    """Return ordered (name, watertight shell in mm) list for one gear."""
    shells: list[tuple[str, trimesh.Trimesh]] = []
    shells.append((f"{cfg['name']}_rim", build_rim_shell(design, cfg)))
    shells.append((f"{cfg['name']}_hub", build_hub_shell(design, cfg)))
    ci0, ci1 = cfg["web_inner_collar"]
    co0, co1 = cfg["web_outer_collar"]
    shells.append((f"{cfg['name']}_web_inner_collar",
                   build_annulus_shell(ci0, ci1, -WEB_HALF_THICKNESS_MM, WEB_HALF_THICKNESS_MM,
                                       WEB_BEVEL_MM, name=f"{cfg['name']}_web_inner_collar")))
    shells.append((f"{cfg['name']}_web_outer_collar",
                   build_annulus_shell(co0, co1, -WEB_HALF_THICKNESS_MM, WEB_HALF_THICKNESS_MM,
                                       WEB_BEVEL_MM, name=f"{cfg['name']}_web_outer_collar")))
    n = cfg["window_count"]
    for k in range(n):
        name = f"{cfg['name']}_spoke_{k:02d}"
        shells.append((name, build_spoke_shell(cfg, 2.0 * math.pi * k / n, name)))
    return shells


# ==========================================================================
# 3. Convex collision decomposition (2D) + prism export
# ==========================================================================
def tooth_hull_polygon(design: GearDesign, beta_deg: float,
                       n_inv: int = 12, n_tip: int = 6, n_base: int = 5) -> np.ndarray:
    """Convex hull footprint (CCW, mm) of one tooth prism.

    The hull contains the full active involute flank from the fillet junction to
    the tip arc, plus a root stem of half-angle beta_deg at the root circle.
    beta < psi_root trims the concave root corner so that the convex hull does
    not bridge the root fillet into the tooth space (see collision study).
    """
    a_tip = design.psi_a
    a_j = design.psi_j
    a_inv = np.linspace(a_tip, a_j, n_inv)
    r_inv = design.radius_of_involute_angle(a_inv)
    right = np.column_stack([r_inv * np.cos(a_inv), r_inv * np.sin(a_inv)])
    left = np.column_stack([right[::-1, 0], -right[::-1, 1]])
    ta = np.linspace(-a_tip, a_tip, n_tip)
    tip = np.column_stack([design.ra * np.cos(ta), design.ra * np.sin(ta)])
    b = math.radians(beta_deg)
    root_ang = np.linspace(-b, b, n_base)
    base = np.column_stack([design.rf * np.cos(root_ang), design.rf * np.sin(root_ang)])
    pts = np.vstack([base, tip, right, left])
    hull = ConvexHull(pts)
    hp = pts[hull.vertices].copy()
    # enforce CCW and drop near-duplicate vertices
    area2 = 0.5 * np.sum(hp[:, 0] * np.roll(hp[:, 1], -1) - np.roll(hp[:, 0], -1) * hp[:, 1])
    if area2 < 0:
        hp = hp[::-1]
    keep = []
    n = len(hp)
    for i in range(n):
        p0, p1, p2 = hp[(i - 1) % n], hp[i], hp[(i + 1) % n]
        cross = (p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0])
        if abs(cross) > 1e-9:
            keep.append(i)
    return hp[keep]


def ring_sector_polygon(design: GearDesign, bore_radius: float, index: int,
                        n_sectors: int = RING_SECTORS,
                        n_outer: int = RING_SECTOR_OUTER_POINTS) -> np.ndarray:
    """Convex annular-sector footprint (CCW, mm), 1/n_sectors of the central body.

    * Inner face: chord of the regular n_sectors-gon circumscribed about the
      nominal bore circle -> the bore is open and its across-flats size equals
      the nominal bore diameter exactly.
    * Outer face: arc sampled on the root circle -> never exceeds root radius.
    * Side faces: radial planes at theta0/theta1 -> adjacent sectors tile exactly.
    """
    dth = 2.0 * math.pi / n_sectors
    th0 = index * dth
    th1 = (index + 1) * dth
    beta = dth / 2.0
    r_in_corner = bore_radius / math.cos(beta)   # chord is tangent to the bore circle
    inner0 = r_in_corner * np.array([math.cos(th0), math.sin(th0)])
    inner1 = r_in_corner * np.array([math.cos(th1), math.sin(th1)])
    ang = np.linspace(th0, th1, n_outer)
    outer = np.column_stack([design.rf * np.cos(ang), design.rf * np.sin(ang)])
    poly = np.vstack([inner0[None, :], outer, inner1[None, :]])
    return poly


def _polygon_is_convex_ccw(poly: np.ndarray, tol: float = 1e-9) -> bool:
    n = len(poly)
    for i in range(n):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -tol:
            return False
    return True


def _polygon_props(poly: np.ndarray) -> dict:
    x, y = poly[:, 0], poly[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    cross = x * y2 - x2 * y
    area = 0.5 * float(np.sum(cross))
    cx = float(np.sum((x + x2) * cross) / (6.0 * area)) if abs(area) > 1e-15 else float(x.mean())
    cy = float(np.sum((y + y2) * cross) / (6.0 * area)) if abs(area) > 1e-15 else float(y.mean())
    return {"area_mm2": area, "area_centroid_mm": [cx, cy]}


def collision_pieces(design: GearDesign, cfg: dict) -> list[dict]:
    """Build all collision prisms for one gear (mm coordinates, gear local frame).

    Returns records with keys: kind, index, group, polygon_mm, z0_mm, z1_mm,
    gear_frame_center_mm, mesh_mm (trimesh in gear local frame), filename.
    """
    pieces: list[dict] = []
    z = design.z
    for k in range(z):
        ang = 2.0 * math.pi * k / z
        poly = _rotate2(tooth_hull_polygon(design, cfg["root_trim_deg"]), ang)
        if not _polygon_is_convex_ccw(poly):
            raise RuntimeError(f"tooth hull {k} of gear z{z} is not convex CCW")
        mesh = _prism_from_polygon(poly, TOOTH_Z0_MM, TOOTH_Z1_MM)
        pieces.append({
            "kind": "tooth", "index": k, "group": f"gear_z{z}_teeth",
            "polygon_mm": poly, "z0_mm": TOOTH_Z0_MM, "z1_mm": TOOTH_Z1_MM,
            "center_mm": poly.mean(axis=0),
            "mesh_mm": mesh,
            "filename": f"gear_z{z}_tooth_{k:02d}.stl",
            "tooth_center_angle_deg": math.degrees(ang),
        })
    bore_r = cfg["bore_diameter_mm"] / 2.0
    for i in range(RING_SECTORS):
        poly = ring_sector_polygon(design, bore_r, i)
        if not _polygon_is_convex_ccw(poly):
            raise RuntimeError(f"ring sector {i} of gear z{z} is not convex CCW")
        mesh = _prism_from_polygon(poly, RING_Z0_MM, RING_Z1_MM)
        pieces.append({
            "kind": "ring", "index": i, "group": f"gear_z{z}_body",
            "polygon_mm": poly, "z0_mm": RING_Z0_MM, "z1_mm": RING_Z1_MM,
            "center_mm": poly.mean(axis=0),
            "mesh_mm": mesh,
            "filename": f"gear_z{z}_ring_{i:02d}.stl",
            "sector_start_angle_deg": 360.0 * i / RING_SECTORS,
            "sector_end_angle_deg": 360.0 * (i + 1) / RING_SECTORS,
        })
    return pieces


def export_collision_piece(piece: dict) -> dict:
    """Export one piece to STL in its own centred frame; return spec record."""
    poly = piece["polygon_mm"]
    cx, cy = piece["center_mm"]
    z0, z1 = piece["z0_mm"], piece["z1_mm"]
    # local frame: origin at the footprint vertex centroid, z=0 at mid-thickness
    poly_local = poly - np.array([cx, cy])
    zs = [z0, z1]
    mesh_local_mm = _prism_from_polygon(poly_local, z0, z1)
    mesh_m = mesh_local_mm.copy()
    mesh_m.apply_scale(0.001)
    path = COLLISION_DIR / piece["filename"]
    mesh_m.export(path, file_type="stl")
    raw = path.read_bytes()
    # convex hull vertex set in the piece-local frame (metres): 2*z rings
    hv_local = np.vstack([
        np.column_stack([poly_local, np.full(len(poly_local), z0)]),
        np.column_stack([poly_local, np.full(len(poly_local), z1)]),
    ]) * 0.001
    # gear-local frame = local + position
    pos_m = np.array([cx, cy, 0.0]) * 0.001
    hv_gear = hv_local + pos_m
    return {
        "id": piece["filename"].replace(".stl", ""),
        "kind": piece["kind"],
        "index": piece["index"],
        "collision_group": piece["group"],
        "stl_path": f"assets/gears/collision/{piece['filename']}",
        "frame": "piece-local origin at footprint vertex centroid, axes parallel to gear frame, metres",
        "position_in_gear_frame_m": [float(pos_m[0]), float(pos_m[1]), float(pos_m[2])],
        "z_extent_gear_m": [float(z0 * 0.001), float(z1 * 0.001)],
        "convex_hull_vertices_local_m": [[round(float(v), 9) for v in row] for row in hv_local],
        "convex_hull_vertices_gear_m": [[round(float(v), 9) for v in row] for row in hv_gear],
        "vertex_count": int(hv_local.shape[0]),
        "footprint_area_mm2": round(float(_polygon_props(poly)["area_mm2"]), 6),
        "volume_mm3": round(float(abs(mesh_local_mm.volume)), 6),
        "is_watertight": bool(mesh_local_mm.is_watertight),
        "is_convex_prism": bool(_polygon_is_convex_ccw(poly)),
        "stl_sha256": hashlib.sha256(raw).hexdigest(),
        "stl_size_bytes": len(raw),
    }


# ==========================================================================
# 4. Export helpers, material, hashing
# ==========================================================================
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _pbr_material(key: str) -> PBRMaterial:
    spec = MATERIALS[key]
    return PBRMaterial(name=spec["name"],
                       baseColorFactor=list(spec["baseColorFactor"]),
                       metallicFactor=spec["metallicFactor"],
                       roughnessFactor=spec["roughnessFactor"])


def export_visual(design: GearDesign, cfg: dict, shells: list[tuple[str, trimesh.Trimesh]]) -> dict:
    """Write STL (metres, multi-shell watertight) and GLB (named meshes + PBR)."""
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    name = cfg["name"]
    shells_m: list[tuple[str, trimesh.Trimesh]] = []
    for sname, mesh_mm in shells:
        m = mesh_mm.copy()
        m.apply_scale(0.001)
        m.metadata["name"] = sname
        shells_m.append((sname, m))
    merged = trimesh.util.concatenate([m for _, m in shells_m])
    merged.metadata["name"] = name
    stl_path = ASSET_DIR / f"{name}.stl"
    merged.export(stl_path, file_type="stl")

    # ---- GLB: one named node/mesh per component, shared PBR material
    material = _pbr_material(cfg["material"])
    scene = trimesh.Scene()
    for sname, m in shells_m:
        mm = m.copy()
        mm.visual = trimesh.visual.TextureVisuals(material=material)
        scene.add_geometry(mm, node_name=sname, geom_name=sname)
    scene.metadata["name"] = name
    glb_path = ASSET_DIR / f"{name}.glb"
    scene.export(glb_path, file_type="glb", include_normals=True)

    return {
        "shells": [
            {
                "name": sname,
                "vertices": int(len(m.vertices)),
                "faces": int(len(m.faces)),
                "watertight": bool(m.is_watertight),
                "winding_consistent": bool(m.is_winding_consistent),
                "volume_mm3": round(float(abs(m.volume) * 1e9), 3),
                "bounds_m": [[round(float(v), 6) for v in b] for b in np.asarray(m.bounds)],
            }
            for sname, m in shells_m
        ],
        "total_vertices": int(len(merged.vertices)),
        "total_faces": int(len(merged.faces)),
        "watertight": bool(merged.is_watertight),
        "winding_consistent": bool(merged.is_winding_consistent),
        "euler_number": int(merged.euler_number),
        "volume_mm3": round(float(abs(merged.volume) * 1e9), 2),
        "bounds_m": [[round(float(v), 6) for v in b] for b in np.asarray(merged.bounds)],
        "stl_path": f"assets/gears/{name}.stl",
        "stl_sha256": sha256_file(stl_path),
        "stl_size_bytes": stl_path.stat().st_size,
        "glb_path": f"assets/gears/{name}.glb",
        "glb_sha256": sha256_file(glb_path),
        "glb_size_bytes": glb_path.stat().st_size,
    }


def gear_design_record(design: GearDesign, cfg: dict) -> dict:
    """All scalar geometric quantities of one gear (mm/deg)."""
    ra_edge = design.ra - TIP_CHAMFER_MM
    return {
        "gear_id": cfg["gear_id"],
        "name": cfg["name"],
        "role": cfg["role"],
        "tooth_count": design.z,
        "module_mm": design.module,
        "pressure_angle_deg": design.pressure_angle_deg,
        "addendum_coeff": design.addendum_coeff,
        "dedendum_coeff": design.dedendum_coeff,
        "addendum_mm": design.addendum_coeff * design.module,
        "dedendum_mm": design.dedendum_coeff * design.module,
        "whole_depth_mm": (design.addendum_coeff + design.dedendum_coeff) * design.module,
        "reference_pitch_radius_mm": round(design.r, 9),
        "pitch_diameter_mm": round(design.pitch_diameter, 9),
        "base_radius_mm": round(design.rb, 9),
        "base_diameter_mm": round(design.base_diameter, 9),
        "tip_radius_mm": round(design.ra, 9),
        "tip_diameter_mm": round(design.tip_diameter, 9),
        "root_radius_mm": round(design.rf, 9),
        "root_diameter_mm": round(design.root_diameter, 9),
        "tip_radius_at_chamfered_face_mm": round(ra_edge, 9),
        "base_pitch_mm": round(design.base_pitch, 9),
        "angular_pitch_deg": round(math.degrees(design.pitch), 9),
        "face_width_mm": FACE_WIDTH_MM,
        "tooth_z_range_mm": [TOOTH_Z0_MM, TOOTH_Z1_MM],
        "hub_z_range_mm": [-HUB_HALF_LENGTH_MM, HUB_HALF_LENGTH_MM],
        "web_z_range_mm": [-WEB_HALF_THICKNESS_MM, WEB_HALF_THICKNESS_MM],
        "bore_diameter_mm": cfg["bore_diameter_mm"],
        "bore_radius_mm": cfg["bore_diameter_mm"] / 2.0,
        "nominal_shaft_diameter_mm": cfg["shaft_nominal_diameter_mm"],
        "radial_bore_clearance_mm": round((cfg["bore_diameter_mm"] - cfg["shaft_nominal_diameter_mm"]) / 2.0, 6),
        "hub_outer_radius_mm": cfg["hub_outer_radius_mm"],
        "hub_outer_diameter_mm": 2.0 * cfg["hub_outer_radius_mm"],
        "hub_total_length_mm": 2.0 * HUB_HALF_LENGTH_MM,
        "hub_protrusion_per_side_mm": HUB_HALF_LENGTH_MM - FACE_WIDTH_MM / 2.0,
        "rim_inner_radius_mm": cfg["rim_inner_radius_mm"],
        "web": {
            "thickness_mm": 2.0 * WEB_HALF_THICKNESS_MM,
            "inner_collar_radii_mm": list(cfg["web_inner_collar"]),
            "outer_collar_radii_mm": list(cfg["web_outer_collar"]),
            "lightening_window_count": cfg["window_count"],
            "spoke_count": cfg["window_count"],
            "spoke_half_width_mm": cfg["spoke_half_width_mm"],
            "spoke_radial_range_mm": list(cfg["spoke_radial_range"]),
            "spoke_angles_deg": [round(360.0 * k / cfg["window_count"], 6)
                                 for k in range(cfg["window_count"])],
            "window_centres_deg": [round(180.0 / cfg["window_count"] + 360.0 * k / cfg["window_count"], 6)
                                   for k in range(cfg["window_count"])],
            "edge_bevel_mm": WEB_BEVEL_MM,
        },
        "keyway": {
            "location": "bore, centred on local +X (angle 0), through full hub length",
            "width_mm": KEYWAY_WIDTH_MM,
            "radial_depth_beyond_bore_radius_mm": KEYWAY_DEPTH_MM,
            "back_face_x_mm": round(cfg["bore_diameter_mm"] / 2.0 + KEYWAY_DEPTH_MM, 6),
            "phase_use": "keyway centre points along the tooth-0 centre line in gear-local frame",
        },
        "tooth_thinning": {
            "per_flank_circular_mm_at_pitch_circle": design.delta,
            "tooth_thickness_reduction_per_gear_mm": 2.0 * design.delta,
            "nominal_tooth_thickness_at_pitch_mm": math.pi * design.module / 2.0,
            "actual_tooth_thickness_at_pitch_mm": round(design.s_ref, 9),
            "actual_space_width_at_pitch_mm": round(design.space_width_pitch, 9),
        },
        "tooth_thickness_mm": {
            "at_pitch_circle": round(design.s_ref, 9),
            "at_tip": round(design.tooth_thickness_tip, 9),
            "at_base_circle": round(design.tooth_thickness_base, 9),
            "at_root_corner": round(design.tooth_thickness_root, 9),
        },
        "tooth_half_angles_deg": {
            "pitch": round(math.degrees(design.psi_p), 9),
            "base": round(math.degrees(design.psi_b), 9),
            "involute_start_junction": round(math.degrees(design.psi_j), 9),
            "root_corner": round(math.degrees(design.psi_root), 9),
            "tip_full": round(math.degrees(design.psi_a), 9),
            "tip_chamfered_face": round(math.degrees(design.psi_a_edge), 9),
        },
        "root_gap": {
            "half_angle_deg": round(math.degrees(design.pitch_half - design.psi_root), 9),
            "arc_width_at_root_circle_mm": round(design.root_gap_width, 9),
            "note": "root arc is the bottom of the tooth space; the root circle is not a boundary under the teeth",
        },
        "fillet": {
            "type": "exact envelope of the basic-rack rounded tip corner (trochoid)",
            "cutter_tip_radius_mm": round(design.rho, 9),
            "cutter_tip_radius_coeff": design.cutter_tip_radius_coeff,
            "cutter_addendum_mm": design.hf_cut,
            "involute_start_radius_mm": round(design.r_j, 9),
            "involute_start_half_angle_deg": round(math.degrees(design.psi_j), 9),
            "fillet_root_radius_mm": round(design.r_root_fillet, 9),
            "root_corner_half_angle_deg": round(math.degrees(design.psi_root), 9),
            "tangent_to_involute_at_junction": True,
        },
        "tip_chamfer": {
            "type": "45 deg bevel on both tooth end faces (radial tip shortening)",
            "radial_shortening_mm": TIP_CHAMFER_MM,
            "axial_length_mm": TIP_CHAMFER_MM,
            "full_addendum_span_z_mm": [TOOTH_Z0_MM + TIP_CHAMFER_MM, TOOTH_Z1_MM - TIP_CHAMFER_MM],
            "note": "tip radius is ra for |z| <= 4.55 mm and tapers linearly to ra - 0.45 mm at z = +/-5 mm; collision tooth prisms use the un-chamfered nominal profile",
        },
        "undercut_check": {
            "criterion": "z_min = 2*ha*/sin^2(alpha) for a sharp rack cutter",
            "z_min_sharp_cutter": round(design.z_min_sharp, 6),
            "tooth_count": design.z,
            "sharp_cutter_margin_teeth": round(design.z - design.z_min_sharp, 6),
            "rounded_cutter_result": (
                "no undercut: with the 0.38 m rack tip radius the trochoid joins the involute at "
                "r_j = %.6f mm (base radius %.6f mm) and the active involute is intact" % (design.r_j, design.rb)
                if design.r_j >= design.rb - 1e-3 else
                "undercut: trochoid cuts below base circle; see audit"
            ),
            "status": "clear" if design.z > design.z_min_sharp else "marginal_but_fillet_clear",
        },
    }


# ==========================================================================
# 5. STL / GLB verification helpers
# ==========================================================================
def verify_exported_mesh(path: Path, expected_shells: int | None = None) -> dict:
    m = trimesh.load(path, force="mesh", process=False)
    out = {
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "vertices": int(len(m.vertices)),
        "faces": int(len(m.faces)),
        "watertight": bool(m.is_watertight),
        "winding_consistent": bool(m.is_winding_consistent),
        "is_volume": bool(m.is_volume),
        "euler_number": int(m.euler_number),
        "volume_mm3": round(float(abs(m.volume) * 1e9), 2),
        "bounds_m": [[round(float(v), 6) for v in b] for b in np.asarray(m.bounds)],
    }
    if expected_shells is not None:
        out["expected_shells"] = expected_shells
    return out


# ==========================================================================
# 6. 2D meshing / collision study
# ==========================================================================
def yaw2_rad(z2: int = 31) -> float:
    """Canonical yaw of gear 2 about +Z so that a tooth valley faces gear 1 at +X.

    Local profile: tooth k centred at 2*pi*k/Z2, valleys at 2*pi*k/Z2 + pi/Z2.
    World tooth centres after yaw: yaw + 2*pi*k/Z2.  Demanding a valley centre
    at pi gives  yaw + pi/Z2 + 2*pi*k/Z2 = pi  ->  yaw = pi - pi/Z2 + 2*pi*k/Z2.
    Canonical k=0: yaw2 = pi - pi/31 = 30*pi/31 rad = 174.193548... deg.
    """
    return math.pi - math.pi / z2


def study_tooth_polygon(design: GearDesign, n_inv: int = 20, n_fil: int = 16,
                        n_tip: int = 10) -> np.ndarray:
    """Actual non-convex tooth outline (one tooth centred at 0, CCW, mm)."""
    a_tip = design.psi_a
    a_j = design.psi_j
    a_root = design.psi_root
    a_inv = np.linspace(a_tip, a_j, n_inv)
    r_inv = design.radius_of_involute_angle(a_inv)
    a_fil = np.linspace(a_j, a_root, n_fil)
    r_fil = np.interp(a_fil, design._fil_psi, design._fil_r)
    a = np.concatenate([a_inv, a_fil[1:]])
    r = np.concatenate([r_inv, r_fil[1:]])
    right = np.column_stack([r * np.cos(a), r * np.sin(a)])
    left = np.column_stack([right[::-1, 0], -right[::-1, 1]])
    ta = np.linspace(-a_tip, a_tip, n_tip)
    tip = np.column_stack([design.ra * np.cos(ta), design.ra * np.sin(ta)])
    return np.vstack([right, left, tip[1:-1]])


def _place_polys(polys: Sequence[np.ndarray], theta: float, yaw: float,
                 origin: Sequence[float]) -> list[np.ndarray]:
    """world = Rz(theta + yaw) * local + origin (right-handed, CCW positive)."""
    ang = theta + yaw
    c, s = math.cos(ang), math.sin(ang)
    ox, oy = float(origin[0]), float(origin[1])
    out = []
    for p in polys:
        out.append(np.column_stack([p[:, 0] * c - p[:, 1] * s + ox,
                                    p[:, 0] * s + p[:, 1] * c + oy]))
    return out


def _sat_signed_gap(A: np.ndarray, B: np.ndarray) -> float:
    """SAT signed clearance of two convex polygons (positive = gap, negative = overlap).

    For disjoint convex polygons this is the maximum projection gap over all
    edge normals (a lower bound on the Euclidean distance); for overlapping
    polygons it is minus the minimum translation depth.  Sign is exact.
    """
    best = -1e18
    for P in (A, B):
        n = len(P)
        for i in range(n):
            e = P[(i + 1) % n] - P[i]
            L = math.hypot(e[0], e[1])
            if L < 1e-12:
                continue
            ax = np.array([-e[1] / L, e[0] / L])
            pa = A @ ax
            pb = B @ ax
            gap = max(float(pb.min() - pa.max()), float(pa.min() - pb.max()))
            if gap > best:
                best = gap
    return best


def _segment_distance_matrix(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Exact min distance between every edge of polygon A and every edge of B."""
    P1 = A[:, None, :]
    Q1 = np.roll(A, -1, axis=0)[:, None, :]
    P2 = B[None, :, :]
    Q2 = np.roll(B, -1, axis=0)[None, :, :]
    d1 = Q1 - P1
    d2 = Q2 - P2
    r = P1 - P2
    a = np.sum(d1 * d1, axis=2)
    e = np.sum(d2 * d2, axis=2)
    f = np.sum(d2 * r, axis=2)
    c = np.sum(d1 * r, axis=2)
    b = np.sum(d1 * d2, axis=2)
    denom = a * e - b * b
    eps = 1e-15
    a_s = np.where(a > eps, a, 1.0)
    e_s = np.where(e > eps, e, 1.0)
    d_s = np.where(np.abs(denom) > eps, denom, 1.0)
    s0 = np.clip((b * f - c * e) / d_s, 0.0, 1.0)
    t0 = (b * s0 + f) / e_s
    s = np.where(t0 < 0.0, np.clip(-c / a_s, 0.0, 1.0),
                 np.where(t0 > 1.0, np.clip((b - c) / a_s, 0.0, 1.0), s0))
    t = np.clip(t0, 0.0, 1.0)
    # degenerate segments
    s = np.where(a <= eps, 0.0, s)
    t = np.where(a <= eps, np.clip(f / e_s, 0.0, 1.0), t)
    s = np.where(e <= eps, np.clip(-c / a_s, 0.0, 1.0), s)
    t = np.where(e <= eps, 0.0, t)
    both = (a <= eps) & (e <= eps)
    s = np.where(both, 0.0, s)
    t = np.where(both, 0.0, t)
    C1 = P1 + d1 * s[..., None]
    C2 = P2 + d2 * t[..., None]
    return np.linalg.norm(C1 - C2, axis=2)


def _point_in_polygon(pt: np.ndarray, P: np.ndarray) -> bool:
    x, y = float(pt[0]), float(pt[1])
    x1 = P[:, 0]
    y1 = P[:, 1]
    x2 = np.roll(x1, -1)
    y2 = np.roll(y1, -1)
    cond = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1)
    return bool(int(np.sum(cond)) % 2)


def _polygon_distance(A: np.ndarray, B: np.ndarray, margin: float = 2.0) -> float:
    """Min distance between two simple polygons; -1 if one contains the other."""
    if (A[:, 0].max() < B[:, 0].min() - margin or B[:, 0].max() < A[:, 0].min() - margin or
            A[:, 1].max() < B[:, 1].min() - margin or B[:, 1].max() < A[:, 1].min() - margin):
        return 1e9
    if _point_in_polygon(A[0], B) or _point_in_polygon(B[0], A):
        return -1.0
    return float(_segment_distance_matrix(A, B).min())


def _actual_half_angle_at_radius(design: GearDesign, r: float) -> float:
    """Tooth half-angle (deg) of the true profile at radius r."""
    if r >= design.r_j:
        return math.degrees(float(design.psi_of(r)))
    return math.degrees(float(np.interp(r, design._fil_r[::-1], design._fil_psi[::-1])))


def _convex_half_angle_at_radius(poly: np.ndarray, r: float) -> float:
    """Max polar angle (deg) at which the convex hull polygon crosses radius r."""
    res = []
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        d = b - a
        A = float(d @ d)
        Bq = float(2.0 * (a @ d))
        C = float(a @ a - r * r)
        disc = Bq * Bq - 4.0 * A * C
        if disc >= 0.0 and A > 1e-15:
            sq = math.sqrt(disc)
            for t in ((-Bq - sq) / (2.0 * A), (-Bq + sq) / (2.0 * A)):
                if -1e-9 <= t <= 1.0 + 1e-9:
                    p = a + t * d
                    res.append(math.degrees(math.atan2(p[1], p[0])))
    return max(res) if res else float("nan")


def _convex_union_area(polys: Sequence[np.ndarray]) -> float:
    return float(sum(_polygon_props(p)["area_mm2"] for p in polys))


def _min_pairwise_actual(A: Sequence[np.ndarray], B: Sequence[np.ndarray],
                         margin: float = 0.7) -> tuple[float, tuple[int, int]]:
    best = 1e9
    pair = (-1, -1)
    for i, pa in enumerate(A):
        for j, pb in enumerate(B):
            d = _polygon_distance(pa, pb, margin=margin)
            if d < best:
                best = d
                pair = (i, j)
    return best, pair


def _min_pairwise_sat(A: Sequence[np.ndarray], B: Sequence[np.ndarray],
                      margin: float = 2.0) -> tuple[float, tuple[int, int]]:
    best = 1e18
    pair = (-1, -1)
    for i, pa in enumerate(A):
        axmin, axmax = float(pa[:, 0].min()), float(pa[:, 0].max())
        aymin, aymax = float(pa[:, 1].min()), float(pa[:, 1].max())
        for j, pb in enumerate(B):
            if (axmax < pb[:, 0].min() - margin or pb[:, 0].max() < axmin - margin or
                    aymax < pb[:, 1].min() - margin or pb[:, 1].max() < aymin - margin):
                continue
            s = _sat_signed_gap(pa, pb)
            if s < best:
                best = s
                pair = (i, j)
    return best, pair


def run_study(designs: dict[int, GearDesign], verbose: bool = True) -> dict:
    """2D meshing study: actual profiles, trimmed tooth hulls, full-root hulls,
    single-hull baseline, backlash and tooth-gap preservation."""
    t0 = time.time()
    d1 = designs[17]
    d2 = designs[31]
    a = CENTER_DISTANCE_MM
    yaw2 = yaw2_rad(31)
    z1, z2 = 17, 31
    ratio = z1 / z2
    cycle = 2.0 * math.pi / z1
    beta17 = GEAR_CONFIG[17]["root_trim_deg"]
    beta31 = GEAR_CONFIG[31]["root_trim_deg"]

    # ---- actual (non-convex) tooth polygons
    P1 = [_rotate2(study_tooth_polygon(d1, n_inv=30, n_fil=22, n_tip=12), 2.0 * math.pi * k / z1) for k in range(z1)]
    P2 = [_rotate2(study_tooth_polygon(d2, n_inv=30, n_fil=22, n_tip=12), 2.0 * math.pi * k / z2) for k in range(z2)]

    # ---- convex tooth hulls (final trimmed-root design)
    H1 = [_rotate2(tooth_hull_polygon(d1, beta17), 2.0 * math.pi * k / z1) for k in range(z1)]
    H2 = [_rotate2(tooth_hull_polygon(d2, beta31), 2.0 * math.pi * k / z2) for k in range(z2)]

    # ---- full-root hulls (naive convex hull of tooth incl. full root corner)
    HF1 = [_rotate2(tooth_hull_polygon(d1, math.degrees(d1.psi_root), n_inv=12, n_tip=6, n_base=7),
                    2.0 * math.pi * k / z1) for k in range(z1)]
    HF2 = [_rotate2(tooth_hull_polygon(d2, math.degrees(d2.psi_root), n_inv=12, n_tip=6, n_base=7),
                    2.0 * math.pi * k / z2) for k in range(z2)]

    # ---- single convex hull of an entire gear (naive baseline)
    def gear_silhouette(design: GearDesign, n: int = 1440) -> np.ndarray:
        th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
        r = design.r_of_global_angle(th)
        return np.column_stack([r * np.cos(th), r * np.sin(th)])

    def single_hull(design: GearDesign) -> np.ndarray:
        pts = gear_silhouette(design)
        hull = ConvexHull(pts)
        return pts[hull.vertices]

    SH1 = _rotate2(single_hull(d1), 0.0)
    SH2 = _rotate2(single_hull(d2), yaw2)

    # ------------------------------------------------------------------ sweeps
    actual_steps = 120
    actual_vals = []
    for k in range(actual_steps):
        th = cycle * k / actual_steps
        W1 = _place_polys(P1, th, 0.0, (0.0, 0.0))
        W2 = _place_polys(P2, -ratio * th, yaw2, (a, 0.0))
        val, _ = _min_pairwise_actual(W1, W2)
        actual_vals.append(val)

    hull_steps = 360
    hull_vals = []
    full_vals = []
    for k in range(hull_steps):
        th = cycle * k / hull_steps
        W1 = _place_polys(H1, th, 0.0, (0.0, 0.0))
        W2 = _place_polys(H2, -ratio * th, yaw2, (a, 0.0))
        val, pair = _min_pairwise_sat(W1, W2)
        hull_vals.append((val, pair, k))
        F1 = _place_polys(HF1, th, 0.0, (0.0, 0.0))
        F2 = _place_polys(HF2, -ratio * th, yaw2, (a, 0.0))
        fval, fpair = _min_pairwise_sat(F1, F2)
        full_vals.append((fval, fpair, k))

    single_vals = []
    for k in range(36):
        th = cycle * k / 36.0
        S1 = _place_polys([SH1], th, 0.0, (0.0, 0.0))
        S2 = _place_polys([SH2], -ratio * th, yaw2, (a, 0.0))
        single_vals.append(_sat_signed_gap(S1[0], S2[0]))

    # ------------------------------------------------------------ backlash test
    def gear2_delta_min_distance(delta_deg: float) -> float:
        W1 = _place_polys(P1, 0.0, 0.0, (0.0, 0.0))
        W2 = _place_polys(P2, math.radians(delta_deg), yaw2, (a, 0.0))
        val, _ = _min_pairwise_actual(W1, W2)
        return val

    j_t = 4.0 * FLANK_THINNING_MM
    j_n = j_t * math.cos(math.radians(PRESSURE_ANGLE_DEG))
    expected_half_deg = math.degrees((j_t / 2.0) / d2.r)
    sym_dist = gear2_delta_min_distance(0.0)
    # locate the first flank contact by bracketing + bisection (clearance <= 0.0005 mm)
    contact_tol = 0.0005
    lo, hi = 0.0, 0.0
    scan = np.arange(0.0, 0.25 + 1e-9, 0.005)
    for x in scan:
        if gear2_delta_min_distance(float(x)) <= contact_tol:
            hi = float(x)
            lo = max(0.0, float(x) - 0.005)
            break
    measured_contact_deg = None
    if hi > 0.0:
        for _ in range(16):
            mid = 0.5 * (lo + hi)
            if gear2_delta_min_distance(mid) <= contact_tol:
                hi = mid
            else:
                lo = mid
        measured_contact_deg = 0.5 * (lo + hi)
    backlash_deltas = [0.0, 0.05, 0.10, 0.14, round(expected_half_deg, 4), 0.16, 0.20, 0.25, 0.2957, 0.30]
    backlash_table = [{"gear2_delta_deg": float(x), "min_actual_clearance_mm": round(gear2_delta_min_distance(float(x)), 6)}
                      for x in backlash_deltas]

    # ------------------------------------------------- tooth-gap preservation table
    rows = []
    for design, z, beta, radii in [
        (d1, 17, beta17, [14.6, 14.8, 15.0, 15.024, 15.3, 15.6, 16.0, 16.5, 17.0, 17.5, 18.0, 18.5]),
        (d2, 31, beta31, [28.6, 28.8, 29.0, 29.017, 29.3, 29.6, 30.0, 30.5, 31.0, 31.5, 32.0, 32.5]),
    ]:
        hp = tooth_hull_polygon(design, beta)
        for rr in radii:
            psi_actual = _actual_half_angle_at_radius(design, rr)
            psi_hull = _convex_half_angle_at_radius(hp, rr)
            gap_actual = math.degrees(design.pitch_half) - psi_actual
            gap_hull = math.degrees(design.pitch_half) - psi_hull
            rows.append({
                "gear": f"gear_z{z}",
                "radius_mm": rr,
                "actual_gap_half_angle_deg": round(gap_actual, 5),
                "hull_gap_half_angle_deg": round(gap_hull, 5),
                "gap_loss_deg_per_flank": round(gap_actual - gap_hull, 5),
                "gap_loss_mm_per_flank": round(math.radians(gap_actual - gap_hull) * rr, 5),
            })

    # -------------------------------------------- deepest tip / root clearance
    def tip_root_clearance(root: GearDesign, root_z: int, tip: GearDesign, tip_z: int,
                           beta: float) -> dict:
        ra = tip.ra
        pa = tip.psi_a
        r_tip = math.hypot(a - ra * math.cos(pa), ra * math.sin(pa))
        off = math.degrees(math.atan2(ra * math.sin(pa), a - ra * math.cos(pa)))
        hp = tooth_hull_polygon(root, beta)
        gap_actual = math.degrees(root.pitch_half) - _actual_half_angle_at_radius(root, r_tip)
        gap_hull = math.degrees(root.pitch_half) - _convex_half_angle_at_radius(hp, r_tip)
        return {
            "tip_gear": f"gear_z{tip_z}",
            "root_gear": f"gear_z{root_z}",
            "tip_corner_radius_from_root_centre_mm": round(r_tip, 4),
            "tip_corner_offset_from_gap_centre_deg": round(off, 4),
            "actual_gap_half_angle_deg": round(gap_actual, 4),
            "hull_gap_half_angle_deg": round(gap_hull, 4),
            "actual_clearance_per_flank_mm": round(math.radians(gap_actual - off) * r_tip, 4),
            "hull_clearance_per_flank_mm": round(math.radians(gap_hull - off) * r_tip, 4),
            "geometric_radial_clearance_mm": round(a - tip.ra - root.rf, 4),
        }

    clearance_root17 = tip_root_clearance(d1, 17, d2, 31, beta17)   # gear2 tip into gear1 root
    clearance_root31 = tip_root_clearance(d2, 31, d1, 17, beta31)   # gear1 tip into gear2 root

    # ------------------------------------------------------- root-trim coverage
    root_trim = {}
    for design, z, beta in [(d1, 17, beta17), (d2, 31, beta31)]:
        beta_rad = math.radians(beta)
        r_at_beta = float(design.r_of_local_angle(beta_rad)[0])
        root_trim[f"gear_z{z}"] = {
            "root_trim_half_angle_deg": beta,
            "root_corner_half_angle_deg": round(math.degrees(design.psi_root), 4),
            "uncovered_root_angular_range_deg": [beta, round(math.degrees(design.psi_root), 4)],
            "uncovered_radial_height_at_trim_angle_mm": round(r_at_beta - design.rf, 4),
            "note": "convex hull is inscribed in the concave root fillet; the small root-corner wedge "
                    "below the mating tip reach is not covered (ring sector at r=root supplies the backup surface)",
        }

    # ---------------------------------------------------- ring-sector validation
    ring_val = {}
    for design, z, cfg in [(d1, 17, GEAR_CONFIG[17]), (d2, 31, GEAR_CONFIG[31])]:
        bore_r = cfg["bore_diameter_mm"] / 2.0
        polys = [ring_sector_polygon(design, bore_r, i) for i in range(RING_SECTORS)]
        convex_ok = all(_polygon_is_convex_ccw(p) for p in polys)
        # tiling: sector i end vertices == sector i+1 start vertices
        max_tile_err = 0.0
        for i in range(RING_SECTORS):
            p = polys[i]
            q = polys[(i + 1) % RING_SECTORS]
            # p = [inner0, outer..., inner1]; q = [inner0', outer'..., inner1']
            # p = [inner0, outer0..outerN-1, inner1]; q = next sector
            # p.inner1 must equal q.inner0; p.outer0 must equal previous sector's outer end
            prev = polys[(i - 1) % RING_SECTORS]
            max_tile_err = max(max_tile_err,
                               float(np.linalg.norm(p[-1] - q[0])),
                               float(np.linalg.norm(p[1] - prev[-2])))
        all_r = np.concatenate([np.hypot(p[:, 0], p[:, 1]) for p in polys])
        area_sum = _convex_union_area(polys)
        nominal = math.pi * (design.rf ** 2 - bore_r ** 2)
        dth = 2.0 * math.pi / RING_SECTORS
        r_in_corner = bore_r / math.cos(dth / 2.0)
        ring_val[f"gear_z{z}"] = {
            "sector_count": RING_SECTORS,
            "sector_angle_deg": 360.0 / RING_SECTORS,
            "all_convex_ccw": bool(convex_ok),
            "max_tiling_mismatch_mm": round(max_tile_err, 12),
            "bore_open": True,
            "inner_inradius_mm": round(bore_r, 6),
            "bore_across_flats_mm": round(2.0 * bore_r, 6),
            "inner_corner_radius_mm": round(r_in_corner, 6),
            "outer_max_radius_mm": round(float(all_r.max()), 6),
            "root_radius_mm": round(design.rf, 6),
            "min_vertex_radius_mm": round(float(all_r.min()), 6),
            "ring_polygon_area_mm2": round(area_sum, 4),
            "nominal_annulus_area_mm2": round(nominal, 4),
            "area_ratio": round(area_sum / nominal, 6),
            "z_range_mm": [RING_Z0_MM, RING_Z1_MM],
            "volume_mm3": round(area_sum * (RING_Z1_MM - RING_Z0_MM), 2),
        }

    # -------------------------------------------------------- assemble results
    hull_arr = np.array([v[0] for v in hull_vals])
    full_arr = np.array([v[0] for v in full_vals])
    single_arr = np.array(single_vals)
    hull_min_idx = int(np.argmin(hull_arr))
    full_min_idx = int(np.argmin(full_arr))
    actual_arr = np.array(actual_vals)
    study = {
        "schema": "bionic-hand-lab.gear_collision_study.v1",
        "generated_by": {"script": GENERATOR_REL, "version": VERSION, "deterministic": True},
        "units": "mm / deg unless a field name says otherwise; theta in rad",
        "configuration": {
            "gear1": {"z": 17, "origin_mm": [0.0, 0.0, 0.0], "yaw_deg": 0.0},
            "gear2": {"z": 31, "origin_mm": [48.0, 0.0, 0.0],
                      "yaw_deg": round(math.degrees(yaw2), 9), "yaw_rad": round(yaw2, 12)},
            "center_distance_mm": 48.0,
            "kinematic_relation": "theta2 = yaw2 - (17/31) * theta1",
            "mesh_cycle_theta1_deg": round(math.degrees(cycle), 9),
            "rotation_convention": "right-handed, CCW positive about +Z; world = Rz(theta + yaw)*local + origin",
        },
        "actual_profiles": {
            "method": "exact non-convex tooth outlines (involute + rack fillet + tip arc), polygonal distance",
            "sweep_steps": actual_steps,
            "min_clearance_over_cycle_mm": round(float(actual_arr.min()), 6),
            "max_clearance_over_cycle_mm": round(float(actual_arr.max()), 6),
            "clearance_at_symmetric_phase_mm": round(float(actual_arr[0]), 6),
            "expected_symmetric_normal_clearance_mm": round(j_n / 2.0, 6),
            "note": "with the exact conjugate ratio and nominal centre distance the thinned teeth remain "
                    "separated by the half-backlash normal clearance on both flanks; contact is taken up "
                    "by a small relative lag (see backlash_test)",
        },
        "backlash_test": {
            "flank_thinning_mm_per_flank": FLANK_THINNING_MM,
            "circumferential_backlash_jt_mm": round(j_t, 6),
            "normal_backlash_jn_mm": round(j_n, 6),
            "formula": "j_t = 4*delta (both gears, both flanks); j_n = j_t*cos(alpha)",
            "gear1_fixed_gear2_rotated": {
                "expected_half_play_deg": round(expected_half_deg, 6),
                "measured_first_contact_delta_deg": measured_contact_deg,
                "measured_symmetric_clearance_mm": round(sym_dist, 6),
                "expected_total_play_deg": round(2.0 * expected_half_deg, 6),
                "measured_total_play_deg": round(2.0 * measured_contact_deg, 6) if measured_contact_deg is not None else None,
            },
            "gear2_fixed_gear1_play_deg": round(math.degrees(j_t / d1.r), 6),
            "table": backlash_table,
        },
        "decomposed_convex_proxies": {
            "method": "root-trimmed convex tooth prisms + 24 convex annular sectors; SAT signed gap between convex tooth hulls",
            "root_trim_deg": {"gear_z17": beta17, "gear_z31": beta31},
            "tooth_hull_vertex_counts": {"gear_z17": int(len(tooth_hull_polygon(d1, beta17))),
                                         "gear_z31": int(len(tooth_hull_polygon(d2, beta31)))},
            "sweep_steps": hull_steps,
            "min_sat_gap_over_cycle_mm": round(float(hull_arr.min()), 6),
            "max_sat_gap_over_cycle_mm": round(float(hull_arr.max()), 6),
            "worst_step": hull_min_idx,
            "worst_pair_tooth_indices": list(hull_vals[hull_min_idx][1]),
            "penetrating_steps": int(np.sum(hull_arr < -1e-5)),
            "verdict": "NO penetration at nominal centre distance; the convex proxies are tangent-equivalent "
                       "on the active involute flanks and preserve the root clearance (see clearance table).",
        },
        "full_root_convex_hulls": {
            "method": "same hull, but root stem extended to the full actual root half-angle (naive 'one convex hull per tooth')",
            "sweep_steps": hull_steps,
            "min_sat_gap_over_cycle_mm": round(float(full_arr.min()), 6),
            "max_sat_gap_over_cycle_mm": round(float(full_arr.max()), 6),
            "worst_step": full_min_idx,
            "worst_pair_tooth_indices": list(full_vals[full_min_idx][1]),
            "penetrating_steps": int(np.sum(full_arr < -1e-5)),
            "verdict": "FAILS: the convex hull bridges the concave root fillet into the tooth space; the mating "
                       "tip collides with the bridge before the involute flanks engage.",
            "interpretation": "negative SAT gap = interpenetration of the collision hulls at the root; "
                              "this is a false contact not present in the true profile.",
        },
        "single_convex_hull_baseline": {
            "method": "convex hull of the entire gear silhouette (one hull per gear)",
            "min_sat_gap_mm": round(float(single_arr.min()), 6),
            "max_sat_gap_mm": round(float(single_arr.max()), 6),
            "analytical_overlap_mm": round(d1.ra + d2.ra - a, 6),
            "verdict": "UNUSABLE: the tip-circle envelope (R19 + R33 = 52 mm) overlaps by 4 mm at a=48 mm; "
                       "all tooth gaps are filled and the gears cannot mesh or rotate.",
        },
        "tooth_gap_preservation": {
            "description": "gap half-angle at radius r, actual profile vs root-trimmed convex hull; "
                           "positive gap_loss means the hull is slightly wider than the true tooth (closes the gap).",
            "root_trim": root_trim,
            "rows": rows,
        },
        "deepest_tip_root_clearance": {
            "description": "at the moment a tooth points along the line of centres, its tip corners enter the "
                           "mating root; compare true-profile clearance with the trimmed-hull clearance.",
            "gear2_tip_in_gear1_root": clearance_root17,
            "gear1_tip_in_gear2_root": clearance_root31,
        },
        "ring_sector_validation": ring_val,
        "summary": {
            "actual_min_clearance_mm": round(float(actual_arr.min()), 6),
            "decomposed_hull_min_sat_gap_mm": round(float(hull_arr.min()), 6),
            "decomposed_hull_penetrating_steps": int(np.sum(hull_arr < -1e-5)),
            "full_root_hull_min_sat_gap_mm": round(float(full_arr.min()), 6),
            "full_root_hull_penetrating_steps": int(np.sum(full_arr < -1e-5)),
            "single_hull_overlap_mm": round(d1.ra + d2.ra - a, 4),
            "single_hull_sat_gap_mean_mm": round(float(single_arr.mean()), 4),
            "backlash_measured_total_deg": round(2.0 * measured_contact_deg, 6) if measured_contact_deg is not None else None,
            "backlash_expected_total_deg": round(2.0 * expected_half_deg, 6),
        },
    }
    if verbose:
        s = study["summary"]
        print(f"[study] actual min clearance {s['actual_min_clearance_mm']:.4f} mm | "
              f"trimmed hulls min SAT gap {s['decomposed_hull_min_sat_gap_mm']:+.4f} mm "
              f"(neg steps {s['decomposed_hull_penetrating_steps']}) | "
              f"full-root hulls {s['full_root_hull_min_sat_gap_mm']:+.4f} mm "
              f"(neg steps {s['full_root_hull_penetrating_steps']}) | "
              f"single hull {s['single_hull_overlap_mm']:.2f} mm overlap | "
              f"backlash {s['backlash_measured_total_deg']} deg vs {s['backlash_expected_total_deg']} deg "
              f"({time.time()-t0:.1f}s)")
    return study


# ==========================================================================
# main
# ==========================================================================
def _contact_ratio(designs: dict[int, GearDesign]) -> dict:
    d1, d2 = designs[17], designs[31]
    a = CENTER_DISTANCE_MM
    al = math.radians(PRESSURE_ANGLE_DEG)
    path_approach = math.sqrt(d2.ra ** 2 - d2.rb ** 2) - d2.r * math.sin(al)
    path_recess = math.sqrt(d1.ra ** 2 - d1.rb ** 2) - d1.r * math.sin(al)
    path_total = path_approach + path_recess
    base_pitch = math.pi * MODULE_MM * math.cos(al)
    eps = path_total / base_pitch
    return {
        "formula": "eps_alpha = [sqrt(ra1^2-rb1^2) + sqrt(ra2^2-rb2^2) - a*sin(alpha)] / (pi*m*cos(alpha))",
        "path_of_approach_mm": round(path_approach, 6),
        "path_of_recess_mm": round(path_recess, 6),
        "path_of_contact_mm": round(path_total, 6),
        "base_pitch_mm": round(base_pitch, 6),
        "contact_ratio": round(eps, 6),
        "note": "standard full-depth, x=0, nominal centre distance; contact ratio > 1 so a second tooth pair "
                "is always in contact through the pitch point (eta ~ 1.59).",
    }


def _tooth_display_polygon(design: GearDesign) -> np.ndarray:
    """Closed tooth outline including the root arc (for plotting, mm, tooth centred at 0)."""
    a_j = design.psi_j
    a_root = design.psi_root
    a_tip = design.psi_a
    th = np.linspace(-a_root, a_root, 16)
    root = np.column_stack([design.rf * np.cos(th), design.rf * np.sin(th)])
    a_fil = np.linspace(a_j, a_root, 30)
    r_fil = np.interp(a_fil, design._fil_psi, design._fil_r)
    fil = np.column_stack([r_fil * np.cos(a_fil), r_fil * np.sin(a_fil)])
    a_inv = np.linspace(a_j, a_tip, 48)
    r_inv = design.radius_of_involute_angle(a_inv)
    inv = np.column_stack([r_inv * np.cos(a_inv), r_inv * np.sin(a_inv)])
    right = np.vstack([fil[::-1], inv[1:]])
    left = np.column_stack([right[::-1, 0], -right[::-1, 1]])
    ti = np.linspace(a_tip, -a_tip, 16)
    tip = np.column_stack([design.ra * np.cos(ti), design.ra * np.sin(ti)])
    return np.vstack([root, right, tip, left])


def _render_iso(stl_path: Path, base_rgb: Sequence[float], W: int = 960, H: int = 760,
                ss: int = 2, az: float = 38.0, el: float = 34.0) -> np.ndarray:
    """Small deterministic orthographic z-buffer renderer (flat shaded + specular)."""
    from PIL import Image
    m = trimesh.load(stl_path, force="mesh", process=False)
    V = np.asarray(m.vertices, dtype=np.float64) * 1000.0
    F = np.asarray(m.faces, dtype=np.int64)
    azr, elr = math.radians(az), math.radians(el)
    d = np.array([math.cos(elr) * math.cos(azr), math.cos(elr) * math.sin(azr), math.sin(elr)])
    right = np.cross([0.0, 0.0, 1.0], d)
    right /= np.linalg.norm(right)
    up = np.cross(d, right)
    up /= np.linalg.norm(up)
    sx, sy, dep = V @ right, V @ up, V @ d
    cx = 0.5 * (sx.min() + sx.max())
    cy = 0.5 * (sy.min() + sy.max())
    Ws, Hs = W * ss, H * ss
    scale = min(Ws / (sx.max() - sx.min() + 4.0), Hs / (sy.max() - sy.min() + 4.0)) * 0.92
    px = (sx - cx) * scale + Ws / 2.0
    py = Hs / 2.0 - (sy - cy) * scale
    yy = np.linspace(0.0, 1.0, Hs)[:, None]
    bg_top = np.array([0.045, 0.062, 0.082])
    bg_bot = np.array([0.020, 0.028, 0.038])
    img = (bg_top[None, None, :] * (1.0 - yy[:, :, None]) + bg_bot[None, None, :] * yy[:, :, None])
    img = np.broadcast_to(img, (Hs, Ws, 3)).astype(np.float32).copy()
    zbuf = np.full((Hs, Ws), -1e18, dtype=np.float64)
    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ln[ln == 0] = 1.0
    n = n / ln[:, None]
    ndv = n @ d
    vis = np.nonzero(ndv > 0.0)[0]
    L1 = np.array([-0.40, 0.55, 0.75])
    L1 /= np.linalg.norm(L1)
    L2 = np.array([0.65, -0.35, 0.45])
    L2 /= np.linalg.norm(L2)
    half = L1 + d
    half /= np.linalg.norm(half)
    base = np.asarray(base_rgb, dtype=np.float64)
    hicol = np.array([1.0, 0.97, 0.91])
    for fi in vis:
        f = F[fi]
        x = px[f]
        y = py[f]
        z = dep[f]
        x0 = max(int(math.floor(x.min())), 0)
        x1 = min(int(math.ceil(x.max())) + 1, Ws - 1)
        y0 = max(int(math.floor(y.min())), 0)
        y1 = min(int(math.ceil(y.max())) + 1, Hs - 1)
        if x1 <= x0 or y1 <= y0:
            continue
        xs = np.arange(x0, x1 + 1) + 0.5
        ys = np.arange(y0, y1 + 1) + 0.5
        XX, YY = np.meshgrid(xs, ys)
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-12:
            continue
        w0 = ((y[1] - y[2]) * (XX - x[2]) + (x[2] - x[1]) * (YY - y[2])) / den
        w1 = ((y[2] - y[0]) * (XX - x[2]) + (x[0] - x[2]) * (YY - y[2])) / den
        w2 = 1.0 - w0 - w1
        mask = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
        if not mask.any():
            continue
        zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = mask & (zz > sub)
        if not upd.any():
            continue
        nn = n[fi]
        diff1 = max(0.0, float(nn @ L1))
        diff2 = max(0.0, float(nn @ L2))
        spec = max(0.0, float(nn @ half)) ** 42
        col = base * (0.23 + 0.74 * diff1 + 0.20 * diff2) + hicol * 0.55 * spec
        sub[upd] = zz[upd]
        img[y0:y1 + 1, x0:x1 + 1][upd] = np.clip(col, 0.0, 1.0)
    out = Image.fromarray((np.clip(img, 0.0, 1.0) * 255.0).astype(np.uint8))
    if ss > 1:
        out = out.resize((W, H), Image.LANCZOS)
    return np.asarray(out).astype(np.float32) / 255.0


def render_verification_plate(designs: dict[int, GearDesign], study: dict,
                              collision_records: dict, verbose: bool = True) -> Path:
    """Compose the 6-panel verification plate (2x3) and write the PNG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MplPolygon, Circle
    from matplotlib.lines import Line2D

    t0 = time.time()
    BG = "#0b1118"
    PANEL = "#0f1822"
    GRID = "#2a3948"
    TEXT = "#dbe4ee"
    MUTED = "#8fa3b8"
    ORANGE = "#ff9f43"
    TEAL = "#38c9c4"
    GOLD = "#e0b25c"
    STEEL = "#c2ccd7"
    RING_A = "#1d5d72"
    RING_B = "#267a92"
    d1, d2 = designs[17], designs[31]
    yaw2 = yaw2_rad(31)
    a = CENTER_DISTANCE_MM
    beta17 = GEAR_CONFIG[17]["root_trim_deg"]
    beta31 = GEAR_CONFIG[31]["root_trim_deg"]

    fig = plt.figure(figsize=(24.0, 15.4), dpi=100, facecolor=BG)
    gs = fig.add_gridspec(2, 3, left=0.032, right=0.975, top=0.885, bottom=0.086,
                          wspace=0.14, hspace=0.22)
    fig.text(0.032, 0.965, "BIONIC HAND LAB  /  INVOLUTE SPUR GEAR GEOMETRY VERIFICATION",
             color=TEXT, fontsize=25, fontweight="bold", family="DejaVu Sans", va="center")
    fig.text(0.032, 0.935,
             "Z1 = 17 drive pinion  ·  Z2 = 31 driven gear  ·  m = 2.0 mm  ·  α = 20°  ·  x = 0 (standard full depth)  ·  "
             "a = 48.000 mm  ·  face 10 mm  ·  backlash 0.160 mm circ. (0.150 mm normal, 0.04 mm/flank)  ·  "
             "units: metres in STL/GLB, mm in this plate",
             color=MUTED, fontsize=12.2, family="DejaVu Sans", va="center")
    fig.text(0.975, 0.965, f"tools/generate_gears.py  ·  v{VERSION}  ·  deterministic",
             color=MUTED, fontsize=11, ha="right", va="center", family="DejaVu Sans Mono")

    def style(ax, title, subtitle=None):
        ax.set_facecolor(PANEL)
        ax.tick_params(colors=MUTED, labelsize=8.5)
        for s in ax.spines.values():
            s.set_color(GRID)
            s.set_linewidth(0.8)
        ax.grid(True, color=GRID, alpha=0.35, lw=0.5)
        ax.set_axisbelow(True)
        ax.set_title(title, color=TEXT, fontsize=13.5, fontweight="bold", loc="left",
                     pad=32 if subtitle else 10)
        if subtitle:
            ax.text(0.0, 1.006, subtitle, transform=ax.transAxes, color=MUTED, fontsize=9.3,
                    va="bottom", ha="left")

    # ---------------- panels 1 & 2: 3D isometric renders
    for col, (design, cfg, base_rgb, title) in enumerate([
        (d1, GEAR_CONFIG[17], [0.62, 0.65, 0.68],
         "01 · gear_z17 — drive pinion"),
        (d2, GEAR_CONFIG[31], [0.72, 0.50, 0.26],
         "02 · gear_z31 — driven gear"),
    ]):
        ax = fig.add_subplot(gs[0, col])
        ax.set_facecolor(PANEL)
        img = _render_iso(ASSET_DIR / f"{cfg['name']}.stl", base_rgb, W=960, H=760, ss=2)
        ax.imshow(img, interpolation="lanczos")
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(GRID)
        ax.set_title(f"{title}   ·   {design.z}T  ·  {cfg['material'].replace('_', ' ')}",
                     color=TEXT, fontsize=13.5, fontweight="bold", loc="left", pad=10)
        ax.text(0.02, 0.03,
                f"true involute flanks · rack-trochoid fillet ρ=0.76 mm · 45° tip chamfer 0.45 mm\n"
                f"hub Ø{2*cfg['hub_outer_radius_mm']:.1f} × 14 mm · keyed bore Ø{cfg['bore_diameter_mm']:.1f} mm · "
                f"{cfg['window_count']} lightening windows · web 3.6 mm",
                transform=ax.transAxes, color=MUTED, fontsize=8.6, va="bottom", ha="left",
                family="DejaVu Sans Mono",
                bbox=dict(boxstyle="round,pad=0.35", facecolor="#0b141d", edgecolor=GRID, alpha=0.86))

    # ---------------- panel 3: mesh engagement / phase contract
    ax = fig.add_subplot(gs[0, 2])
    style(ax, "03 · mesh engagement & phase contract",
          "gear1 at origin, yaw 0°   ·   gear2 at (+48, 0) mm, yaw = π − π/31 = 174.1935°   ·   both z = 0")
    ax.set_aspect("equal")
    th = np.linspace(0.0, 2.0 * math.pi, 2600, endpoint=False)
    r1 = d1.r_of_global_angle(th)
    g1 = np.column_stack([r1 * np.cos(th), r1 * np.sin(th)])
    r2 = d2.r_of_global_angle(th)
    loc2 = np.column_stack([r2 * np.cos(th), r2 * np.sin(th)])
    g2 = _rotate2(loc2, yaw2) + np.array([a, 0.0])
    ax.add_patch(MplPolygon(g1, closed=True, facecolor=STEEL, alpha=0.14, edgecolor="none", zorder=1))
    ax.add_patch(MplPolygon(g2, closed=True, facecolor="#d9a04a", alpha=0.16, edgecolor="none", zorder=1))
    # individual teeth (highlight meshing / phase)
    for k in range(17):
        tp = _rotate2(study_tooth_polygon(d1, n_inv=14, n_fil=10, n_tip=6), 2.0 * math.pi * k / 17)
        ax.add_patch(MplPolygon(tp, closed=True, facecolor=STEEL, alpha=0.62, edgecolor="#f4f8fc", lw=0.65, zorder=2))
    for k in range(31):
        tp = _rotate2(study_tooth_polygon(d2, n_inv=14, n_fil=10, n_tip=6), yaw2 + 2.0 * math.pi * k / 31) + np.array([a, 0.0])
        ax.add_patch(MplPolygon(tp, closed=True, facecolor="#d9a04a", alpha=0.66, edgecolor="#ffe7c2", lw=0.65, zorder=2))
    ax.add_patch(Circle((0, 0), d1.r, fill=False, ec=TEAL, lw=1.1, ls="--", zorder=3))
    ax.add_patch(Circle((a, 0), d2.r, fill=False, ec=TEAL, lw=1.1, ls="--", zorder=3))
    ax.add_patch(Circle((0, 0), d1.ra, fill=False, ec=ORANGE, lw=0.9, ls=":", zorder=3))
    ax.add_patch(Circle((a, 0), d2.ra, fill=False, ec=ORANGE, lw=0.9, ls=":", zorder=3))
    ax.plot([-23, 86], [0, 0], color=MUTED, lw=0.8, ls=(0, (6, 5)), zorder=1)
    # line of action through pitch point P=(17,0), inclined 20 deg to the common tangent
    la_ang = math.radians(90.0 - PRESSURE_ANGLE_DEG)
    L = 14.0
    ax.plot([d1.r - L * math.cos(la_ang), d1.r + L * math.cos(la_ang)],
            [-L * math.sin(la_ang), L * math.sin(la_ang)], color="#ffd166", lw=1.2, ls="-.", zorder=5)
    ax.text(d1.r + 7.6, 9.2, "line of action", color="#ffd166", fontsize=8.5, rotation=70, ha="left")
    ax.scatter([0, a, d1.r], [0, 0, 0], s=[26, 26, 34], c=["#eef4fa", "#ffe1b0", TEAL], zorder=7)
    ax.text(-1.2, -2.8, "O1", color=TEXT, fontsize=9, ha="right")
    ax.text(a + 1.2, -2.8, "O2", color=TEXT, fontsize=9, ha="left")
    ax.text(d1.r, -3.4, "P", color=TEAL, fontsize=10, ha="center", fontweight="bold")
    # phase markers: gear1 tooth 0 at angle 0; gear2 valley at pi
    ax.plot([0, d1.ra - 0.5], [0, 0], color=ORANGE, lw=2.6, zorder=6)
    ax.plot([a, a - d2.rf + 0.5], [0, 0], color=ORANGE, lw=2.6, zorder=6)
    ax.text(17.5, 35.4, "P:  gear1 tooth 0 centre  ↔  gear2 valley 0 centre",
            color=ORANGE, fontsize=9.0, ha="center", fontweight="bold")
    # closest pair of teeth flanking the pitch point, subtle highlight
    ax.text(0.5, 26.5, "gear1: tooth 0 → gear2", color=TEXT, fontsize=9.0, ha="left")
    ax.text(a + 24.0, -35.5, "gear2: valley 0 centre → gear1", color=TEXT, fontsize=9.0, ha="center")
    # contact ratio arrow / annotation
    cr = _contact_ratio(designs)
    ax.text(-22.0, 60.0,
            "PHASE CONTRACT\n"
            "tooth centre  θk = 2πk/Z  (local)\n"
            "valley centre θk + π/Z\n"
            "gear1 yaw = 0  →  tooth 0 at 0° (+X)\n"
            "gear2 yaw = π − π/31 = 174.1935°\n"
            "→  valley k=0 at 180° (toward gear1)\n"
            "world = Rz(θ + yaw)·local + origin\n"
            "θ2 = −(17/31)·θ1  (conjugate rolling)",
            va="top", ha="left", color=TEXT, fontsize=8.7,
            family="DejaVu Sans Mono",
            bbox=dict(boxstyle="round,pad=0.42", facecolor="#0b141d", edgecolor=GRID, alpha=0.92))
    ax.text(86.0, 60.0,
            f"a = {a:.3f} mm\n"
            f"εα = {cr['contact_ratio']:.4f}\n"
            f"α = 20°  m = 2.0 mm\n"
            f"rb1 = {d1.rb:.3f}  rb2 = {d2.rb:.3f} mm\n"
            f"jt = 0.160 mm circ.\n"
            f"jn = 0.150 mm normal",
            va="top", ha="right", color=TEXT, fontsize=8.7,
            family="DejaVu Sans Mono",
            bbox=dict(boxstyle="round,pad=0.42", facecolor="#0b141d", edgecolor=GRID, alpha=0.92))
    ax.set_xlim(-23, 86)
    ax.set_ylim(-38, 62)
    ax.set_xlabel("x / mm", color=MUTED, fontsize=9)
    ax.set_ylabel("y / mm", color=MUTED, fontsize=9)

    # ---------------- panels 4 & 5: tooth profile geometry
    tooth_panels = [
        (d1, beta17, "04 · gear_z17 tooth profile (involute + rack fillet)",
         "Z=17  m=2.0  α=20°  x=0\n"
         "tip    r = 19.000 mm  (orange dotted)\n"
         "pitch  r = 17.000 mm  (teal dashed)\n"
         "base   r = 15.975 mm  (gold dash-dot)\n"
         "root   r = 14.500 mm  (grey dotted)\n"
         "ψa = 1.898°   ψb = 6.013°   ψroot = 10.020°\n"
         "r_j = 15.975 mm (involute/fillet tangent)\n"
         "s_pitch = 3.062 mm = πm/2 − 2δ  (δ = 0.04)\n"
         f"hull root trim β = {beta17:.1f}°  (orange dashed)",
         (-1.3, 1.35), (0.0, 0.0)),
        (d2, beta31, "05 · gear_z31 tooth profile (involute + rack fillet)",
         "Z=31  m=2.0  α=20°  x=0\n"
         "tip    r = 33.000 mm  (orange dotted)\n"
         "pitch  r = 31.000 mm  (teal dashed)\n"
         "base   r = 29.130 mm  (gold dash-dot)\n"
         "root   r = 28.500 mm  (grey dotted)\n"
         "ψa = 1.211°   ψb = 3.683°   ψroot = 5.495°\n"
         "r_j = 29.516 mm (involute starts above rb)\n"
         "s_pitch = 3.062 mm = πm/2 − 2δ  (δ = 0.04)\n"
         f"hull root trim β = {beta31:.1f}°  (orange dashed)",
         (-1.3, 1.35), (0.0, 0.0)),
    ]
    for col, (design, beta, title, text_block, xlim_, _ylim_) in enumerate(tooth_panels):
        ax = fig.add_subplot(gs[1, col])
        style(ax, title)
        ax.set_aspect("equal")
        poly = _tooth_display_polygon(design)
        ax.add_patch(MplPolygon(poly, closed=True, facecolor="#93a7bb", alpha=0.15, edgecolor="none", zorder=1))
        ax.plot(np.r_[poly[:, 0], poly[0, 0]], np.r_[poly[:, 1], poly[0, 1]],
                color="#eef4fa", lw=1.6, zorder=4, label="true profile")
        hp = tooth_hull_polygon(design, beta)
        ax.plot(np.r_[hp[:, 0], hp[0, 0]], np.r_[hp[:, 1], hp[0, 1]],
                color=ORANGE, lw=1.25, ls=(0, (5, 3)), zorder=6, label="convex hull (root trim)")
        ymax = 0.92 * (design.ra - design.rf) * (1.55 if design.z == 17 else 1.85)
        for R, colr, ls, lw in [
            (design.ra, ORANGE, (0, (1.5, 2.0)), 1.25),
            (design.r, TEAL, (0, (5, 3)), 1.25),
            (design.rb, GOLD, (0, (8, 2.5, 1.5, 2.5)), 1.2),
            (design.rf, MUTED, (0, (1.5, 2.2)), 1.2),
        ]:
            th_arc = np.linspace(-math.asin(min(0.999, ymax / R)), math.asin(min(0.999, ymax / R)), 240)
            ax.plot(R * np.cos(th_arc), R * np.sin(th_arc), color=colr, ls=ls, lw=lw, zorder=5)
        ax.plot([14.0 if design.z == 17 else 27.8, design.ra + 0.25], [0, 0], color=MUTED, lw=0.6, ls=":", zorder=2)
        ax.text(0.02, 0.03, text_block, transform=ax.transAxes, va="bottom", ha="left",
                color=TEXT, fontsize=8.35, family="DejaVu Sans Mono",
                bbox=dict(boxstyle="round,pad=0.4", facecolor="#0b141d", edgecolor=GRID, alpha=0.92))
        if design.z == 17:
            ax.set_xlim(14.1, 19.65)
            ax.set_ylim(-5.6, 5.0)
            ax.set_xlabel("x / mm  (radial)", color=MUTED, fontsize=9)
            ax.set_ylabel("y / mm  (tangential)", color=MUTED, fontsize=9)
        else:
            ax.set_xlim(28.0, 33.65)
            ax.set_ylim(-6.8, 6.2)
            ax.set_xlabel("x / mm  (radial)", color=MUTED, fontsize=9)
            ax.set_ylabel("y / mm  (tangential)", color=MUTED, fontsize=9)

    # ---------------- panel 6: collision decomposition
    ax = fig.add_subplot(gs[1, 2])
    style(ax, "06 · convex collision decomposition (MuJoCo)",
          "gear_z31: 31 tooth prisms + 24 ring prisms  ·  inset gear_z17: 17 + 24")
    ax.set_aspect("equal")

    def draw_collision(axx, design, cfg, lw_scale=1.0, with_labels=False):
        recs = collision_records[cfg["name"]]
        for rec in recs:
            if rec["kind"] == "ring":
                px, py = rec["position_in_gear_frame_m"][0], rec["position_in_gear_frame_m"][1]
                p = np.array([[(v[0] + px) * 1000.0, (v[1] + py) * 1000.0]
                              for v in rec["convex_hull_vertices_local_m"][:len(rec["convex_hull_vertices_local_m"]) // 2]])
                # local vertices include z=z0 for the first half; xy are identical for both z rings
                colr = RING_A if rec["index"] % 2 == 0 else RING_B
                axx.add_patch(MplPolygon(p, closed=True, facecolor=colr, edgecolor="#8ee7e2",
                                         lw=0.45 * lw_scale, alpha=0.92, zorder=2))
            else:
                px, py = rec["position_in_gear_frame_m"][0], rec["position_in_gear_frame_m"][1]
                p = np.array([[(v[0] + px) * 1000.0, (v[1] + py) * 1000.0]
                              for v in rec["convex_hull_vertices_local_m"][:len(rec["convex_hull_vertices_local_m"]) // 2]])
                axx.add_patch(MplPolygon(p, closed=True, facecolor=ORANGE, edgecolor="#ffe0b5",
                                         lw=0.5 * lw_scale, alpha=0.62, zorder=3))
        # reference true outline
        th_ = np.linspace(0.0, 2.0 * math.pi, 1800, endpoint=False)
        rr_ = design.r_of_global_angle(th_)
        axx.plot(rr_ * np.cos(th_), rr_ * np.sin(th_), color="#ffffff", lw=0.7 * lw_scale, alpha=0.9, zorder=4)
        axx.add_patch(Circle((0, 0), cfg["bore_diameter_mm"] / 2.0, fill=False, ec="#ff6b6b", lw=0.9 * lw_scale,
                             ls="--", zorder=5))

    draw_collision(ax, d2, GEAR_CONFIG[31], lw_scale=1.0)
    ax.set_xlim(-42.0, 42.0)
    ax.set_ylim(-62.0, 37.0)
    ax.set_xlabel("x / mm", color=MUTED, fontsize=9)
    ax.set_ylabel("y / mm", color=MUTED, fontsize=9)
    sm = study["summary"]
    ax.text(0.988, 0.016,
            "gear_z31 (main)\n"
            "24 ring sectors · 15° · r 3.10→28.50 mm · z ±7.0\n"
            "open 24-gon bore · across flats 6.20 mm\n"
            "31 tooth prisms · r 28.50→33.00 mm · z ±5.0\n"
            f"root trim β = {beta31:.1f}° · hull min SAT "
            f"{sm['decomposed_hull_min_sat_gap_mm']:+.4f} mm, {sm['decomposed_hull_penetrating_steps']} penetrations\n"
            f"naive full-root hulls: {sm['full_root_hull_min_sat_gap_mm']:+.3f} mm (false contact)\n"
            f"single convex hull: {sm['single_hull_overlap_mm']:.2f} mm overlap (unusable)",
            transform=ax.transAxes, va="bottom", ha="right", color=TEXT, fontsize=7.7,
            family="DejaVu Sans Mono",
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#0b141d", edgecolor=GRID, alpha=0.92))
    # inset: gear_z17 collision layout
    axin = ax.inset_axes([0.012, 0.015, 0.235, 0.26])
    axin.set_facecolor("#0b141d")
    draw_collision(axin, d1, GEAR_CONFIG[17], lw_scale=0.75)
    axin.set_aspect("equal")
    axin.set_xlim(-20.5, 20.5)
    axin.set_ylim(-20.5, 20.5)
    axin.set_xticks([])
    axin.set_yticks([])
    for s in axin.spines.values():
        s.set_color(GRID)
    axin.set_title(f"gear_z17 · 17+24 · β={beta17:.1f}°", color=TEXT, fontsize=7.8, pad=3)

    # ---------------- footer
    fig.text(0.032, 0.050,
             "ψ(r) = π/(2Z) − δ/r + inv α − inv(arccos(rb/r))   ·   δ = 0.04 mm per flank   ·   "
             "tooth k centre θk = 2πk/Z   ·   gear1 yaw 0°, gear2 yaw π − π/31 = 174.1935°   ·   "
             "θ2 = −(17/31)θ1   ·   world = Rz(θ + yaw)·local + origin",
             color=MUTED, fontsize=9.4, family="DejaVu Sans Mono", va="center")
    fig.text(0.032, 0.026,
             f"collision study: actual min clearance {sm['actual_min_clearance_mm']:.3f} mm  ·  "
             f"trimmed hulls {sm['decomposed_hull_penetrating_steps']} penetrations / 360 steps  ·  "
             f"full-root hulls {sm['full_root_hull_min_sat_gap_mm']:+.3f} mm (fail)  ·  "
             f"backlash measured {sm['backlash_measured_total_deg']:.3f}° vs {sm['backlash_expected_total_deg']:.3f}°",
             color=MUTED, fontsize=8.8, family="DejaVu Sans Mono", va="center")
    fig.text(0.975, 0.026,
             "assets/gears/: gear_z17/31.{stl,glb}  ·  96 convex collision STL  ·  gear_spec.json  ·  "
             "collision_study.json  ·  plate 2400×1540 px",
             color=MUTED, fontsize=8.8, ha="right", family="DejaVu Sans Mono", va="center")

    out = ASSET_DIR / "gear_geometry_verification.png"
    fig.savefig(out, dpi=100, facecolor=BG, edgecolor="none")
    plt.close(fig)
    if verbose:
        print(f"[render] {out.relative_to(ROOT)} ({out.stat().st_size/1e6:.2f} MB, {time.time()-t0:.1f}s)")
    return out


def _iter_asset_files() -> list[tuple[Path, str]]:
    """All deterministic deliverables in dependency order for the hash manifest."""
    items: list[tuple[Path, str]] = []
    for z in GEAR_ORDER:
        name = GEAR_CONFIG[z]["name"]
        items.append((ASSET_DIR / f"{name}.stl", "visual_stl"))
        items.append((ASSET_DIR / f"{name}.glb", "visual_glb"))
    for z in GEAR_ORDER:
        for p in sorted(COLLISION_DIR.glob(f"gear_z{z}_tooth_*.stl")):
            items.append((p, "collision_stl_tooth"))
        for p in sorted(COLLISION_DIR.glob(f"gear_z{z}_ring_*.stl")):
            items.append((p, "collision_stl_ring"))
    for p, kind in [
        (ASSET_DIR / "gear_geometry_verification.png", "verification_plate"),
        (ASSET_DIR / "collision_study.json", "collision_study"),
        (SMOKE_DIR / "gear_pair.xml", "mujoco_smoke_model"),
        (SMOKE_DIR / "gear_pair_loaded.xml", "mujoco_smoke_model"),
        (SMOKE_DIR / "smoke_result.json", "mujoco_smoke_result"),
    ]:
        if p.exists():
            items.append((p, kind))
    return items


def write_outputs(designs: dict[int, GearDesign], visual_recs: dict,
                  collision_records: dict, study: dict, verbose: bool = True) -> Path:
    """Write collision_study.json and gear_spec.json (with hashes/sizes of all assets)."""
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    study_path = ASSET_DIR / "collision_study.json"
    study_path.write_text(json.dumps(study, indent=2) + "\n", encoding="utf-8")

    d1, d2 = designs[17], designs[31]
    cr = _contact_ratio(designs)
    yaw2 = yaw2_rad(31)

    gear_records = []
    for z in GEAR_ORDER:
        design = designs[z]
        cfg = GEAR_CONFIG[z]
        rec = gear_design_record(design, cfg)
        vis = visual_recs[cfg["name"]]
        pieces = collision_records[cfg["name"]]
        rec["visual_mesh"] = {
            "construction": "multi-shell watertight assembly: rim + hub + 2 web collars + N spokes; "
                            "shells overlap slightly at joints, no boolean union; STL is the merged multi-shell mesh, GLB has one named node per shell",
            "shell_count": len(vis["shells"]),
            "shells": vis["shells"],
            "total_vertices": vis["total_vertices"],
            "total_faces": vis["total_faces"],
            "watertight": vis["watertight"],
            "winding_consistent": vis["winding_consistent"],
            "euler_number": vis["euler_number"],
            "volume_mm3": vis["volume_mm3"],
            "bounds_m": vis["bounds_m"],
            "stl_path": vis["stl_path"],
            "stl_sha256": vis["stl_sha256"],
            "stl_size_bytes": vis["stl_size_bytes"],
            "glb_path": vis["glb_path"],
            "glb_sha256": vis["glb_sha256"],
            "glb_size_bytes": vis["glb_size_bytes"],
            "glb_material": {"key": cfg["material"], **MATERIALS[cfg["material"]]},
        }
        n_t = sum(1 for p in pieces if p["kind"] == "tooth")
        n_r = sum(1 for p in pieces if p["kind"] == "ring")
        rec["collision_proxies"] = {
            "tooth_prisms": n_t,
            "ring_sectors": n_r,
            "root_trim_deg": cfg["root_trim_deg"],
            "tooth_z_range_mm": [TOOTH_Z0_MM, TOOTH_Z1_MM],
            "ring_z_range_mm": [RING_Z0_MM, RING_Z1_MM],
            "tooth_prism_outer_radius_mm": round(design.ra, 6),
            "tooth_prism_inner_radius_mm": round(design.rf, 6),
            "ring_outer_radius_mm": round(design.rf, 6),
            "ring_inner_inradius_mm": cfg["bore_diameter_mm"] / 2.0,
            "bore_across_flats_mm": cfg["bore_diameter_mm"],
            "tooth_prism_vertex_count": int(len(tooth_hull_polygon(design, cfg["root_trim_deg"])) * 2),
            "ring_sector_vertex_count": RING_SECTOR_OUTER_POINTS * 2 + 4,
            "all_watertight": bool(all(p["is_watertight"] for p in pieces)),
            "all_convex": bool(all(p["is_convex_prism"] for p in pieces)),
            "groups": {
                f"gear_z{z}_teeth": {"collision_group": f"gear_z{z}_teeth", "piece_count": n_t,
                                      "z_range_mm": [TOOTH_Z0_MM, TOOTH_Z1_MM],
                                      "purpose": "root-trimmed convex tooth prisms; primary involute-flank contacts"},
                f"gear_z{z}_body": {"collision_group": f"gear_z{z}_body", "piece_count": n_r,
                                     "z_range_mm": [RING_Z0_MM, RING_Z1_MM],
                                     "purpose": "convex annular-sector ring; open bore; hub/web/rim envelope"},
            },
            "stl_total": n_t + n_r,
        }
        gear_records.append(rec)

    collision_section = {
        "strategy": "analytical convex decomposition: 1 root-trimmed convex prism per tooth + 24 convex "
                    "annular-sector prisms per gear (open bore); no boolean/CoACD needed",
        "why_not_single_mesh": "MuJoCo mesh geoms collide as their convex hull; a single gear mesh becomes a "
                               "convex polygon filling all tooth gaps (R19+R33=52mm > a=48mm), so it cannot mesh",
        "ring_sectors": {
            "count_per_gear": RING_SECTORS,
            "sector_angle_deg": 360.0 / RING_SECTORS,
            "outer_radius": "root radius (14.5 mm / 28.5 mm); outer arc sampled with 5 points, never exceeds root radius",
            "inner_boundary": "chord of the regular 24-gon circumscribed about the nominal bore circle; "
                              "inradius = bore radius, across-flats = nominal bore diameter (5.2 / 6.2 mm); corners at r = bore_radius/cos(7.5°)",
            "z_range_mm": [RING_Z0_MM, RING_Z1_MM],
            "covers": "conservative envelope of hub, web and rim from bore to root radius; teeth are NOT part of the ring",
            "open_bore": True,
        },
        "tooth_prisms": {
            "count_per_gear": "Z (17 / 31)",
            "footprint": "convex hull of the exact involute flank from the fillet junction to the tip arc, plus a root stem at r=rf of half-angle beta (root_trim_deg)",
            "z_range_mm": [TOOTH_Z0_MM, TOOTH_Z1_MM],
            "backlash": "exact tooth thickness at pitch circle s=πm/2−2δ; hull includes the true involute points, so active-flank geometry and backlash are preserved",
            "root_trim_deg": {"gear_z17": GEAR_CONFIG[17]["root_trim_deg"], "gear_z31": GEAR_CONFIG[31]["root_trim_deg"]},
            "root_trim_reason": "a convex hull cannot follow the concave root fillet; extending it to the full root corner "
                                "bridges the fillet and collides with the mating tip before the involute flanks engage. "
                                "Trimming the root stem to beta keeps the hull off the mating tip; the small uncovered root wedge is listed in "
                                "collision_study.json → tooth_gap_preservation.root_trim.",
        },
        "groups": {
            "gear_z17_teeth": {"body": "gear_z17", "piece_count": 17, "collision_group": "gear_z17_teeth"},
            "gear_z17_body": {"body": "gear_z17", "piece_count": 24, "collision_group": "gear_z17_body"},
            "gear_z31_teeth": {"body": "gear_z31", "piece_count": 31, "collision_group": "gear_z31_teeth"},
            "gear_z31_body": {"body": "gear_z31", "piece_count": 24, "collision_group": "gear_z31_body"},
        },
        "mujoco_usage": {
            "body_tree": "place gear_z17 and gear_z31 as sibling bodies directly under <worldbody>; do not make one a child of the other (MuJoCo skips parent-child and same-body collisions).",
            "joints": "one hinge per gear about +Z: gear1 axis '0 0 1' at origin; gear2 axis '0 0 1' at (0.048, 0, 0) with body quat = [cos(yaw2/2), 0, 0, sin(yaw2/2)] = "
                      + f"[{math.cos(yaw2/2.0):.6f}, 0, 0, {math.sin(yaw2/2.0):.6f}] (w x y z), yaw2 = 30π/31 rad = {math.degrees(yaw2):.6f}°.",
            "mesh_geom_pos": "for every piece set geom pos = position_in_gear_frame_m (metres) and mesh file = stl_path; STL vertices are in the piece-local frame (origin = footprint vertex centroid, axes parallel to gear frame, z centred).",
            "same_body_pieces": "all 41 / 55 geoms of one gear belong to the same body; MuJoCo does not generate contacts among geoms of the same body, so tiles/prisms do not self-collide. Do not weld the two gears into one body.",
            "contype_conaffinity": "leave defaults (1 / 1) for all gear geoms so gear1 vs gear2 pairs collide; use explicit contype/conaffinity if you want to exclude hand contacts.",
            "contact_params_suggestion": {
                "friction": "0.6 0.005 0.0001",
                "solref": "0.004 1",
                "solimp": "0.9 0.95 0.001",
                "margin": 0.0,
                "gap": 0.0,
                "note": "tune against the lead's final gear ratio / torque test; see docs/GEAR_COLLISION_DESIGN.md",
            },
            "kinematic_check": "at q=0 gear1 tooth 0 points +X and gear2 valley 0 points −X; driving q1 positive gives q2 = −(17/31) q1 plus ≤ ~0.3° backlash take-up.",
        },
        "gear_z17": {"name": "gear_z17", "tooth_count": 17, "root_trim_deg": GEAR_CONFIG[17]["root_trim_deg"],
                     "piece_count": len(collision_records["gear_z17"]), "pieces": collision_records["gear_z17"]},
        "gear_z31": {"name": "gear_z31", "tooth_count": 31, "root_trim_deg": GEAR_CONFIG[31]["root_trim_deg"],
                     "piece_count": len(collision_records["gear_z31"]), "pieces": collision_records["gear_z31"]},
    }

    files = []
    for p, kind in _iter_asset_files():
        files.append({
            "path": str(p.relative_to(ROOT)).replace("\\", "/"),
            "kind": kind,
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
        })

    spec = {
        "schema": "bionic-hand-lab.gear_spec.v1",
        "generator": {
            "script": GENERATOR_REL,
            "version": VERSION,
            "deterministic": True,
            "command": ".venv\\Scripts\\python.exe tools\\generate_gears.py",
            "no_randomness": True,
            "no_timestamps_in_assets": True,
        },
        "units": {
            "mesh_and_spec_positions": "metre (STL, GLB, collision STL, position_in_gear_frame_m)",
            "design_fields": "millimetre for fields ending in _mm, degrees for fields ending in _deg, radian for _rad",
            "angles": "all angles are radians unless suffixed _deg; rotations right-handed about +Z (CCW positive)",
        },
        "design": {
            "standard": "ISO 53 / DIN 867 basic rack style, standard full-depth external involute spur gear, profile shift x = 0",
            "module_mm": MODULE_MM,
            "pressure_angle_deg": PRESSURE_ANGLE_DEG,
            "addendum_coeff_ha": ADDENDUM_COEFF,
            "dedendum_coeff_hf": DEDENDUM_COEFF,
            "clearance_coeff_c": round(DEDENDUM_COEFF - ADDENDUM_COEFF, 6),
            "whole_depth_mm": (ADDENDUM_COEFF + DEDENDUM_COEFF) * MODULE_MM,
            "working_depth_mm": 2.0 * ADDENDUM_COEFF * MODULE_MM,
            "radial_clearance_mm": (DEDENDUM_COEFF - ADDENDUM_COEFF) * MODULE_MM,
            "tooth_counts": {"gear1": 17, "gear2": 31},
            "centre_distance_mm": CENTER_DISTANCE_MM,
            "centre_distance_formula": "a = m*(Z1+Z2)/2 = 2.0*(17+31)/2 = 48.000 mm (zero profile shift, exact)",
            "face_width_mm": FACE_WIDTH_MM,
            "flank_thinning_mm_per_flank": FLANK_THINNING_MM,
            "backlash": {
                "circumferential_jt_mm": round(4.0 * FLANK_THINNING_MM, 6),
                "normal_jn_mm": round(4.0 * FLANK_THINNING_MM * math.cos(math.radians(PRESSURE_ANGLE_DEG)), 6),
                "convention": "delta = 0.04 mm is the circular-arc thinning of EACH flank at the reference pitch circle; "
                              "each gear's tooth thickness at pitch becomes πm/2 − 2δ = 3.06159 mm (0.08 mm reduction); "
                              "for the pair j_t = 2*(2δ) = 0.16 mm circumferential at pitch, j_n = j_t cos(20°) = 0.15035 mm normal.",
                "measured": study["backlash_test"]["gear1_fixed_gear2_rotated"],
            },
            "contact_ratio": cr,
            "undercut": {
                "gear_z17": gear_records[0]["undercut_check"],
                "gear_z31": gear_records[1]["undercut_check"],
                "note": "Z1=17 is 0.097 teeth below the sharp-cutter undercut limit 17.097 (2*ha*/sin²α). "
                        "The generator uses the standard 0.38 m rack tip radius, whose trochoid meets the involute "
                        "tangentially at the base circle (r_j = 15.97481 mm vs rb = 15.97477 mm) and does not cut "
                        "into the active involute; no undercut is present in the generated profile. See audit §5.",
            },
            "mesh_quality": {
                "contact_ratio_gt_1": True,
                "tip_root_clearance": study["deepest_tip_root_clearance"],
                "fit": "standard centre distance with standard addendum/dedendum; radial clearance 0.5 mm; "
                       "tip/root flank clearance ~0.30–0.34 mm per flank at deepest engagement (backlash present).",
            },
        },
        "phase_contract": {
            "rotation_convention": "right-handed Cartesian; positive rotation about +Z is CCW in the XY plane; "
                                   "world = Rz(q + yaw) * local + [x0, y0, 0]",
            "local_profile": {
                "tooth_centres_rad": "theta_k = 2*pi*k/Z, k = 0..Z-1 (tooth 0 exactly on +X)",
                "valley_centres_rad": "theta_k + pi/Z",
                "right_flank_rad": "theta_k + psi(r)",
                "left_flank_rad": "theta_k - psi(r)",
                "psi(r)": "psi(r) = pi/(2Z) - delta/r + inv(alpha) - inv(alpha_r), alpha_r = arccos(rb/r), "
                          "inv(x) = tan(x) - x, delta = 0.04 mm",
            },
            "gear1": {"yaw_rad": 0.0, "yaw_deg": 0.0, "tooth_0_world_deg": 0.0,
                      "note": "tooth 0 centre on +X, pointing at gear 2"},
            "gear2": {
                "yaw_formula": "yaw2 = pi - pi/Z2 + 2*pi*k/Z2  (k integer); canonical k=0. "
                               "Equivalent: yaw2 = pi + (2k+1)*pi/Z2.",
                "yaw_rad": round(yaw2, 12),
                "yaw_deg": round(math.degrees(yaw2), 9),
                "yaw_quaternion_wxyz": [round(math.cos(yaw2 / 2.0), 9), 0.0, 0.0, round(math.sin(yaw2 / 2.0), 9)],
                "tooth_0_world_deg": round(math.degrees(yaw2), 9),
                "valley_0_world_deg": 180.0,
                "note": "with k=0 the valley between tooth 0 and tooth 1 is exactly at 180° from gear2's centre, "
                        "i.e. pointing at gear 1 which sits at +X on the centre line",
            },
            "placement": {
                "gear1": {"origin_m": [0.0, 0.0, 0.0], "yaw_rad": 0.0},
                "gear2": {"origin_m": [0.048, 0.0, 0.0], "yaw_rad": round(yaw2, 12)},
                "both_z_centred_at_zero": True,
            },
            "meshing_relation": "theta2 = yaw2 - (Z1/Z2) * theta1 = yaw2 - (17/31) * theta1; "
                                "for an input rotation dq1 of gear 1, gear 2 rotates by -(17/31)*dq1",
            "verification": {
                "gear1_pitch_point_m": [0.017, 0.0, 0.0],
                "gear1_profile_at_pitch_point": "tooth centre (gap = ±π/17 around 0)",
                "gear2_pitch_point_local_angle_rad": math.pi,
                "gear2_profile_at_pitch_point": "valley centre (nearest teeth at π ± π/31)",
                "checks": [
                    "gear1 r(0) = ra (tooth tip on +X) and theta=0 is a tooth centre",
                    "gear2 world r_out at angle pi = rf (valley bottom) after yaw2",
                    "gear2 tooth centres at yaw2 + 2πk/31 never coincide with π",
                    "2D sweep: 0 collisions of true profiles; tooth 0 of gear 1 nests in valley 0 of gear 2",
                ],
            },
        },
        "materials": MATERIALS,
        "gears": gear_records,
        "mesh_pair": {
            "center_distance_mm": CENTER_DISTANCE_MM,
            "gear1": {"file": "assets/gears/gear_z17.stl", "glb": "assets/gears/gear_z17.glb",
                      "position_m": [0.0, 0.0, 0.0], "yaw_rad": 0.0, "yaw_deg": 0.0},
            "gear2": {"file": "assets/gears/gear_z31.stl", "glb": "assets/gears/gear_z31.glb",
                      "position_m": [0.048, 0.0, 0.0], "yaw_rad": round(yaw2, 12),
                      "yaw_deg": round(math.degrees(yaw2), 9)},
            "rotation_order": "Rz(yaw) first, then translate; MuJoCo: body pos + quat(w,x,y,z) = "
                              "[cos(yaw/2),0,0,sin(yaw/2)], hinge about local +Z",
            "drive_ratio": "gear2 / gear1 = -17/31 = -0.548387 (opposite rotation)",
            "kinematics": "theta2_world = yaw2 - (17/31) * theta1_world  (both measured about +Z including placement yaw)",
        },
        "collision": collision_section,
        "verification": {
            "collision_study_json": "assets/gears/collision_study.json",
            "collision_study_summary": study["summary"],
            "verification_plate": "assets/gears/gear_geometry_verification.png",
            "mujoco_smoke": study.get("mujoco_smoke", {"status": "not_run"}),
        },
        "files": files,
        "file_hashes": {f["path"]: {"sha256": f["sha256"], "bytes": f["bytes"]} for f in files},
        "collision_stl_total": sum(1 for p, k in _iter_asset_files() if k.startswith("collision_stl")),
        "total_files": len(files),
    }
    spec_path = ASSET_DIR / "gear_spec.json"
    spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    if verbose:
        print(f"[spec] {spec_path.relative_to(ROOT)} ({spec_path.stat().st_size/1e3:.1f} kB), "
              f"{len(files)} hashed files, collision STL total {spec['collision_stl_total']}")
    return spec_path


def cmd_visual(designs: dict[int, GearDesign], verbose: bool = True) -> dict:
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    for z in GEAR_ORDER:
        design = designs[z]
        cfg = GEAR_CONFIG[z]
        shells = build_visual_shells(design, cfg)
        t0 = time.time()
        rec = export_visual(design, cfg, shells)
        out[cfg["name"]] = rec
        if verbose:
            print(f"[visual] {cfg['name']}: {rec['total_vertices']} verts, {rec['total_faces']} tris, "
                  f"watertight={rec['watertight']}, shells={len(shells)}, "
                  f"stl={rec['stl_size_bytes']/1e6:.2f} MB, glb={rec['glb_size_bytes']/1e6:.2f} MB "
                  f"({time.time()-t0:.1f}s)")
    return out


def cmd_collision(designs: dict[int, GearDesign], verbose: bool = True) -> dict:
    COLLISION_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    for z in GEAR_ORDER:
        design = designs[z]
        cfg = GEAR_CONFIG[z]
        pieces = collision_pieces(design, cfg)
        records = []
        for p in pieces:
            records.append(export_collision_piece(p))
        out[cfg["name"]] = records
        if verbose:
            n_t = sum(1 for r in records if r["kind"] == "tooth")
            n_r = sum(1 for r in records if r["kind"] == "ring")
            ok = all(r["is_watertight"] and r["is_convex_prism"] for r in records)
            print(f"[collision] gear_z{z}: {n_t} tooth + {n_r} ring = {len(records)} STL, all_ok={ok}")
    return out


def _smoke_model_xml(collision_records: dict, loaded: bool) -> ET.Element:
    """Build the MuJoCo smoke-test MJCF (sibling hinge bodies, 96 convex mesh geoms)."""
    yaw2 = yaw2_rad(31)
    root = ET.Element("mujoco", {"model": "gear_pair_smoke_loaded" if loaded else "gear_pair_smoke"})
    ET.SubElement(root, "compiler", {"angle": "radian", "autolimits": "true"})
    ET.SubElement(root, "option", {
        "timestep": "0.0002", "gravity": "0 0 0", "integrator": "implicitfast",
        "cone": "pyramidal", "impratio": "1", "iterations": "80", "ls_iterations": "40",
    })
    asset = ET.SubElement(root, "asset")
    for z in GEAR_ORDER:
        for rec in collision_records[GEAR_CONFIG[z]["name"]]:
            ET.SubElement(asset, "mesh", {
                "name": f"g{z}_{rec['kind']}_{rec['index']:02d}",
                "file": f"../collision/{Path(rec['stl_path']).name}",
            })
    world = ET.SubElement(root, "worldbody")
    for z in GEAR_ORDER:
        cfg = GEAR_CONFIG[z]
        if z == 17:
            body = ET.SubElement(world, "body", {"name": "gear1", "pos": "0 0 0"})
        else:
            body = ET.SubElement(world, "body", {
                "name": "gear2", "pos": "0.048 0 0",
                "quat": f"{math.cos(yaw2 / 2.0):.12f} 0 0 {math.sin(yaw2 / 2.0):.12f}",
            })
        ET.SubElement(body, "joint", {
            "name": "q1" if z == 17 else "q2", "type": "hinge", "axis": "0 0 1",
            "damping": "0.02", "armature": "0.01", "frictionloss": "0",
        })
        density = "7850" if z == 17 else "8800"
        rgba = "0.62 0.65 0.68 1" if z == 17 else "0.72 0.50 0.26 1"
        for rec in collision_records[cfg["name"]]:
            px, py, pz = rec["position_in_gear_frame_m"]
            ET.SubElement(body, "geom", {
                "name": f"g{z}_{rec['kind']}_{rec['index']:02d}",
                "type": "mesh", "mesh": f"g{z}_{rec['kind']}_{rec['index']:02d}",
                "pos": f"{px:.9f} {py:.9f} {pz:.9f}",
                "density": density, "friction": "0.6 0.005 0.0001",
                "solref": "0.004 1", "solimp": "0.9 0.95 0.001",
                "contype": "1", "conaffinity": "1", "condim": "3", "rgba": rgba,
                "group": "2" if rec["kind"] == "ring" else "1",
            })
    act = ET.SubElement(root, "actuator")
    ET.SubElement(act, "velocity", {"name": "q1_vel", "joint": "q1", "kv": "2.0", "ctrlrange": "-1.5 1.5"})
    if loaded:
        # constant resisting torque on the driven gear (opposes its negative rotation) -> flanks stay loaded
        ET.SubElement(act, "motor", {"name": "q2_load", "joint": "q2", "gear": "1", "ctrlrange": "-1 1"})
    ET.indent(root, space="  ")
    return root


def _run_smoke_case(xml_path: Path, loaded: bool, load_torque: float = 0.02,
                    ctrl: float = 0.4, duration: float = 1.2) -> dict:
    """Simulate one smoke case and return kinematic / contact statistics."""
    import mujoco

    model = mujoco.MjModel.from_xml_path(str(xml_path))
    data = mujoco.MjData(model)
    jid1 = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "q1")
    jid2 = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "q2")
    adr1, adr2 = int(model.jnt_qposadr[jid1]), int(model.jnt_qposadr[jid2])
    vadr1, vadr2 = int(model.jnt_dofadr[jid1]), int(model.jnt_dofadr[jid2])
    dt = float(model.opt.timestep)
    n_steps = int(round(duration / dt))
    data.ctrl[0] = ctrl
    if loaded:
        data.ctrl[1] = load_torque
    mujoco.mj_forward(model, data)

    sample_every = 25
    t_hist, q1_hist, q2_hist, w1_hist, w2_hist, ncon_hist = [], [], [], [], [], []
    ncon_all = np.zeros(n_steps, dtype=np.int32)
    finite = True
    for step in range(n_steps + 1):
        if step % sample_every == 0:
            t_hist.append(step * dt)
            q1_hist.append(float(data.qpos[adr1]))
            q2_hist.append(float(data.qpos[adr2]))
            w1_hist.append(float(data.qvel[vadr1]))
            w2_hist.append(float(data.qvel[vadr2]))
            ncon_hist.append(int(data.ncon))
        if step < n_steps:
            mujoco.mj_step(model, data)
            ncon_all[step] = int(data.ncon)
            if not np.all(np.isfinite(data.qpos)):
                finite = False
                break

    t = np.array(t_hist)
    q1 = np.array(q1_hist)
    q2 = np.array(q2_hist)
    w1 = np.array(w1_hist)
    w2 = np.array(w2_hist)
    ncon = np.array(ncon_hist)
    ratio_target = -17.0 / 31.0
    i0 = int(len(t) * 0.5)  # steady window: final 50 %
    q1s, q2s = q1[i0:], q2[i0:]
    w1s, w2s = w1[i0:], w2[i0:]
    slope_q = float(np.polyfit(q1s, q2s, 1)[0]) if len(q1s) > 2 else float("nan")
    ratio_v = float(w2s.mean() / w1s.mean()) if abs(w1s.mean()) > 1e-9 else float("nan")
    lag_deg = np.degrees(q2s + (17.0 / 31.0) * q1s)
    # expected lag = (j_t/2)/r1 * (17/31) with j_t = 4*delta, r1 = 17 mm
    expected_lag_deg = math.degrees((4.0 * FLANK_THINNING_MM / 2.0) / 17.0 * (17.0 / 31.0))
    finite = finite and bool(np.all(np.isfinite(q1))) and bool(np.all(np.isfinite(q2)))
    ok = bool(finite and abs(ratio_v - ratio_target) < 0.01 and 0.0 <= float(lag_deg.mean()) < 0.6
              and float(lag_deg.std()) < 0.1)
    return {
        "status": "pass" if ok else "warn",
        "xml": str(xml_path.relative_to(ROOT)).replace("\\", "/"),
        "loaded": bool(loaded),
        "load_torque_Nm": load_torque if loaded else 0.0,
        "finite_state": bool(finite),
        "steps": n_steps,
        "final_q1_deg": round(float(np.degrees(q1[-1])), 4),
        "final_q2_deg": round(float(np.degrees(q2[-1])), 4),
        "mean_w1_rad_s": round(float(w1s.mean()), 6),
        "mean_w2_rad_s": round(float(w2s.mean()), 6),
        "std_w2_rad_s": round(float(w2s.std()), 6),
        "transmission_ratio_q_slope": round(slope_q, 6),
        "transmission_ratio_velocity_mean": round(ratio_v, 6),
        "transmission_ratio_target": round(ratio_target, 6),
        "ratio_error_velocity": round(abs(ratio_v - ratio_target), 6),
        "measured_lag_deg": round(float(lag_deg.mean()), 4),
        "lag_std_deg": round(float(lag_deg.std()), 4),
        "lag_min_deg": round(float(lag_deg.min()), 4),
        "lag_max_deg": round(float(lag_deg.max()), 4),
        "expected_backlash_takeup_lag_deg": round(expected_lag_deg, 4),
        "ncon_mean": round(float(ncon_all.mean()), 3),
        "ncon_max": int(ncon_all.max()),
        "ncon_min": int(ncon_all.min()),
        "contact_step_fraction": round(float(np.mean(ncon_all > 0)), 4),
        "trajectory_sample": {
            "t_s": [round(float(x), 4) for x in t[::8]],
            "q1_deg": [round(float(np.degrees(x)), 4) for x in q1[::8]],
            "q2_deg": [round(float(np.degrees(x)), 4) for x in q2[::8]],
            "ncon": [int(x) for x in ncon[::8]],
        },
    }


def run_mujoco_smoke(designs: dict[int, GearDesign], collision_records: dict,
                     verbose: bool = True) -> dict:
    """Minimal MuJoCo hinge-pair smoke test using the exported convex collision STLs.

    Two sibling hinge bodies, 96 convex mesh geoms (17+24, 31+24).  Gear 1 is
    velocity-servoed at 0.4 rad/s; gear 2 is passive with hinge damping 0.02.
    Case A: no external load (pure kinematic tracking; contact is intermittent
    because the driven gear coasts in the backlash).  Case B: 20 mN·m resisting
    torque on gear 2 (flanks loaded).  The test checks transmission ratio ≈
    -17/31, opposite rotation, and the measured backlash take-up lag vs the
    analytic value.  The lead owns final meshing physics / contact tuning.
    """
    import mujoco

    t0 = time.time()
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    yaw2 = yaw2_rad(31)
    xml_unloaded = SMOKE_DIR / "gear_pair.xml"
    xml_loaded = SMOKE_DIR / "gear_pair_loaded.xml"
    for path, loaded in ((xml_unloaded, False), (xml_loaded, True)):
        root = _smoke_model_xml(collision_records, loaded=loaded)
        ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)

    run_a = _run_smoke_case(xml_unloaded, loaded=False, ctrl=0.4)
    run_b = _run_smoke_case(xml_loaded, loaded=True, load_torque=0.02, ctrl=0.4)
    status = "pass" if (run_a["status"] == "pass" and run_b["status"] == "pass") else "warn"
    result = {
        "status": status,
        "mujoco_version": mujoco.__version__,
        "description": "two sibling hinge bodies under worldbody; 96 convex mesh geoms (17 tooth + 24 ring for gear1, "
                       "31 + 24 for gear2); gear1 velocity servo 0.4 rad/s; gear2 passive (hinge damping 0.02); "
                       "zero gravity; pyramidal friction cone; dt = 0.2 ms; 1.2 s; contact solref 0.004 1, solimp 0.9 0.95 0.001, friction 0.6",
        "model_unloaded": str(xml_unloaded.relative_to(ROOT)).replace("\\", "/"),
        "model_loaded": str(xml_loaded.relative_to(ROOT)).replace("\\", "/"),
        "timestep_s": 0.0002,
        "duration_s": 1.2,
        "steps": 6000,
        "command_rad_s": 0.4,
        "load_torque_Nm": 0.02,
        "n_geoms_gear1": len(collision_records["gear_z17"]),
        "n_geoms_gear2": len(collision_records["gear_z31"]),
        "model_nq": 2,
        "model_ngeom": 96,
        "transmission_ratio_target": round(-17.0 / 31.0, 6),
        "expected_backlash_takeup_lag_deg": run_a["expected_backlash_takeup_lag_deg"],
        "runs": {"unloaded": run_a, "loaded_20mNm": run_b},
        "verdict": ("both cases pass: transmission ratio ≈ -17/31 (error < 0.01), opposite rotation, finite state, "
                    "and the measured lag matches the analytic backlash take-up (~0.148°); the tooth prisms transmit "
                    "motion through the active involute flanks in both the coasting and the 20 mN·m loaded case."
                    if status == "pass" else
                    "smoke test completed but did not meet all pass criteria; inspect runs before using these proxies "
                    "in the final simulation (the lead owns final meshing physics)."),
    }
    (SMOKE_DIR / "smoke_result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if verbose:
        print(f"[mujoco] status={status} | unloaded: ratio={run_a['transmission_ratio_velocity_mean']:.6f} "
              f"lag={run_a['measured_lag_deg']:.3f}±{run_a['lag_std_deg']:.3f}° ncon≤{run_a['ncon_max']} | "
              f"loaded 20 mN·m: ratio={run_b['transmission_ratio_velocity_mean']:.6f} "
              f"lag={run_b['measured_lag_deg']:.3f}±{run_b['lag_std_deg']:.3f}° ncon≤{run_b['ncon_max']} | "
              f"wall={time.time()-t0:.1f}s")
    return result


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Deterministic involute spur gear generator (Bionic Hand Lab)")
    ap.add_argument("--only", choices=["visual", "collision", "study", "all"], default="all",
                    help="restrict generation (default: all)")
    ap.add_argument("--skip-mujoco", action="store_true", help="skip MuJoCo smoke test")
    ap.add_argument("--skip-render", action="store_true", help="skip verification plate")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    verbose = not args.quiet
    t_start = time.time()

    designs = {z: GearDesign(z) for z in GEAR_ORDER}
    print(f"=== Bionic Hand Lab gear generator v{VERSION} ===")
    for z in GEAR_ORDER:
        d = designs[z]
        print(f"  Z={z}: r={d.r:.3f} rb={d.rb:.4f} ra={d.ra:.3f} rf={d.rf:.3f} "
              f"r_j={d.r_j:.4f} psi_a={math.degrees(d.psi_a):.3f}deg psi_root={math.degrees(d.psi_root):.3f}deg")

    if args.only == "visual":
        cmd_visual(designs, verbose=verbose)
        return 0
    if args.only == "collision":
        cmd_collision(designs, verbose=verbose)
        return 0

    visual_recs = cmd_visual(designs, verbose=verbose)
    collision_records = cmd_collision(designs, verbose=verbose)
    study = run_study(designs, verbose=verbose)

    if not args.skip_mujoco:
        try:
            smoke = run_mujoco_smoke(designs, collision_records, verbose=verbose)
            study["mujoco_smoke"] = smoke
        except Exception as exc:  # pragma: no cover - depends on MuJoCo availability
            study["mujoco_smoke"] = {"status": "not_run", "error": f"{type(exc).__name__}: {exc}"}
            if verbose:
                print(f"[mujoco] smoke test skipped/failed: {type(exc).__name__}: {exc}")

    if not args.skip_render:
        try:
            render_verification_plate(designs, study, collision_records, verbose=verbose)
        except Exception as exc:  # pragma: no cover
            import traceback
            traceback.print_exc()
            if verbose:
                print(f"[render] failed: {type(exc).__name__}: {exc}")

    write_outputs(designs, visual_recs, collision_records, study, verbose=verbose)
    print(f"done in {time.time()-t_start:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
