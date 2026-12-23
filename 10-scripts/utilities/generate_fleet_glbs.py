"""Generate 5 genuinely distinct VoltOps Electric Vehicle 3D GLB 2.0 assets + matching fallback SVGs.

Categories generated under 01-frontend/public/assets/vehicles/:
    1. car     -> voltops-ev-car.glb     + voltops-ev-car.svg
    2. scooter -> voltops-ev-scooter.glb + voltops-ev-scooter.svg
    3. bike    -> voltops-ev-bike.glb    + voltops-ev-bike.svg
    4. auto    -> voltops-ev-auto.glb    + voltops-ev-auto.svg
    5. lorry   -> voltops-ev-lorry.glb   + voltops-ev-lorry.svg
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "01-frontend" / "public" / "assets" / "vehicles"

MATERIALS: list[dict[str, Any]] = [
    # 0: Glossy Obsidian Black Paint
    {
        "name": "ObsidianClearcoat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.025, 0.033, 0.029, 1.0], "metallicFactor": 0.86, "roughnessFactor": 0.18},
    },
    # 1: Smoked Panoramic Glass / Visor
    {
        "name": "SmokedGlass",
        "pbrMetallicRoughness": {"baseColorFactor": [0.04, 0.09, 0.07, 1.0], "metallicFactor": 0.35, "roughnessFactor": 0.07},
    },
    # 2: Matte Carbon Rubber / Chassis
    {
        "name": "MatteCarbon",
        "pbrMetallicRoughness": {"baseColorFactor": [0.045, 0.05, 0.048, 1.0], "metallicFactor": 0.15, "roughnessFactor": 0.78},
    },
    # 3: Dark Gunmetal Forged Alloy Rim
    {
        "name": "ForgedAlloy",
        "pbrMetallicRoughness": {"baseColorFactor": [0.20, 0.24, 0.22, 1.0], "metallicFactor": 0.92, "roughnessFactor": 0.22},
    },
    # 4: Bright Chartreuse Emissive (#C1FF00)
    {
        "name": "ChartreuseEmissive",
        "pbrMetallicRoughness": {"baseColorFactor": [0.757, 1.0, 0.0, 1.0], "metallicFactor": 0.1, "roughnessFactor": 0.2},
        "emissiveFactor": [0.757, 1.0, 0.0],
    },
    # 5: Emerald Neon Emissive (#00E676)
    {
        "name": "EmeraldNeonEmissive",
        "pbrMetallicRoughness": {"baseColorFactor": [0.0, 0.902, 0.463, 1.0], "metallicFactor": 0.1, "roughnessFactor": 0.2},
        "emissiveFactor": [0.0, 0.902, 0.463],
    },
    # 6: Acid Green Emissive (#A8FF00)
    {
        "name": "AcidGreenEmissive",
        "pbrMetallicRoughness": {"baseColorFactor": [0.659, 1.0, 0.0, 1.0], "metallicFactor": 0.1, "roughnessFactor": 0.25},
        "emissiveFactor": [0.659, 1.0, 0.0],
    },
    # 7: Deep Forest Battery Pack Armor (#174D36)
    {
        "name": "ForestBatteryArmor",
        "pbrMetallicRoughness": {"baseColorFactor": [0.09, 0.30, 0.21, 1.0], "metallicFactor": 0.65, "roughnessFactor": 0.34},
    },
]


def _smooth_normals(verts: np.ndarray, indices: np.ndarray) -> np.ndarray:
    normals = np.zeros_like(verts, dtype=np.float32)
    tris = verts[indices.reshape(-1, 3)]
    fn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    np.add.at(normals, indices.reshape(-1, 3), fn[:, None, :])
    n_len = np.linalg.norm(normals, axis=1, keepdims=True)
    n_len = np.where(n_len < 1e-8, 1.0, n_len)
    return (normals / n_len).astype(np.float32)


def _merge(parts: list[tuple[np.ndarray, np.ndarray]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    vs, ix = [], []
    off = 0
    for v, i in parts:
        vs.append(v.astype(np.float32))
        ix.append((i + off).astype(np.uint32))
        off += len(v)
    av = np.vstack(vs)
    ai = np.concatenate(ix)
    return av, _smooth_normals(av, ai), ai


def _box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> tuple[np.ndarray, np.ndarray]:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    quads = [
        [(cx + hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz + hz), (cx + hx, cy - hy, cz + hz)],
        [(cx - hx, cy - hy, cz + hz), (cx - hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz - hz), (cx - hx, cy - hy, cz - hz)],
        [(cx - hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz)],
        [(cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz + hz), (cx - hx, cy - hy, cz + hz)],
        [(cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz)],
        [(cx + hx, cy - hy, cz - hz), (cx - hx, cy - hy, cz - hz), (cx - hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz - hz)],
    ]
    verts, idx = [], []
    for k, q in enumerate(quads):
        verts.extend(q)
        b = k * 4
        idx.extend([b, b + 1, b + 2, b, b + 2, b + 3])
    return np.array(verts, dtype=np.float32), np.array(idx, dtype=np.uint32)


def _tilted_box(p0: tuple[float, float, float], p1: tuple[float, float, float], width_x: float, thick: float) -> tuple[np.ndarray, np.ndarray]:
    """Axis-slanted strut connecting (x,y0,z0) to (x,y1,z1) with width_x and perpendicular thickness."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dy, dz = y1 - y0, z1 - z0
    L = max(1e-4, math.hypot(dy, dz))
    ny, nz = -dz / L * (thick * 0.5), dy / L * (thick * 0.5)
    hx = width_x * 0.5
    p = [
        (x0 - hx, y0 - ny, z0 - nz), (x0 + hx, y0 - ny, z0 - nz),
        (x0 + hx, y0 + ny, z0 + nz), (x0 - hx, y0 + ny, z0 + nz),
        (x1 - hx, y1 - ny, z1 - nz), (x1 + hx, y1 - ny, z1 - nz),
        (x1 + hx, y1 + ny, z1 + nz), (x1 - hx, y1 + ny, z1 + nz),
    ]
    faces = [
        [p[1], p[5], p[6], p[2]], [p[4], p[0], p[3], p[7]],
        [p[3], p[2], p[6], p[7]], [p[4], p[5], p[1], p[0]],
        [p[4], p[7], p[6], p[5]], [p[0], p[1], p[2], p[3]],
    ]
    verts, idx = [], []
    for k, q in enumerate(faces):
        verts.extend(q)
        b = k * 4
        idx.extend([b, b + 1, b + 2, b, b + 2, b + 3])
    return np.array(verts, dtype=np.float32), np.array(idx, dtype=np.uint32)


def _loft(stations: list[tuple[float, list[tuple[float, float]]]]) -> tuple[np.ndarray, np.ndarray]:
    loops = [[(x, y, z) for x, y in rpts] + [(-x, y, z) for x, y in reversed(rpts[1:-1])] for z, rpts in stations]
    n = len(loops[0])
    verts = np.array([pt for lp in loops for pt in lp], dtype=np.float32)
    idx: list[int] = []
    for s in range(len(loops) - 1):
        r0, r1 = s * n, (s + 1) * n
        for i in range(n):
            ni = (i + 1) % n
            idx.extend([r0 + i, r0 + ni, r1 + ni, r0 + i, r1 + ni, r1 + i])
    rc = verts[:n].mean(axis=0)
    rci = len(verts)
    verts = np.vstack([verts, rc[None, :]])
    for i in range(n):
        idx.extend([rci, (i + 1) % n, i])
    fo = (len(loops) - 1) * n
    fc = verts[fo : fo + n].mean(axis=0)
    fci = len(verts)
    verts = np.vstack([verts, fc[None, :]])
    for i in range(n):
        idx.extend([fci, fo + i, fo + (i + 1) % n])
    return verts, np.array(idx, dtype=np.uint32)


def _wheel_x(cx: float, cy: float, cz: float, r: float, w: float, segs: int = 28) -> tuple[np.ndarray, np.ndarray]:
    hx = w * 0.5
    verts: list[tuple[float, float, float]] = []
    idx: list[int] = []
    for x in (cx - hx, cx + hx):
        for i in range(segs):
            th = (2.0 * math.pi * i) / segs
            verts.append((x, cy + r * math.sin(th), cz + r * math.cos(th)))
    for i in range(segs):
        ni = (i + 1) % segs
        idx.extend([i, segs + ni, ni, i, segs + i, segs + ni])
    cl, cr = len(verts), len(verts) + 1
    verts.extend([(cx - hx, cy, cz), (cx + hx, cy, cz)])
    for i in range(segs):
        ni = (i + 1) % segs
        idx.extend([cl, i, ni, cr, segs + ni, segs + i])
    return np.array(verts, dtype=np.float32), np.array(idx, dtype=np.uint32)


def _write_glb(out_path: Path, raw_nodes: list[dict[str, Any]]) -> int:
    chunks = bytearray()
    accessors: list[dict[str, Any]] = []
    bviews: list[dict[str, Any]] = []
    meshes: list[dict[str, Any]] = []
    nodes: list[dict[str, Any]] = []

    def _add(raw: bytes, target: int) -> int:
        while len(chunks) % 4 != 0:
            chunks.append(0)
        idx = len(bviews)
        bviews.append({"buffer": 0, "byteOffset": len(chunks), "byteLength": len(raw), "target": target})
        chunks.extend(raw)
        return idx

    for idx, node in enumerate(raw_nodes):
        verts, normals, indices = _merge(node["parts"])
        bv_p = _add(verts.tobytes(), 34962)
        ap = len(accessors)
        accessors.append({"bufferView": bv_p, "componentType": 5126, "count": len(verts), "type": "VEC3", "min": verts.min(0).tolist(), "max": verts.max(0).tolist()})
        bv_n = _add(normals.tobytes(), 34962)
        an = len(accessors)
        accessors.append({"bufferView": bv_n, "componentType": 5126, "count": len(normals), "type": "VEC3"})
        bv_i = _add(indices.tobytes(), 34963)
        ai = len(accessors)
        accessors.append({"bufferView": bv_i, "componentType": 5125, "count": len(indices), "type": "SCALAR"})
        meshes.append({"name": node["name"], "primitives": [{"attributes": {"POSITION": ap, "NORMAL": an}, "indices": ai, "material": node["material"]}]})
        nodes.append({"name": node["name"], "mesh": idx})

    while len(chunks) % 4 != 0:
        chunks.append(0)
    doc = {
        "asset": {"version": "2.0", "generator": "VoltOps Multi-Vehicle 3D Studio"},
        "scene": 0,
        "scenes": [{"name": "Scene", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": MATERIALS,
        "accessors": accessors,
        "bufferViews": bviews,
        "buffers": [{"byteLength": len(chunks)}],
    }
    jb = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    while len(jb) % 4 != 0:
        jb += b" "
    tot = 12 + 8 + len(jb) + 8 + len(chunks)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(
        struct.pack("<III", 0x46546C67, 2, tot)
        + struct.pack("<II", len(jb), 0x4E4F534A)
        + jb
        + struct.pack("<II", len(chunks), 0x004E4942)
        + bytes(chunks)
    )
    return out_path.stat().st_size


# ==============================================================================
# 1. ELECTRIC CAR (Low-slung aerodynamic EV Fastback / Crossover)
# ==============================================================================
def build_car() -> list[dict[str, Any]]:
    body = _loft([
        (-2.22, [(0.0, 0.28), (0.76, 0.30), (0.86, 0.62), (0.80, 0.88), (0.60, 0.98), (0.0, 1.00)]),
        (-1.85, [(0.0, 0.21), (0.86, 0.23), (0.94, 0.60), (0.88, 0.94), (0.66, 1.18), (0.0, 1.24)]),
        (-1.10, [(0.0, 0.19), (0.90, 0.21), (0.96, 0.58), (0.90, 0.94), (0.70, 1.32), (0.0, 1.38)]),
        (0.15,  [(0.0, 0.19), (0.90, 0.21), (0.96, 0.58), (0.89, 0.92), (0.69, 1.30), (0.0, 1.36)]),
        (0.85,  [(0.0, 0.19), (0.88, 0.21), (0.95, 0.56), (0.88, 0.88), (0.68, 0.92), (0.0, 0.96)]),
        (1.65,  [(0.0, 0.20), (0.86, 0.22), (0.92, 0.52), (0.85, 0.78), (0.66, 0.82), (0.0, 0.84)]),
        (2.24,  [(0.0, 0.24), (0.70, 0.26), (0.76, 0.48), (0.68, 0.66), (0.48, 0.68), (0.0, 0.70)]),
    ])
    glass = _loft([
        (-1.75, [(0.0, 0.90), (0.72, 0.92), (0.62, 1.17), (0.0, 1.22)]),
        (-1.00, [(0.0, 0.92), (0.80, 0.93), (0.67, 1.31), (0.0, 1.37)]),
        (0.12,  [(0.0, 0.90), (0.79, 0.91), (0.66, 1.29), (0.0, 1.35)]),
        (0.80,  [(0.0, 0.87), (0.74, 0.88), (0.64, 0.94), (0.0, 0.97)]),
    ])
    wpos = [(-0.86, 0.34, 1.40), (0.86, 0.34, 1.40), (-0.86, 0.34, -1.36), (0.86, 0.34, -1.36)]
    return [
        {"name": "car_body", "material": 0, "parts": [body]},
        {"name": "car_glass", "material": 1, "parts": [glass]},
        {"name": "car_tires", "material": 2, "parts": [_wheel_x(x, y, z, 0.34, 0.24) for x, y, z in wpos]},
        {"name": "car_rims", "material": 3, "parts": [_wheel_x(x + (-0.015 if x < 0 else 0.015), y, z, 0.22, 0.23, 18) for x, y, z in wpos]},
        {"name": "car_calipers", "material": 6, "parts": [_box(x + (-0.02 if x < 0 else 0.02), y + 0.04, z - 0.10, 0.10, 0.12, 0.08) for x, y, z in wpos]},
        {"name": "car_battery", "material": 7, "parts": [_box(0, 0.16, 0, 1.32, 0.08, 2.30)]},
        {"name": "car_front_drl", "material": 4, "parts": [_box(0, 0.66, 2.25, 1.26, 0.035, 0.04), _box(-0.93, 0.78, 1.00, 0.04, 0.11, 0.15)]},
        {"name": "car_rear_glow", "material": 5, "parts": [_box(0, 0.86, -2.23, 1.40, 0.04, 0.04), _box(-0.92, 0.20, 0, 0.02, 0.025, 1.9), _box(0.92, 0.20, 0, 0.02, 0.025, 1.9)]},
    ]


# ==============================================================================
# 2. ELECTRIC SCOOTER (Step-through 2-wheeler urban EV scooter)
# ==============================================================================
def build_scooter() -> list[dict[str, Any]]:
    body_parts = [
        _box(0, 0.42, 0.0, 0.44, 0.16, 0.96),                         # Flat battery floorboard
        _tilted_box((0, 0.44, 0.42), (0, 1.18, 0.64), 0.34, 0.18),     # Front leg shield apron
        _box(0, 1.26, 0.62, 0.78, 0.08, 0.12),                         # Wide handlebar bar
        _box(0, 0.70, -0.45, 0.44, 0.36, 0.76),                        # Rear battery/motor body fairing
        _box(0, 0.94, -0.38, 0.38, 0.12, 0.72),                        # Single cushioned seat
        _tilted_box((0, 0.34, 0.82), (0, 1.16, 0.64), 0.14, 0.09),     # Front telescopic fork
        _tilted_box((0, 0.34, -0.78), (0, 0.56, -0.42), 0.18, 0.08),   # Rear swingarm
    ]
    wpos = [(0.0, 0.32, 0.82), (0.0, 0.32, -0.78)]
    return [
        {"name": "scooter_body", "material": 0, "parts": body_parts},
        {"name": "scooter_visor", "material": 1, "parts": [_tilted_box((0, 1.26, 0.68), (0, 1.48, 0.56), 0.30, 0.03)]},
        {"name": "scooter_tires", "material": 2, "parts": [_wheel_x(x, y, z, 0.32, 0.16) for x, y, z in wpos]},
        {"name": "scooter_rims", "material": 3, "parts": [_wheel_x(x, y, z, 0.20, 0.17, 16) for x, y, z in wpos]},
        {"name": "scooter_battery", "material": 7, "parts": [_box(0, 0.36, 0.0, 0.38, 0.12, 0.82)]},
        {"name": "scooter_drl", "material": 4, "parts": [_box(0, 1.14, 0.74, 0.24, 0.08, 0.04), _box(-0.37, 1.26, 0.64, 0.08, 0.04, 0.04), _box(0.37, 1.26, 0.64, 0.08, 0.04, 0.04)]},
        {"name": "scooter_glow", "material": 5, "parts": [_box(-0.23, 0.40, 0.0, 0.02, 0.04, 0.90), _box(0.23, 0.40, 0.0, 0.02, 0.04, 0.90), _box(0, 0.82, -0.84, 0.28, 0.04, 0.04)]},
    ]


# ==============================================================================
# 3. ELECTRIC BIKE (Sleek electric street motorcycle)
# ==============================================================================
def build_bike() -> list[dict[str, Any]]:
    body_parts = [
        _tilted_box((0, 0.38, 1.02), (0, 1.16, 0.56), 0.16, 0.10),     # Inverted front fork
        _box(0, 1.16, 0.54, 0.84, 0.06, 0.08),                         # Streetfighter handlebars
        _box(0, 0.98, 0.16, 0.44, 0.34, 0.68),                         # Sculpted top aero shroud
        _tilted_box((0, 0.92, -0.18), (0, 1.08, -0.88), 0.32, 0.14),   # Upswept sporty tail cowl
        _tilted_box((0, 0.40, -0.96), (0, 0.58, -0.25), 0.22, 0.09),   # Rear monoshock swingarm
    ]
    wpos = [(0.0, 0.38, 1.02), (0.0, 0.38, -0.96)]
    return [
        {"name": "bike_body", "material": 0, "parts": body_parts},
        {"name": "bike_visor", "material": 1, "parts": [_tilted_box((0, 1.06, 0.72), (0, 1.26, 0.58), 0.26, 0.04)]},
        {"name": "bike_tires", "material": 2, "parts": [_wheel_x(x, y, z, 0.38, 0.18) for x, y, z in wpos]},
        {"name": "bike_rims", "material": 3, "parts": [_wheel_x(x, y, z, 0.26, 0.19, 18) for x, y, z in wpos]},
        {"name": "bike_calipers", "material": 6, "parts": [_box(0.08, 0.46, 0.92, 0.06, 0.12, 0.10), _box(-0.08, 0.46, -0.86, 0.06, 0.12, 0.10)]},
        {"name": "bike_battery", "material": 7, "parts": [_box(0, 0.62, 0.08, 0.36, 0.42, 0.74)]},
        {"name": "bike_drl", "material": 4, "parts": [_box(0, 1.02, 0.74, 0.22, 0.09, 0.05)]},
        {"name": "bike_glow", "material": 5, "parts": [_box(-0.19, 0.62, 0.08, 0.025, 0.34, 0.66), _box(0.19, 0.62, 0.08, 0.025, 0.34, 0.66), _box(0, 1.08, -0.92, 0.20, 0.04, 0.04)]},
    ]


# ==============================================================================
# 4. ELECTRIC AUTO (3-Wheeler Passenger & Cargo Electric Auto-Rickshaw)
# ==============================================================================
def build_auto() -> list[dict[str, Any]]:
    body_parts = [
        _box(0, 0.36, -0.10, 1.24, 0.14, 1.98),                         # Main floor deck
        _tilted_box((0, 0.38, 1.06), (0, 1.10, 0.86), 0.54, 0.18),      # Front aerodynamic nose cowl
        _box(0, 0.78, -0.96, 1.32, 0.68, 0.24),                         # Rear passenger/cargo bulkhead
        _box(-0.62, 0.68, -0.45, 0.08, 0.48, 0.96),                     # Left side cabin wall
        _box(0.62, 0.68, -0.45, 0.08, 0.48, 0.96),                      # Right side cabin wall
        _box(0, 1.76, -0.12, 1.30, 0.08, 1.88),                         # Elevated canopy roof
        _tilted_box((-0.52, 1.06, 0.80), (-0.58, 1.74, 0.66), 0.07, 0.07),  # Front-left A-pillar
        _tilted_box((0.52, 1.06, 0.80), (0.58, 1.74, 0.66), 0.07, 0.07),    # Front-right A-pillar
        _box(-0.60, 1.36, -0.92, 0.08, 0.78, 0.08),                     # Rear-left C-pillar
        _box(0.60, 1.36, -0.92, 0.08, 0.78, 0.08),                      # Rear-right C-pillar
        _box(0, 0.74, -0.64, 1.12, 0.16, 0.44),                         # Rear bench cushion
    ]
    wpos = [(0.0, 0.28, 1.04), (-0.66, 0.28, -0.78), (0.66, 0.28, -0.78)]
    return [
        {"name": "auto_body", "material": 0, "parts": body_parts},
        {"name": "auto_windshield", "material": 1, "parts": [_tilted_box((0, 1.12, 0.82), (0, 1.72, 0.68), 0.98, 0.03)]},
        {"name": "auto_tires", "material": 2, "parts": [_wheel_x(x, y, z, 0.28, 0.16) for x, y, z in wpos]},
        {"name": "auto_rims", "material": 3, "parts": [_wheel_x(x, y, z, 0.16, 0.17, 16) for x, y, z in wpos]},
        {"name": "auto_battery", "material": 7, "parts": [_box(0, 0.26, -0.25, 0.90, 0.12, 1.25)]},
        {"name": "auto_drl", "material": 4, "parts": [_box(0, 0.92, 0.94, 0.50, 0.06, 0.04), _box(-0.65, 0.62, 0.18, 0.04, 0.10, 0.12)]},
        {"name": "auto_glow", "material": 5, "parts": [_box(-0.66, 1.76, -0.12, 0.03, 0.04, 1.82), _box(0.66, 1.76, -0.12, 0.03, 0.04, 1.82), _box(0, 0.72, -1.09, 1.16, 0.05, 0.04)]},
    ]


# ==============================================================================
# 5. ELECTRIC LORRY (Heavy commercial cab-over EV box delivery truck)
# ==============================================================================
def build_lorry() -> list[dict[str, Any]]:
    # Slightly compact scaled down (0.78x) so truck fills studio platform cleanly alongside cars/bikes
    body_parts = [
        _box(0, 1.24, 1.48, 1.54, 1.38, 0.96),   # Cab-over forward nose cabin
        _box(0, 1.48, -0.58, 1.66, 1.72, 3.06),  # Tall aerodynamic insulated cargo box
        _box(0, 0.48, -0.40, 1.32, 0.22, 3.45),  # Heavy ladder chassis rail
        _box(0, 0.42, 1.88, 1.58, 0.28, 0.20),   # Front heavy aero bumper
    ]
    wpos = [(-0.78, 0.38, 1.46), (0.78, 0.38, 1.46), (-0.78, 0.38, -1.48), (0.78, 0.38, -1.48)]
    return [
        {"name": "lorry_body", "material": 0, "parts": body_parts},
        {"name": "lorry_windshield", "material": 1, "parts": [_box(0, 1.44, 1.97, 1.42, 0.56, 0.04), _box(-0.78, 1.44, 1.56, 0.03, 0.52, 0.66), _box(0.78, 1.44, 1.56, 0.03, 0.52, 0.66)]},
        {"name": "lorry_tires", "material": 2, "parts": [_wheel_x(x, y, z, 0.38, 0.26) for x, y, z in wpos]},
        {"name": "lorry_rims", "material": 3, "parts": [_wheel_x(x + (-0.015 if x < 0 else 0.015), y, z, 0.22, 0.27, 18) for x, y, z in wpos]},
        {"name": "lorry_calipers", "material": 6, "parts": [_box(x + (-0.02 if x < 0 else 0.02), y, z, 0.10, 0.14, 0.12) for x, y, z in wpos]},
        {"name": "lorry_battery", "material": 7, "parts": [_box(-0.68, 0.44, -0.05, 0.24, 0.30, 1.95), _box(0.68, 0.44, -0.05, 0.24, 0.30, 1.95)]},
        {"name": "lorry_drl", "material": 4, "parts": [_box(0, 0.78, 1.98, 1.46, 0.06, 0.04), _box(0, 1.88, 1.97, 1.24, 0.04, 0.04), _box(-0.78, 0.78, 1.05, 0.04, 0.14, 0.18)]},
        {"name": "lorry_glow", "material": 5, "parts": [_box(-0.84, 1.48, -0.58, 0.025, 0.05, 2.95), _box(0.84, 1.48, -0.58, 0.025, 0.05, 2.95), _box(0, 0.72, -2.12, 1.50, 0.06, 0.04)]},
    ]


SVG_SILHOUETTES = {
    "car": '<path d="M90 290 L135 235 Q195 190 310 185 L430 185 Q495 195 545 235 L600 250 Q625 260 625 295 L615 320 L90 320 Z" fill="#0B1310" stroke="#00E676" stroke-width="2.5"/><path d="M210 232 L260 198 L415 198 L475 232 Z" fill="#174D36"/><circle cx="195" cy="322" r="42" fill="#050807" stroke="#C1FF00" stroke-width="4"/><circle cx="515" cy="322" r="42" fill="#050807" stroke="#C1FF00" stroke-width="4"/><path d="M560 258 L618 265" stroke="#C1FF00" stroke-width="6" stroke-linecap="round"/>',
    "scooter": '<path d="M225 305 L340 305 L395 170 L435 170 L395 315 L235 315 Z" fill="#0B1310" stroke="#00E676" stroke-width="3"/><path d="M195 250 Q235 225 310 245 L335 295 L185 295 Z" fill="#174D36" stroke="#A8FF00" stroke-width="2"/><circle cx="220" cy="322" r="44" fill="#050807" stroke="#C1FF00" stroke-width="4"/><circle cx="470" cy="322" r="44" fill="#050807" stroke="#C1FF00" stroke-width="4"/><line x1="408" y1="168" x2="455" y2="295" stroke="#00E676" stroke-width="8" stroke-linecap="round"/>',
    "bike": '<path d="M180 255 L260 215 L395 195 L465 215 L405 280 L235 285 Z" fill="#0B1310" stroke="#00E676" stroke-width="3"/><rect x="275" y="238" width="110" height="58" rx="8" fill="#174D36" stroke="#00E676" stroke-width="2.5"/><circle cx="195" cy="316" r="52" fill="#050807" stroke="#C1FF00" stroke-width="4"/><circle cx="505" cy="316" r="52" fill="#050807" stroke="#C1FF00" stroke-width="4"/><line x1="425" y1="180" x2="495" y2="298" stroke="#A8FF00" stroke-width="8" stroke-linecap="round"/>',
    "auto": '<path d="M165 310 L165 170 Q175 135 240 135 L430 135 L495 225 L540 245 L545 310 Z" fill="#0B1310" stroke="#00E676" stroke-width="3"/><polygon points="415,148 482,225 415,225" fill="#174D36"/><circle cx="235" cy="326" r="36" fill="#050807" stroke="#C1FF00" stroke-width="4"/><circle cx="495" cy="326" r="36" fill="#050807" stroke="#C1FF00" stroke-width="4"/><line x1="200" y1="142" x2="415" y2="142" stroke="#C1FF00" stroke-width="4"/>',
    "lorry": '<rect x="115" y="135" width="335" height="175" rx="8" fill="#0B1310" stroke="#00E676" stroke-width="3"/><path d="M462 165 L555 165 Q585 170 595 215 L600 310 L462 310 Z" fill="#0B1310" stroke="#00E676" stroke-width="3"/><rect x="485" y="180" width="88" height="62" rx="4" fill="#174D36"/><line x1="130" y1="200" x2="435" y2="200" stroke="#C1FF00" stroke-width="4"/><circle cx="195" cy="322" r="42" fill="#050807" stroke="#C1FF00" stroke-width="4"/><circle cx="525" cy="322" r="42" fill="#050807" stroke="#C1FF00" stroke-width="4"/>',
}


def _write_fallback_svg(out_path: Path, category: str, label: str) -> None:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 420" width="720" height="420" fill="none">
  <rect width="720" height="420" fill="#050807"/>
  <ellipse cx="360" cy="364" rx="260" ry="22" fill="#174D36" fill-opacity="0.35" stroke="#00E676" stroke-opacity="0.45" stroke-width="1.5"/>
  {SVG_SILHOUETTES[category]}
  <text x="360" y="54" fill="#C1FF00" font-family="Inter,system-ui,sans-serif" font-size="14" font-weight="700" letter-spacing="3" text-anchor="middle">{label.upper()}</text>
</svg>
"""
    out_path.write_text(svg, encoding="utf-8")


def main() -> int:
    builders = {
        "car": ("VoltOps Electric Car", build_car),
        "scooter": ("VoltOps Electric Scooter", build_scooter),
        "bike": ("VoltOps Electric Bike", build_bike),
        "auto": ("VoltOps Electric Auto", build_auto),
        "lorry": ("VoltOps Electric Lorry", build_lorry),
    }
    for key, (title, fn) in builders.items():
        glb_path = OUT_DIR / f"voltops-ev-{key}.glb"
        svg_path = OUT_DIR / f"voltops-ev-{key}.svg"
        sz = _write_glb(glb_path, fn())
        _write_fallback_svg(svg_path, key, title)
        print(f"Generated {glb_path.name} ({sz} bytes) + {svg_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
