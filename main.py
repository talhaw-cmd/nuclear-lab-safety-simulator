from typing import Optional
from vpython import canvas, color, rate, vector

from core.scenarios import ScenarioEngine
from core.simulation_state import LabEquipment, SimulationState
from environments.main_lab_env import MainLabEnvironment
from models.doors_and_locks import LabDoor
from models.lab_equipment import EquipmentManager
from models.staff_avatar import StaffManager
from ui.hud_and_menus import SimulatorHUD


INITIAL_BUDGET = 100000.0


class LabSimulatorApp:
    def __init__(self) -> None:
        self.scene = canvas(
            title="Nuclear Science Laboratory Management & Safety Simulator (HCI & CG)",
            width=1180,
            height=680,
            background=color.gray(0.10),
        )
        self.state = SimulationState(budget=INITIAL_BUDGET)
        self.scenarios = ScenarioEngine(seed=42)

        self.env = MainLabEnvironment(self.scene)
        self.zone_door = LabDoor(
            door_id="restricted_bay_door",
            scene=self.scene,
            hinge_pos=vector(-0.8, 0.0, self.env.restricted_zone.max_z),
            width=1.6,
            is_restricted=True,
            is_locked=self.state.restricted_zone_locked,
        )
        self.equip_mgr = EquipmentManager(self.scene)
        self.staff_mgr = StaffManager(
            scene=self.scene,
            room_width=self.env.width,
            room_depth=self.env.depth,
            restricted_zone=self.env.restricted_zone,
        )

        self._seed_initial_lab()

        self.hud = SimulatorHUD(
            scene=self.scene,
            state=self.state,
            on_recruit=self.handle_recruit,
            on_buy_equipment=self.handle_buy_equipment,
            on_toggle_lock=self.handle_toggle_lock,
            on_toggle_door=self.handle_toggle_door,
            on_trigger_scenario=self.handle_trigger_scenario,
            on_resolve_incident=self.handle_resolve_incident,
            on_camera_preset=self.handle_camera_preset,
            on_reset_sim=self.handle_reset,
            initial_budget=INITIAL_BUDGET,
        )

        self.scene.bind("click", self.handle_3d_click)
        self.handle_camera_preset("overview")
        self.state.log("Simulator initialized. Ready for laboratory setup and safety management.")
        self.hud.refresh()

    def _seed_initial_lab(self) -> None:
        starter_eq = LabEquipment(
            eq_id="EQ_001",
            name="Radiation Survey Analyzer #1",
            eq_type="analyzer",
            cost=0.0,
            maintenance_cost=1200.0,
            position=(-2.5, 0.0, 2.0),
            rotation_y=0.0,
        )
        self.state.equipment.append(starter_eq)
        self.state.recruit_staff(
            staff_id="STF_001",
            name="Dr. Tariq",
            role="Scientist",
            department="Research",
            skill=0.85,
            hiring_cost=0.0,
            has_ppe=True,
        )
        self.equip_mgr.sync_from_state(self.state.equipment)
        self.staff_mgr.sync_from_state(self.state.staff)

    def handle_recruit(self, dept: str) -> None:
        sid, name, role = self.hud.next_staff_identity(dept)
        if self.state.recruit_staff(staff_id=sid, name=name, role=role, department=dept):
            self.staff_mgr.sync_from_state(self.state.staff)

    def handle_buy_equipment(self, eq_type: str) -> None:
        item = self.hud.build_new_equipment(eq_type)
        if self.state.purchase_equipment(item):
            self.equip_mgr.sync_from_state(self.state.equipment)

    def handle_toggle_lock(self) -> None:
        self.state.restricted_zone_locked = not self.state.restricted_zone_locked
        self.zone_door.set_locked(self.state.restricted_zone_locked)
        state_word = "LOCKED" if self.state.restricted_zone_locked else "UNLOCKED"
        self.state.log(f"Restricted zone security set to {state_word}.")

    def handle_toggle_door(self) -> None:
        changed = self.zone_door.toggle_open()
        if not changed:
            self.state.log("[WARNING] Cannot open restricted bay door while zone is LOCKED.")
        else:
            door_word = "OPEN" if self.zone_door.is_open else "CLOSED"
            self.state.log(f"Restricted bay door is now {door_word}.")

    def handle_trigger_scenario(self, kind: str) -> None:
        self.scenarios.trigger_scenario(self.state, kind=kind)
        self.hud.refresh()

    def handle_resolve_incident(self) -> None:
        open_list = self.state.active_incidents()
        if not open_list:
            self.state.log("No active incidents to resolve.")
            return
        oldest = open_list[0]
        if self.scenarios.resolve_incident(self.state, oldest.incident_id, action="standard"):
            if oldest.kind == "unauthorized_access":
                self.zone_door.set_locked(self.state.restricted_zone_locked)
            self.hud.refresh()

    def handle_camera_preset(self, preset: str) -> None:
        if preset == "restricted":
            self.scene.camera.pos = vector(0.0, 5.2, 1.5)
            self.scene.camera.axis = vector(0.0, -2.5, -6.5)
        else:  # "overview"
            self.scene.camera.pos = vector(0.0, 10.5, 13.5)
            self.scene.camera.axis = vector(0.0, -9.5, -13.5)

    def handle_3d_click(self, evt) -> None:
        hit_pt = self.scene.mouse.project(normal=vector(0.0, 1.0, 0.0), point=vector(0.0, 0.0, 0.0))
        if hit_pt is None:
            return
        hx, hz = float(hit_pt.x), float(hit_pt.z)

        clicked_staff: Optional[str] = self.staff_mgr.find_closest_to_point(hx, hz, max_radius=1.1)
        if clicked_staff is not None:
            self.staff_mgr.select_staff(clicked_staff)
            self.equip_mgr.select_equipment(None)
            self.state.log(f"Selected staff member {clicked_staff}.")
            self.hud.refresh()
            return

        clicked_eq: Optional[str] = self.equip_mgr.find_closest_to_point(hx, hz, max_radius=1.5)
        if clicked_eq is not None:
            self.equip_mgr.select_equipment(clicked_eq)
            self.staff_mgr.select_staff(None)
            self.state.log(f"Selected equipment {clicked_eq}.")
            self.hud.refresh()
            return

        # If a staff avatar is already selected, dispatch them to clicked floor coordinates
        if self.staff_mgr.selected_id is not None:
            av = self.staff_mgr.avatars.get(self.staff_mgr.selected_id)
            if av is not None:
                cx, cz = self.env.clamp_to_lab(hx, hz, margin=0.65)
                av.set_destination(cx, cz, label=f"({cx:.1f}, {cz:.1f})")
                self.state.log(f"Assigned {av.member.name} to move to ({cx:.1f}, {cz:.1f}).")
                self.hud.refresh()

    def _on_blocked_restricted_entry(self, member, x: float, z: float) -> None:
        self.state.safety_score = max(0.0, self.state.safety_score - 2.0)
        self.state.log(
            f"[SAFETY BLOCK] {member.name} blocked at locked restricted zone boundary ({x:.1f}, {z:.1f})."
        )
        self.hud.refresh()

    def handle_reset(self) -> None:
        self.state = SimulationState(budget=INITIAL_BUDGET)
        self.zone_door.set_locked(self.state.restricted_zone_locked)
        if self.zone_door.is_open:
            self.zone_door.toggle_open()
        self.equip_mgr.select_equipment(None)
        self.staff_mgr.select_staff(None)
        self._seed_initial_lab()
        self.state.log("Simulation reset to initial laboratory state.")
        self.hud.refresh()

    def run(self) -> None:
        dt = 1.0 / 60.0
        hud_timer = 0.0

        while True:
            rate(60)
            self.state.sim_time += dt
            hud_timer += dt

            self.env.update_visuals(
                restricted_locked=self.state.restricted_zone_locked,
                alarm_active=self.state.alarm_active,
            )
            self.zone_door.update(dt)
            self.equip_mgr.update(time_sec=self.state.sim_time, dt=dt)
            self.staff_mgr.update(
                dt=dt,
                restricted_locked=self.state.restricted_zone_locked,
                on_blocked_entry=self._on_blocked_restricted_entry,
            )

            if hud_timer >= 0.25:
                hud_timer = 0.0
                self.hud.refresh()


if __name__ == "__main__":
    LabSimulatorApp().run()