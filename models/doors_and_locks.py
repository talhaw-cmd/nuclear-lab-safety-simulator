import math
from dataclasses import dataclass, field
from typing import Optional
from vpython import box, canvas, vector


def _clamp_angle(angle: float, target: float, step: float) -> float:
    diff = target - angle
    if abs(diff) <= step:
        return target
    return angle + math.copysign(step, diff)


@dataclass
class LabDoor:
    door_id: str
    scene: canvas
    hinge_pos: vector  # World (x, 0, z) at hinge pivot
    width: float = 1.6
    height: float = 2.4
    thickness: float = 0.10
    open_angle_rad: float = math.radians(85.0)
    is_restricted: bool = False
    is_locked: bool = False
    is_open: bool = False
    current_angle: float = 0.0
    target_angle: float = 0.0
    leaf: Optional[box] = field(default=None, init=False)
    lock_indicator: Optional[box] = field(default=None, init=False)
    _prev_leaf_angle: float = field(default=0.0, init=False)

    def __post_init__(self) -> None:
        leaf_color = (
            vector(0.65, 0.36, 0.14) if self.is_restricted else vector(0.32, 0.42, 0.50)
        )
        self.leaf = box(
            canvas=self.scene,
            pos=vector(self.hinge_pos.x + self.width * 0.5, self.height * 0.5, self.hinge_pos.z),
            size=vector(self.width, self.height, self.thickness),
            color=leaf_color,
            shininess=0.25,
        )
        self.lock_indicator = box(
            canvas=self.scene,
            pos=vector(self.hinge_pos.x + self.width * 0.5, self.height * 0.55, self.hinge_pos.z),
            size=vector(0.18, 0.18, self.thickness + 0.03),
            color=self._indicator_color(),
            emissive=True,
        )
        self._sync_transform(force=True)

    def _indicator_color(self) -> vector:
        if self.is_locked:
            return vector(0.95, 0.22, 0.22)
        if self.is_open:
            return vector(0.20, 0.85, 0.50)
        return vector(0.92, 0.72, 0.15)

    def set_locked(self, locked: bool) -> None:
        self.is_locked = locked
        if locked and self.is_open:
            self.is_open = False
            self.target_angle = 0.0
        if self.lock_indicator is not None:
            self.lock_indicator.color = self._indicator_color()

    def toggle_open(self) -> bool:
        """Attempts to open/close door. Returns True if state changed."""
        if self.is_locked and not self.is_open:
            return False
        self.is_open = not self.is_open
        self.target_angle = self.open_angle_rad if self.is_open else 0.0
        if self.lock_indicator is not None:
            self.lock_indicator.color = self._indicator_color()
        return True

    def _sync_transform(self, force: bool = False) -> None:
        if self.leaf is None or self.lock_indicator is None:
            return

        half_w = self.width * 0.5
        # Rotate door leaf around +Y from its initial +X orientation
        delta_rot = self.current_angle - self._prev_leaf_angle
        if force or abs(delta_rot) > 1e-7:
            self.leaf.rotate(angle=delta_rot, axis=vector(0.0, 1.0, 0.0))
            self._prev_leaf_angle = self.current_angle

        # Hinge pivot math in XZ plane: center moves along (cos(theta), -sin(theta)) * half_w
        cx = self.hinge_pos.x + half_w * math.cos(self.current_angle)
        cz = self.hinge_pos.z - half_w * math.sin(self.current_angle)
        cy = self.height * 0.5

        self.leaf.pos = vector(cx, cy, cz)
        self.lock_indicator.pos = vector(cx, self.height * 0.55, cz)

    def update(self, dt: float, angular_speed: float = 3.2) -> None:
        step = max(0.0, angular_speed * dt)
        next_angle = _clamp_angle(self.current_angle, self.target_angle, step)
        if abs(next_angle - self.current_angle) > 1e-7 or abs(self.current_angle - self.target_angle) > 1e-7:
            self.current_angle = next_angle
            self._sync_transform()


if __name__ == "__main__":
    from vpython import color, rate

    demo_scene = canvas(
        title="Step 3A Test — Hinged Lab Door",
        width=900,
        height=550,
        background=color.gray(0.12),
    )
    box(canvas=demo_scene, pos=vector(0.0, -0.05, 0.0), size=vector(10.0, 0.1, 10.0), color=color.gray(0.25))
    door = LabDoor(
        door_id="restricted_entry_door",
        scene=demo_scene,
        hinge_pos=vector(-0.8, 0.0, -2.8),
        width=1.6,
        is_restricted=True,
        is_locked=False,
    )
    t = 0.0
    dt = 1.0 / 60.0
    while True:
        rate(60)
        t += dt
        if int(t) % 4 == 0 and not door.is_open:
            door.toggle_open()
        elif int(t) % 4 == 2 and door.is_open:
            door.toggle_open()
        door.update(dt)