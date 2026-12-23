"""Generate the VoltOps futuristic obsidian-black + neon-green Electric Commercial SUV GLB 2.0 asset.

Outputs:
    01-frontend/public/assets/voltops-ev-suv.glb

All geometry, PBR metallic/clearcoat materials, emissive neon accents (#C1FF00, #00E676, #A8FF00, #00CC44),
and smooth normals are packed into a valid glTF 2.0 binary (.glb) asset with named nodes for hotspot projection.
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_GLB = REPO_ROOT / "01-frontend" / "public" / "assets" / "voltops-ev-suv.glb"


def _compute_smooth_normals(verts: np.ndarray, indices: np.ndarray) -> np.ndarray:
    normals = np.zeros_like(verts, dtype=np.float32)
    tris = verts[indices.reshape(-1, 3)]
    e1 = tris[:, 1] - tris[:, 0]
    e2 = tris[:, 2] - tris[:, 0]
    fn = np.cross(e1, e2)
    np.add.at(normals, indices.reshape(-1, 3), fn[:, None, :])
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    norms = np.where(norms < 1e-8, 1.0, norms)
    return (normals / norms).astype(np.float32)


def _merge_parts(parts: list[tuple[np.ndarray, np.ndarray]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    v_list, i_list = [], []
    offset = 0
    for verts, idx in parts:
        v_list.append(verts.astype(np.float32))
        i_list.append((idx + offset).astype(np.uint32))
        offset += len(verts)
    all_v = np.vstack(v_list)
    all_i = np.concatenate(i_list)
    all_n = _compute_smooth_normals(all_v, all_i)
    return all_v, all_n, all_i


def _box_mesh(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> tuple[np.ndarray, np.ndarray]:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    # Duplicate vertices per face for crisp hard-surface edges
    faces = [
        # +X, -X, +Y, -Y, +Z, -Z
        ([(cx + hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz + hz), (cx + hx, cy - hy, cz + hz)]),
        ([(cx - hx, cy - hy, cz + hz), (cx - hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz - hz), (cx - hx, cy - hy, cz - hz)]),
        ([(cx - hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz)]),
        ([(cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz + hz), (cx - hx, cy - hy, cz + hz)]),
        ([(cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz)]),
        ([(cx + hx, cy - hy, cz - hz), (cx - hx, cy - hy, cz - hz), (cx - hx, cy + hy, cz - hz), (cx + hx, cy + hy, cz - hz)]),
    ]
    verts = []
    idx = []
    for k, quad in enumerate(faces):
        verts.extend(quad)
        b = k * 4
        idx.extend([b, b + 1, b + 2, b, b + 2, b + 3])
    return np.array(verts, dtype=np.float32), np.array(idx, dtype=np.uint32)


def _loft_cross_sections(stations: list[tuple[float, list[tuple[float, float]]]], closed_caps: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Loft a watertight mesh along Z stations with matching XY half-profile loops (mirrored across X=0)."""
    # Build full closed loop around X per station: right side bottom->top, left side top->bottom
    loops = []
    for z, right_pts in stations:
        full_pts = [(x, y, z) for x, y in right_pts] + [(-x, y, z) for x, y in reversed(right_pts[1:-1])]
        loops.append(full_pts)

    n_ring = len(loops[0])
    verts = np.array([pt for loop in loops for pt in loop], dtype=np.float32)
    idx: list[int] = []
    for s in range(len(loops) - 1):
        r0 = s * n_ring
        r1 = (s + 1) * n_ring
        for i in range(n_ring):
            ni = (i + 1) % n_ring
            a, b, c, d = r0 + i, r0 + ni, r1 + ni, r1 + i
            idx.extend([a, b, c, a, c, d])

    if closed_caps:
        # Rear cap (station 0)
        rear_center = verts[:n_ring].mean(axis=0)
        rc_idx = len(verts)
        verts = np.vstack([verts, rear_center[None, :]])
        for i in range(n_ring):
            ni = (i + 1) % n_ring
            idx.extend([rc_idx, ni, i])
        # Front cap (last station)
        front_off = (len(loops) - 1) * n_ring
        front_center = verts[front_off : front_off + n_ring].mean(axis=0)
        fc_idx = len(verts)
        verts = np.vstack([verts, front_center[None, :]])
        for i in range(n_ring):
            ni = (i + 1) % n_ring
            idx.extend([fc_idx, front_off + i, front_off + ni])

    return verts, np.array(idx, dtype=np.uint32)


def _cylinder_x(cx: float, cy: float, cz: float, radius: float, width: float, segs: int = 28) -> tuple[np.ndarray, np.ndarray]:
    """Cylinder aligned along X axis (used for EV wheels & aero rims)."""
    hx = width * 0.5
    verts: list[tuple[float, float, float]] = []
    idx: list[int] = []

    for x in (cx - hx, cx + hx):
        for i in range(segs):
            th = (2.0 * math.pi * i) / segs
            verts.append((x, cy + radius * math.sin(th), cz + radius * math.cos(th)))

    for i in range(segs):
        ni = (i + 1) % segs
        a, b = i, ni
        c, d = segs + ni, segs + i
        idx.extend([a, c, b, a, d, c])

    c_l = len(verts)
    verts.append((cx - hx, cy, cz))
    c_r = len(verts)
    verts.append((cx + hx, cy, cz))
    for i in range(segs):
        ni = (i + 1) % segs
        idx.extend([c_l, i, ni])
        idx.extend([c_r, segs + ni, segs + i])

    return np.array(verts, dtype=np.float32), np.array(idx, dtype=np.uint32)


def build_ev_scene_nodes() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return list of materials and named mesh nodes for the VoltOps Electric SUV."""
    materials = [
        # 0: Glossy Obsidian Black Paint
        {
            "name": "ObsidianClearcoat",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.025, 0.032, 0.029, 1.0],
                "metallicFactor": 0.85,
                "roughnessFactor": 0.18,
            },
        },
        # 1: Smoked Panoramic Cabin Glass
        {
            "name": "SmokedGlass",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.04, 0.09, 0.07, 1.0],
                "metallicFactor": 0.35,
                "roughnessFactor": 0.07,
            },
        },
        # 2: Matte Carbon Tire & Aero Undertray
        {
            "name": "MatteCarbon",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.045, 0.05, 0.048, 1.0],
                "metallicFactor": 0.15,
                "roughnessFactor": 0.78,
            },
        },
        # 3: Dark Gunmetal Forged Aero Rim
        {
            "name": "ForgedAlloy",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.18, 0.22, 0.20, 1.0],
                "metallicFactor": 0.92,
                "roughnessFactor": 0.24,
            },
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
        # 7: Deep Forest HV Battery Armor (#174D36)
        {
            "name": "ForestBatteryArmor",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.09, 0.30, 0.21, 1.0],
                "metallicFactor": 0.65,
                "roughnessFactor": 0.35,
            },
        },
    ]

    # Sculpted SUV body hull (half-profile points from bottom center up right flank to top center)
    body_stations = [
        (-2.30, [(0.0, 0.34), (0.78, 0.36), (0.90, 0.68), (0.86, 0.96), (0.68, 1.12), (0.0, 1.16)]),
        (-2.05, [(0.0, 0.26), (0.88, 0.28), (0.98, 0.64), (0.94, 1.02), (0.74, 1.34), (0.0, 1.40)]),
        (-1.45, [(0.0, 0.23), (0.92, 0.25), (1.02, 0.66), (0.96, 1.04), (0.76, 1.48), (0.0, 1.54)]),
        (-0.55, [(0.0, 0.22), (0.93, 0.23), (1.00, 0.66), (0.95, 1.04), (0.78, 1.52), (0.0, 1.57)]),
        (0.35,  [(0.0, 0.22), (0.93, 0.23), (1.00, 0.66), (0.95, 1.02), (0.77, 1.48), (0.0, 1.53)]),
        (0.95,  [(0.0, 0.23), (0.92, 0.24), (0.99, 0.64), (0.94, 0.98), (0.76, 1.04), (0.0, 1.08)]),
        (1.65,  [(0.0, 0.23), (0.90, 0.25), (0.97, 0.60), (0.91, 0.88), (0.74, 0.94), (0.0, 0.97)]),
        (2.15,  [(0.0, 0.24), (0.82, 0.26), (0.90, 0.56), (0.84, 0.78), (0.64, 0.82), (0.0, 0.85)]),
        (2.33,  [(0.0, 0.30), (0.70, 0.32), (0.76, 0.54), (0.70, 0.72), (0.50, 0.74), (0.0, 0.76)]),
    ]
    body_v, body_i = _loft_cross_sections(body_stations)

    # Flush Smoked Panoramic Glass Canopy
    glass_stations = [
        (-1.95, [(0.0, 1.02), (0.76, 1.02), (0.68, 1.34), (0.0, 1.38)]),
        (-1.35, [(0.0, 1.04), (0.84, 1.04), (0.73, 1.47), (0.0, 1.52)]),
        (-0.45, [(0.0, 1.04), (0.85, 1.04), (0.75, 1.51), (0.0, 1.56)]),
        (0.32,  [(0.0, 1.02), (0.84, 1.02), (0.74, 1.47), (0.0, 1.52)]),
        (0.88,  [(0.0, 0.98), (0.80, 0.98), (0.70, 1.06), (0.0, 1.09)]),
    ]
    glass_v, glass_i = _loft_cross_sections(glass_stations)

    # Matte Aero Diffuser / Rocker Skid Plates
    aero_parts = [
        _box_mesh(0.0, 0.21, 2.24, 1.56, 0.08, 0.24),   # Front splitter
        _box_mesh(0.0, 0.24, -2.25, 1.56, 0.12, 0.22),  # Rear diffuser
        _box_mesh(-0.95, 0.25, 0.0, 0.10, 0.08, 2.20),  # Left side skirt
        _box_mesh(0.95, 0.25, 0.0, 0.10, 0.08, 2.20),   # Right side skirt
    ]

    # 4 Wheels + Alloy Rims + Acid Green Calipers
    wheel_positions = [(-0.88, 0.37, 1.42), (0.88, 0.37, 1.42), (-0.88, 0.37, -1.42), (0.88, 0.37, -1.42)]
    tire_parts = [_cylinder_x(x, y, z, 0.37, 0.26, 30) for x, y, z in wheel_positions]
    rim_parts = [_cylinder_x(x + (-0.015 if x < 0 else 0.015), y, z, 0.24, 0.25, 18) for x, y, z in wheel_positions]
    caliper_parts = [_box_mesh(x + (-0.02 if x < 0 else 0.02), y + 0.04, z - 0.12, 0.12, 0.14, 0.10) for x, y, z in wheel_positions]

    # Structural Underfloor HV Battery Pack (visible silhouette trim at rocker level)
    bat_parts = [
        _box_mesh(0.0, 0.18, 0.0, 1.38, 0.10, 2.40),
    ]
    bat_glow_parts = [
        _box_mesh(-0.71, 0.18, 0.0, 0.03, 0.05, 2.36),
        _box_mesh(0.71, 0.18, 0.0, 0.03, 0.05, 2.36),
    ]

    # Front Chartreuse LED Lightbar + Fang DRLs + V-Emblem
    front_drl_parts = [
        _box_mesh(0.0, 0.75, 2.34, 1.32, 0.04, 0.04),
        _box_mesh(-0.62, 0.62, 2.32, 0.05, 0.22, 0.05),
        _box_mesh(0.62, 0.62, 2.32, 0.05, 0.22, 0.05),
    ]

    # Rear Emerald Tailbar + Left/Right Rocker Accent Lines
    rear_tail_parts = [
        _box_mesh(0.0, 0.94, -2.31, 1.48, 0.045, 0.04),
        _box_mesh(-0.99, 0.24, 0.0, 0.02, 0.025, 1.90),
        _box_mesh(0.99, 0.24, 0.0, 0.02, 0.025, 1.90),
    ]

    # CCS2 Fast Charging Port Flap & Glowing Ring (Front-Left Fender: X=-0.97, Y=0.86, Z=1.02)
    charge_port_parts = [
        _box_mesh(-0.97, 0.86, 1.02, 0.04, 0.14, 0.18),
        _box_mesh(0.97, 0.86, 1.02, 0.04, 0.14, 0.18),
    ]

    nodes = [
        {"name": "ev_body", "material": 0, "parts": [(body_v, body_i)]},
        {"name": "ev_glass", "material": 1, "parts": [(glass_v, glass_i)]},
        {"name": "ev_aero", "material": 2, "parts": aero_parts},
        {"name": "ev_wheels_tires", "material": 2, "parts": tire_parts},
        {"name": "ev_wheels_rims", "material": 3, "parts": rim_parts},
        {"name": "ev_wheels_calipers", "material": 6, "parts": caliper_parts},
        {"name": "ev_battery_pack", "material": 7, "parts": bat_parts},
        {"name": "ev_battery_glow", "material": 5, "parts": bat_glow_parts},
        {"name": "ev_front_drl", "material": 4, "parts": front_drl_parts},
        {"name": "ev_rear_tailbar", "material": 5, "parts": rear_tail_parts},
        {"name": "ev_charge_port", "material": 4, "parts": charge_port_parts},
    ]
    return materials, nodes


def export_glb(path: Path) -> int:
    materials, raw_nodes = build_ev_scene_nodes()
    buffer_chunks = bytearray()
    accessors: list[dict[str, Any]] = []
    buffer_views: list[dict[str, Any]] = []
    meshes: list[dict[str, Any]] = []
    gltf_nodes: list[dict[str, Any]] = []

    def _append_bytes(raw: bytes, target: int) -> int:
        while len(buffer_chunks) % 4 != 0:
            buffer_chunks.append(0)
        bv_idx = len(buffer_views)
        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": len(buffer_chunks),
                "byteLength": len(raw),
                "target": target,
            }
        )
        buffer_chunks.extend(raw)
        return bv_idx

    for idx, node in enumerate(raw_nodes):
        verts, normals, indices = _merge_parts(node["parts"])
        vmin = verts.min(axis=0).tolist()
        vmax = verts.max(axis=0).tolist()

        bv_pos = _append_bytes(verts.tobytes(), 34962)
        acc_pos = len(accessors)
        accessors.append(
            {
                "bufferView": bv_pos,
                "componentType": 5126,
                "count": int(len(verts)),
                "type": "VEC3",
                "min": vmin,
                "max": vmax,
            }
        )

        bv_nrm = _append_bytes(normals.tobytes(), 34962)
        acc_nrm = len(accessors)
        accessors.append(
            {
                "bufferView": bv_nrm,
                "componentType": 5126,
                "count": int(len(normals)),
                "type": "VEC3",
            }
        )

        bv_idx = _append_bytes(indices.tobytes(), 34963)
        acc_idx = len(accessors)
        accessors.append(
            {
                "bufferView": bv_idx,
                "componentType": 5125,
                "count": int(len(indices)),
                "type": "SCALAR",
            }
        )

        meshes.append(
            {
                "name": node["name"],
                "primitives": [
                    {
                        "attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm},
                        "indices": acc_idx,
                        "material": node["material"],
                    }
                ],
            }
        )
        gltf_nodes.append({"name": node["name"], "mesh": idx})

    while len(buffer_chunks) % 4 != 0:
        buffer_chunks.append(0)

    gltf_doc = {
        "asset": {"version": "2.0", "generator": "VoltOps Intelligence EV Studio Exporter"},
        "scene": 0,
        "scenes": [{"name": "VoltOpsEVScene", "nodes": list(range(len(gltf_nodes)))}],
        "nodes": gltf_nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(buffer_chunks)}],
    }

    json_bytes = json.dumps(gltf_doc, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(buffer_chunks)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    json_chunk = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    bin_chunk = struct.pack("<II", len(buffer_chunks), 0x004E4942) + bytes(buffer_chunks)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(header + json_chunk + bin_chunk)
    return path.stat().st_size


if __name__ == "__main__":
    size = export_glb(OUT_GLB)
    print(f"Generated {OUT_GLB} ({size} bytes)")
