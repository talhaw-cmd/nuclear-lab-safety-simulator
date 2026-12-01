import math
from typing import Dict, Optional
from vpython import box, canvas, compound, cylinder, vector

from core.simulation_state import LabEquipment


class EquipmentVisual:
    """3D VPython representation of a LabEquipment item with transforms & state animation."""

    def __init__(self, scene: canvas, data: LabEquipment) -> None:
        self.scene = scene
        self.data = data
        self.base_pos = vector(*data.position)
        self.scale_vec = vector(*data.scale)
        self.is_selected: bool = False
        self._phase: float = 0.0
        self._prev_yaw: float = 0.0

        self.body, self.beacon = self._build_model()
        self._apply_yaw(math.radians(self.data.rotation_y), force=True)
        self.update_status_visuals(time_sec=0.0, dt=0.0)

    def _build_model(self) -> tuple[compound, box]:
        sx, sy, sz = self.scale_vec.x, self.scale_vec.y, self.scale_vec.z
        eq_type = self.data.eq_type

        if eq_type == "containment":
            cabinet = box(
                canvas=self.scene,
                pos=vector(0.0, 0.9 * sy, 0.0),
                size=vector(1.4 * sx, 1.8 * sy, 1.2 * sz),
                color=vector(0.28, 0.34, 0.40),
            )
            core = cylinder(
                canvas=self.scene,
                pos=vector(0.0, 0.45 * sy, 0.0),
                axis=vector(0.0, 1.0 * sy, 0.0),
                radius=0.42 * min(sx, sz),
                color=vector(0.18, 0.55, 0.65),
            )
            parts = [cabinet, core]
            beacon_y = 1.92 * sy
        elif eq_type == "fume_hood":
            hood = box(
                canvas=self.scene,
                pos=vector(0.0, 1.0 * sy, 0.0),
                size=vector(1.6 * sx, 2.0 * sy, 1.0 * sz),
                color=vector(0.36, 0.40, 0.45),
            )
            visor = box(
                canvas=self.scene,
                pos=vector(0.0, 1.25 * sy, 0.48 * sz),
                size=vector(1.35 * sx, 0.65 * sy, 0.06 * sz),
                color=vector(0.45, 0.72, 0.80),
                opacity=0.45,
            )
            parts = [hood, visor]
            beacon_y = 2.12 * sy
        elif eq_type == "console":
            desk = box(
                canvas=self.scene,
                pos=vector(0.0, 0.45 * sy, 0.0),
                size=vector(1.5 * sx, 0.9 * sy, 0.8 * sz),
                color=vector(0.22, 0.25, 0.30),
            )
            monitor = box(
                canvas=self.scene,
                pos=vector(0.0, 1.15 * sy, -0.1 * sz),
                size=vector(1.1 * sx, 0.55 * sy, 0.08 * sz),
                color=vector(0.14, 0.48, 0.62),
            )
            parts = [desk, monitor]
            beacon_y = 1.55 * sy
        else:  # "analyzer" or default
            stand = box(
                canvas=self.scene,
                pos=vector(0.0, 0.65 * sy, 0.0),
                size=vector(1.1 * sx, 1.3 * sy, 0.95 * sz),
                color=vector(0.30, 0.35, 0.42),
            )
            tower = cylinder(
                canvas=self.scene,
                pos=vector(0.0, 1.3 * sy, 0.0),
                axis=vector(0.0, 0.45 * sy, 0.0),
                radius=0.28 * min(sx, sz),
                color=vector(0.55, 0.58, 0.62),
            )
            parts = [stand, tower]
            beacon_y = 1.88 * sy

        merged = compound(parts, canvas=self.scene, origin=vector(0.0, 0.0, 0.0))
        merged.pos = vector(self.base_pos.x, 0.0, self.base_pos.z)

        beacon = box(
            canvas=self.scene,
            pos=vector(self.base_pos.x, beacon_y, self.base_pos.z),
            size=vector(0.24, 0.14, 0.24),
            color=vector(0.18, 0.85, 0.45),
            emissive=True,
        )
        return merged, beacon

    def _apply_yaw(self, yaw_rad: float, force: bool = False) -> None:
        delta = yaw_rad - self._prev_yaw
        if force or abs(delta) > 1e-7:
            self.body.rotate(angle=delta, axis=vector(0.0, 1.0, 0.0))
            self._prev_yaw = yaw_rad

    def set_selected(self, selected: bool) -> None:
        self.is_selected = selected
        self.beacon.size = (
            vector(0.34, 0.20, 0.34) if selected else vector(0.24, 0.14, 0.24)
        )

    def translate_to(self, x: float, z: float) -> None:
        self.base_pos = vector(x, 0.0, z)
        self.data.position = (x, 0.0, z)
        self.body.pos = vector(x, 0.0, z)

    def set_rotation_deg(self, deg: float) -> None:
        self.data.rotation_y = deg
        self._apply_yaw(math.radians(deg))

    def update_status_visuals(self, time_sec: float, dt: float) -> None:
        status = self.data.status
        if not self.data.is_powered:
            self.beacon.color = vector(0.35, 0.35, 0.38)
            self.body.pos = vector(self.base_pos.x, 0.0, self.base_pos.z)
            return

        if status == "malfunction":
            self._phase += dt * 18.0
            jitter_x = 0.035 * math.sin(self._phase)
            jitter_z = 0.035 * math.cos(self._phase * 1.3)
            self.body.pos = vector(self.base_pos.x + jitter_x, 0.0, self.base_pos.z + jitter_z)
            pulse = 0.5 + 0.5 * math.sin(time_sec * 12.0)
            self.beacon.color = vector(1.0, 0.15 * pulse, 0.15 * pulse)
        elif status == "warning":
            self._phase += dt * 6.0
            bob_y = 0.02 * math.sin(self._phase)
            self.body.pos = vector(self.base_pos.x, bob_y, self.base_pos.z)
            self.beacon.color = vector(0.95, 0.72, 0.12)
        else:
            self.body.pos = vector(self.base_pos.x, 0.0, self.base_pos.z)
            self.beacon.color = vector(0.18, 0.85, 0.45)

        beacon_base_y = self.beacon.pos.y
        self.beacon.pos = vector(self.body.pos.x, beacon_base_y, self.body.pos.z)


class EquipmentManager:
    def __init__(self, scene: canvas) -> None:
        self.scene = scene
        self.items: Dict[str, EquipmentVisual] = {}
        self.selected_id: Optional[str] = None

    def sync_from_state(self, equipment_list: list[LabEquipment]) -> None:
        existing_ids = {item.eq_id for item in equipment_list}
        for eq_id in list(self.items.keys()):
            if eq_id not in existing_ids:
                vis = self.items.pop(eq_id)
                vis.body.visible = False
                vis.beacon.visible = False

        for eq in equipment_list:
            if eq.eq_id not in self.items:
                self.items[eq.eq_id] = EquipmentVisual(self.scene, eq)

    def select_equipment(self, eq_id: Optional[str]) -> None:
        self.selected_id = eq_id
        for eid, vis in self.items.items():
            vis.set_selected(eid == eq_id)

    def find_closest_to_point(self, x: float, z: float, max_radius: float = 1.6) -> Optional[str]:
        best_id: Optional[str] = None
        best_dist = max_radius
        for eid, vis in self.items.items():
            dx = vis.base_pos.x - x
            dz = vis.base_pos.z - z
            dist = math.hypot(dx, dz)
            if dist <= best_dist:
                best_dist = dist
                best_id = eid
        return best_id

    def update(self, time_sec: float, dt: float) -> None:
        for vis in self.items.values():
            vis.update_status_visuals(time_sec=time_sec, dt=dt)