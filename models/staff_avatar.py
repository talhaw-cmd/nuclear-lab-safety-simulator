import math
from typing import Callable, Dict, List, Optional, Tuple
from vpython import box, canvas, compound, cylinder, sphere, vector

from core.simulation_state import StaffMember
from environments.base_room import clamp_position_to_bounds
from environments.main_lab_env import RestrictedZoneBounds


ROLE_COLORS: Dict[str, vector] = {
    "Scientist": vector(0.20, 0.62, 0.88),
    "Technician": vector(0.24, 0.76, 0.52),
    "Safety Officer": vector(0.92, 0.68, 0.16),
}


class StaffAvatarVisual:
    """3D VPython avatar for a StaffMember with kinematic movement & PPE badge."""

    def __init__(self, scene: canvas, member: StaffMember, start_pos: Tuple[float, float] = (0.0, 4.0)) -> None:
        self.scene = scene
        self.member = member
        self.pos_x, self.pos_z = float(start_pos[0]), float(start_pos[1])
        self.target_pos: Optional[Tuple[float, float]] = (
            float(start_pos[0]),
            float(start_pos[1]),
        )
        self.move_speed: float = 2.6 + 1.2 * member.skill  # units/sec
        self.yaw: float = 0.0
        self._prev_yaw: float = 0.0
        self._walk_phase: float = 0.0
        self.is_selected: bool = False

        self.root, self.ppe_badge, self.selection_ring = self._build_avatar()
        self._sync_transform(y_offset=0.0, force=True)
        self.update_ppe_visual()

    def _build_avatar(self) -> tuple[compound, box, cylinder]:
        suit_color = ROLE_COLORS.get(self.member.role, vector(0.55, 0.60, 0.68))

        torso = cylinder(
            canvas=self.scene,
            pos=vector(0.0, 0.55, 0.0),
            axis=vector(0.0, 0.70, 0.0),
            radius=0.24,
            color=suit_color,
        )
        head = sphere(
            canvas=self.scene,
            pos=vector(0.0, 1.46, 0.0),
            radius=0.19,
            color=vector(0.86, 0.72, 0.60),
        )
        # Direction visor on +Z local forward so yaw facing is clearly visible
        visor = box(
            canvas=self.scene,
            pos=vector(0.0, 1.48, 0.16),
            size=vector(0.20, 0.08, 0.08),
            color=vector(0.15, 0.20, 0.25),
        )
        root = compound([torso, head, visor], canvas=self.scene, origin=vector(0.0, 0.0, 0.0))

        ppe_badge = box(
            canvas=self.scene,
            pos=vector(self.pos_x, 1.82, self.pos_z),
            size=vector(0.18, 0.18, 0.18),
            color=vector(0.20, 0.85, 0.45),
            emissive=True,
        )

        selection_ring = cylinder(
            canvas=self.scene,
            pos=vector(self.pos_x, 0.01, self.pos_z),
            axis=vector(0.0, 0.02, 0.0),
            radius=0.45,
            color=vector(0.25, 0.85, 1.0),
            opacity=0.0,
        )

        return root, ppe_badge, selection_ring

    def set_selected(self, selected: bool) -> None:
        self.is_selected = selected
        self.selection_ring.opacity = 0.65 if selected else 0.0

    def set_destination(self, x: float, z: float, label: Optional[str] = None) -> None:
        self.target_pos = (float(x), float(z))
        if label is not None:
            self.member.assigned_target = label
        self.member.status = "moving"

    def update_ppe_visual(self) -> None:
        if self.member.has_ppe:
            self.ppe_badge.color = vector(0.20, 0.85, 0.45)
        else:
            self.ppe_badge.color = vector(0.98, 0.22, 0.22)

    def _sync_transform(self, y_offset: float = 0.0, force: bool = False) -> None:
        delta_yaw = self.yaw - self._prev_yaw
        if force or abs(delta_yaw) > 1e-7:
            self.root.rotate(angle=delta_yaw, axis=vector(0.0, 1.0, 0.0))
            self._prev_yaw = self.yaw

        self.root.pos = vector(self.pos_x, y_offset, self.pos_z)
        self.ppe_badge.pos = vector(self.pos_x, 1.82 + y_offset, self.pos_z)
        self.selection_ring.pos = vector(self.pos_x, 0.01, self.pos_z)

    def step_kinematics(
        self,
        dt: float,
        room_width: float,
        room_depth: float,
        restricted_zone: RestrictedZoneBounds,
        restricted_locked: bool,
        on_blocked_entry: Optional[Callable[[StaffMember, float, float], None]] = None,
    ) -> None:
        self.update_ppe_visual()
        y_bob = 0.0

        if self.target_pos is not None:
            tx, tz = self.target_pos
            dx = tx - self.pos_x
            dz = tz - self.pos_z
            dist = math.hypot(dx, dz)

            if dist > 0.08:
                # Face movement direction using atan2(dx, dz) for +Z forward alignment
                self.yaw = math.atan2(dx, dz)
                step_dist = min(self.move_speed * dt, dist)
                next_x = self.pos_x + (dx / dist) * step_dist
                next_z = self.pos_z + (dz / dist) * step_dist

                next_x, next_z = clamp_position_to_bounds(
                    next_x, next_z, room_width=room_width, room_depth=room_depth, margin=0.65
                )

                # Check restricted zone entry rules
                entering_restricted = (
                    not restricted_zone.contains(self.pos_x, self.pos_z, padding=0.05)
                    and restricted_zone.contains(next_x, next_z, padding=0.0)
                )

                if entering_restricted and restricted_locked:
                    # Block locked restricted zone and stop at boundary
                    self.target_pos = (self.pos_x, self.pos_z)
                    self.member.status = "idle"
                    if on_blocked_entry is not None:
                        on_blocked_entry(self.member, next_x, next_z)
                else:
                    self.pos_x, self.pos_z = next_x, next_z
                    self._walk_phase += dt * 11.0
                    y_bob = abs(math.sin(self._walk_phase)) * 0.045
            else:
                self.pos_x, self.pos_z = tx, tz
                self.target_pos = None
                if self.member.status == "moving":
                    self.member.status = "working"

        self._sync_transform(y_offset=y_bob)


class StaffManager:
    def __init__(self, scene: canvas, room_width: float, room_depth: float, restricted_zone: RestrictedZoneBounds) -> None:
        self.scene = scene
        self.room_width = room_width
        self.room_depth = room_depth
        self.restricted_zone = restricted_zone
        self.avatars: Dict[str, StaffAvatarVisual] = {}
        self.selected_id: Optional[str] = None

    def sync_from_state(self, staff_list: List[StaffMember]) -> None:
        active_ids = {m.staff_id for m in staff_list}
        for sid in list(self.avatars.keys()):
            if sid not in active_ids:
                av = self.avatars.pop(sid)
                av.root.visible = False
                av.ppe_badge.visible = False
                av.selection_ring.visible = False

        for idx, member in enumerate(staff_list):
            if member.staff_id not in self.avatars:
                # Spread newly recruited staff along a clean front-lab staging line
                col = (idx % 5) - 2
                row = idx // 5
                sx = col * 1.8
                sz = 4.5 - row * 1.5
                sx, sz = clamp_position_to_bounds(sx, sz, self.room_width, self.room_depth, margin=0.8)
                self.avatars[member.staff_id] = StaffAvatarVisual(self.scene, member, start_pos=(sx, sz))

    def select_staff(self, staff_id: Optional[str]) -> None:
        self.selected_id = staff_id
        for sid, av in self.avatars.items():
            av.set_selected(sid == staff_id)

    def find_closest_to_point(self, x: float, z: float, max_radius: float = 1.2) -> Optional[str]:
        best_id: Optional[str] = None
        best_dist = max_radius
        for sid, av in self.avatars.items():
            d = math.hypot(av.pos_x - x, av.pos_z - z)
            if d <= best_dist:
                best_dist = d
                best_id = sid
        return best_id

    def update(
        self,
        dt: float,
        restricted_locked: bool,
        on_blocked_entry: Optional[Callable[[StaffMember, float, float], None]] = None,
    ) -> None:
        for av in self.avatars.values():
            av.step_kinematics(
                dt=dt,
                room_width=self.room_width,
                room_depth=self.room_depth,
                restricted_zone=self.restricted_zone,
                restricted_locked=restricted_locked,
                on_blocked_entry=on_blocked_entry,
            )