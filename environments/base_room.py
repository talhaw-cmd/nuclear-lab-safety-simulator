from typing import Dict, List, Tuple
from vpython import (
    box,
    canvas,
    color,
    compound,
    distant_light,
    local_light,
    vector,
)


def build_grid_floor(
    scene: canvas,
    width: float,
    depth: float,
    thickness: float = 0.2,
    tile_step: float = 2.0,
    base_color: vector = vector(0.18, 0.20, 0.23),
    line_color: vector = vector(0.28, 0.31, 0.36),
) -> compound:
    """Builds a floor whose top surface sits flush at y = 0.0."""
    parts = []

    slab = box(
        canvas=scene,
        pos=vector(0.0, -thickness * 0.5, 0.0),
        size=vector(width, thickness, depth),
        color=base_color,
        shininess=0.15,
    )
    parts.append(slab)

    half_w = width * 0.5
    half_d = depth * 0.5
    line_y = 0.003
    line_h = 0.006
    line_t = 0.03

    x = -half_w + tile_step
    while x < half_w - 1e-6:
        parts.append(
            box(
                canvas=scene,
                pos=vector(x, line_y, 0.0),
                size=vector(line_t, line_h, depth),
                color=line_color,
                shininess=0.0,
            )
        )
        x += tile_step

    z = -half_d + tile_step
    while z < half_d - 1e-6:
        parts.append(
            box(
                canvas=scene,
                pos=vector(0.0, line_y, z),
                size=vector(width, line_h, line_t),
                color=line_color,
                shininess=0.0,
            )
        )
        z += tile_step

    return compound(parts, canvas=scene)


def build_perimeter_walls(
    scene: canvas,
    width: float,
    depth: float,
    height: float = 4.2,
    thickness: float = 0.25,
    wall_color: vector = vector(0.24, 0.27, 0.31),
    trim_color: vector = vector(0.12, 0.55, 0.65),
) -> List[compound]:
    """Builds back, left, and right walls aligned on y = 0..height."""
    half_w = width * 0.5
    half_d = depth * 0.5
    center_y = height * 0.5
    walls: List[compound] = []

    # Back wall (-z)
    back_main = box(
        canvas=scene,
        pos=vector(0.0, center_y, -half_d - thickness * 0.5),
        size=vector(width + thickness * 2.0, height, thickness),
        color=wall_color,
        shininess=0.1,
    )
    back_trim = box(
        canvas=scene,
        pos=vector(0.0, 1.1, -half_d + 0.01),
        size=vector(width, 0.14, 0.02),
        color=trim_color,
    )
    walls.append(compound([back_main, back_trim], canvas=scene))

    # Left wall (-x)
    left_main = box(
        canvas=scene,
        pos=vector(-half_w - thickness * 0.5, center_y, 0.0),
        size=vector(thickness, height, depth),
        color=wall_color,
        shininess=0.1,
    )
    left_trim = box(
        canvas=scene,
        pos=vector(-half_w + 0.01, 1.1, 0.0),
        size=vector(0.02, 0.14, depth),
        color=trim_color,
    )
    walls.append(compound([left_main, left_trim], canvas=scene))

    # Right wall (+x)
    right_main = box(
        canvas=scene,
        pos=vector(half_w + thickness * 0.5, center_y, 0.0),
        size=vector(thickness, height, depth),
        color=wall_color,
        shininess=0.1,
    )
    right_trim = box(
        canvas=scene,
        pos=vector(half_w - 0.01, 1.1, 0.0),
        size=vector(0.02, 0.14, depth),
        color=trim_color,
    )
    walls.append(compound([right_main, right_trim], canvas=scene))

    return walls


def setup_lab_lighting(scene: canvas) -> Dict[str, object]:
    """Configures ambient, key directional, and overhead lab lights."""
    scene.ambient = color.gray(0.32)
    scene.lights = []

    key_light = distant_light(
        canvas=scene,
        direction=vector(-0.45, -0.75, -0.45).norm(),
        color=color.gray(0.65),
    )
    fill_light = distant_light(
        canvas=scene,
        direction=vector(0.55, -0.5, 0.4).norm(),
        color=color.gray(0.28),
    )
    ceiling_lamp = local_light(
        canvas=scene,
        pos=vector(0.0, 3.6, 0.0),
        color=color.gray(0.55),
    )
    zone_beacon_light = local_light(
        canvas=scene,
        pos=vector(0.0, 2.8, -5.5),
        color=vector(0.15, 0.85, 0.45),
    )

    return {
        "key_light": key_light,
        "fill_light": fill_light,
        "ceiling_lamp": ceiling_lamp,
        "zone_beacon_light": zone_beacon_light,
    }


def clamp_position_to_bounds(
    x: float,
    z: float,
    room_width: float,
    room_depth: float,
    margin: float = 0.6,
) -> Tuple[float, float]:
    """Clamps (x, z) inside playable room boundaries with clearance margin."""
    max_x = max(0.2, room_width * 0.5 - margin)
    max_z = max(0.2, room_depth * 0.5 - margin)
    clamped_x = max(-max_x, min(max_x, x))
    clamped_z = max(-max_z, min(max_z, z))
    return clamped_x, clamped_z