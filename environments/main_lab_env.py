from dataclasses import dataclass
from typing import Dict
from vpython import box, canvas, color, compound, vector

from environments.base_room import (
    build_grid_floor,
    build_perimeter_walls,
    clamp_position_to_bounds,
    setup_lab_lighting,
)


@dataclass(frozen=True)
class RestrictedZoneBounds:
    min_x: float
    max_x: float
    min_z: float
    max_z: float

    def contains(self, x: float, z: float, padding: float = 0.0) -> bool:
        return (
            (self.min_x - padding) <= x <= (self.max_x + padding)
            and (self.min_z - padding) <= z <= (self.max_z + padding)
        )


class MainLabEnvironment:
    def __init__(
        self,
        scene: canvas,
        width: float = 18.0,
        depth: float = 16.0,
        height: float = 4.2,
    ) -> None:
        self.scene = scene
        self.width = width
        self.depth = depth
        self.height = height

        # Restricted hazard/containment bay at the rear-center of the lab
        self.restricted_zone = RestrictedZoneBounds(
            min_x=-3.6,
            max_x=3.6,
            min_z=-7.2,
            max_z=-2.8,
        )

        self.floor = build_grid_floor(scene=self.scene, width=self.width, depth=self.depth)
        self.walls = build_perimeter_walls(
            scene=self.scene,
            width=self.width,
            depth=self.depth,
            height=self.height,
        )
        self.lights = setup_lab_lighting(scene=self.scene)
        self.zone_marker = self._build_restricted_zone_marker()
        self.status_indicator = self._build_status_indicator()

    def _build_restricted_zone_marker(self) -> compound:
        """Creates floor boundary strips and a status header for the restricted zone."""
        rz = self.restricted_zone
        cx = 0.5 * (rz.min_x + rz.max_x)
        cz = 0.5 * (rz.min_z + rz.max_z)
        w = rz.max_x - rz.min_x
        d = rz.max_z - rz.min_z

        stripe_color = vector(0.92, 0.72, 0.12)
        h = 0.012
        t = 0.12

        north = box(
            canvas=self.scene,
            pos=vector(cx, h * 0.5, rz.min_z),
            size=vector(w + t, h, t),
            color=stripe_color,
        )
        south_left = box(
            canvas=self.scene,
            pos=vector(rz.min_x + (w - 1.6) * 0.25, h * 0.5, rz.max_z),
            size=vector((w - 1.6) * 0.5, h, t),
            color=stripe_color,
        )
        south_right = box(
            canvas=self.scene,
            pos=vector(rz.max_x - (w - 1.6) * 0.25, h * 0.5, rz.max_z),
            size=vector((w - 1.6) * 0.5, h, t),
            color=stripe_color,
        )
        west = box(
            canvas=self.scene,
            pos=vector(rz.min_x, h * 0.5, cz),
            size=vector(t, h, d),
            color=stripe_color,
        )
        east = box(
            canvas=self.scene,
            pos=vector(rz.max_x, h * 0.5, cz),
            size=vector(t, h, d),
            color=stripe_color,
        )
        return compound([north, south_left, south_right, west, east], canvas=self.scene)

    def _build_status_indicator(self) -> box:
        """Creates a wall-mounted status beacon above the restricted zone entrance."""
        return box(
            canvas=self.scene,
            pos=vector(0.0, 2.75, self.restricted_zone.max_z - 0.1),
            size=vector(1.4, 0.28, 0.16),
            color=vector(0.15, 0.85, 0.45),
            emissive=True,
        )

    def clamp_to_lab(self, x: float, z: float, margin: float = 0.6) -> tuple[float, float]:
        return clamp_position_to_bounds(
            x=x,
            z=z,
            room_width=self.width,
            room_depth=self.depth,
            margin=margin,
        )

    def update_visuals(self, restricted_locked: bool, alarm_active: bool) -> None:
        """Updates beacon color and zone light based on security and alarm states."""
        beacon_light = self.lights["zone_beacon_light"]
        if alarm_active:
            c = vector(1.0, 0.18, 0.18)
            beacon_light.color = vector(1.0, 0.2, 0.2)
        elif restricted_locked:
            c = vector(0.95, 0.65, 0.12)
            beacon_light.color = vector(0.95, 0.65, 0.15)
        else:
            c = vector(0.15, 0.85, 0.45)
            beacon_light.color = vector(0.15, 0.85, 0.45)

        self.status_indicator.color = c


if __name__ == "__main__":
    test_scene = canvas(
        title="Step 2 Test — Main Lab Environment",
        width=1000,
        height=650,
        background=color.gray(0.10),
    )
    lab_env = MainLabEnvironment(scene=test_scene)
    lab_env.update_visuals(restricted_locked=True, alarm_active=False)