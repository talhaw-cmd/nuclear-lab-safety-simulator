from typing import Callable, Dict, Optional
from vpython import button, canvas, label, menu, vector, wtext

from core.scoring import evaluate_performance
from core.simulation_state import DEPARTMENTS, LabEquipment, SimulationState


class SimulatorHUD:
    """VPython controls, live status dashboard, and HCI feedback panel."""

    def __init__(
        self,
        scene: canvas,
        state: SimulationState,
        on_recruit: Callable[[str], None],
        on_buy_equipment: Callable[[str], None],
        on_toggle_lock: Callable[[], None],
        on_toggle_door: Callable[[], None],
        on_trigger_scenario: Callable[[str], None],
        on_resolve_incident: Callable[[], None],
        on_camera_preset: Callable[[str], None],
        on_reset_sim: Callable[[], None],
        initial_budget: float = 100000.0,
    ) -> None:
        self.scene = scene
        self.state = state
        self.initial_budget = initial_budget
        self._confirm_lock_pending: bool = False

        self._on_recruit = on_recruit
        self._on_buy_equipment = on_buy_equipment
        self._on_toggle_lock = on_toggle_lock
        self._on_toggle_door = on_toggle_door
        self._on_trigger_scenario = on_trigger_scenario
        self._on_resolve_incident = on_resolve_incident
        self._on_camera_preset = on_camera_preset
        self._on_reset_sim = on_reset_sim

        self._selected_dept: str = DEPARTMENTS[0]
        self._selected_eq_type: str = "analyzer"
        self._selected_scenario: str = "malfunction"
        self._eq_counter: int = 1
        self._staff_counter: int = 1

        self._build_controls()
        self._3d_status_label = label(
            canvas=self.scene,
            pos=vector(0.0, 3.8, -7.2),
            text="",
            height=13,
            box=True,
            opacity=0.75,
            color=vector(0.92, 0.95, 0.98),
            background=vector(0.08, 0.10, 0.14),
        )
        self.refresh()

    def _build_controls(self) -> None:
        self.scene.append_to_caption("\n--- LAB MANAGEMENT & SAFETY CONTROLS ---\n")

        self._dept_menu = menu(
            canvas=self.scene,
            choices=list(DEPARTMENTS),
            bind=self._handle_dept_select,
        )
        button(canvas=self.scene, text="Recruit Staff ($5,000)", bind=self._handle_recruit)

        self._eq_menu = menu(
            canvas=self.scene,
            choices=["analyzer", "fume_hood", "containment", "console"],
            bind=self._handle_eq_select,
        )
        button(canvas=self.scene, text="Buy Equipment ($12,000)", bind=self._handle_buy_eq)

        self.scene.append_to_caption("\n--- SAFETY, DOORS & SCENARIOS ---\n")
        self._lock_btn = button(
            canvas=self.scene,
            text="Toggle Zone Lock (Confirm)",
            bind=self._handle_lock_click,
        )
        button(canvas=self.scene, text="Open/Close Zone Door", bind=self._handle_door)

        self._scen_menu = menu(
            canvas=self.scene,
            choices=["malfunction", "alarm", "unauthorized_access", "ppe_violation", "evacuation"],
            bind=self._handle_scen_select,
        )
        button(canvas=self.scene, text="Trigger Scenario", bind=self._handle_trigger_scen)
        button(canvas=self.scene, text="Resolve Active Incident", bind=self._handle_resolve)

        self.scene.append_to_caption("\n--- CAMERA & SESSION ---\n")
        button(canvas=self.scene, text="Cam: Overview", bind=lambda _: self._on_camera_preset("overview"))
        button(canvas=self.scene, text="Cam: Restricted Bay", bind=lambda _: self._on_camera_preset("restricted"))
        button(canvas=self.scene, text="Reset Simulation", bind=self._handle_reset)

        self.scene.append_to_caption("\n\n")
        self._hud_text = wtext(canvas=self.scene, text="")

    def _handle_dept_select(self, m: menu) -> None:
        self._selected_dept = m.selected
        self._confirm_lock_pending = False
        self.refresh()

    def _handle_eq_select(self, m: menu) -> None:
        self._selected_eq_type = m.selected
        self._confirm_lock_pending = False
        self.refresh()

    def _handle_scen_select(self, m: menu) -> None:
        self._selected_scenario = m.selected
        self._confirm_lock_pending = False
        self.refresh()

    def _handle_recruit(self, _: button) -> None:
        self._confirm_lock_pending = False
        self._staff_counter += 1
        self._on_recruit(self._selected_dept)
        self.refresh()

    def next_staff_identity(self, dept: str) -> tuple[str, str, str]:
        idx = self._staff_counter
        role_map: Dict[str, str] = {
            "Research": "Scientist",
            "Equipment & Maintenance": "Technician",
            "Safety & Inspection": "Safety Officer",
            "Administration": "Technician",
        }
        return f"STF_{idx:03d}", f"Operator_{idx:02d}", role_map.get(dept, "Technician")

    def _handle_buy_eq(self, _: button) -> None:
        self._confirm_lock_pending = False
        self._on_buy_equipment(self._selected_eq_type)
        self.refresh()

    def build_new_equipment(self, eq_type: str) -> LabEquipment:
        self._eq_counter += 1
        idx = self._eq_counter
        # Place equipment neatly in rows across the front/mid lab area
        col = (idx % 4) - 1.5
        row = idx // 4
        x = col * 3.0
        z = 1.5 + row * 2.4
        return LabEquipment(
            eq_id=f"EQ_{idx:03d}",
            name=f"{eq_type.replace('_', ' ').title()} #{idx}",
            eq_type=eq_type,
            cost=12000.0,
            maintenance_cost=1500.0,
            position=(x, 0.0, z),
            rotation_y=0.0,
        )

    def _handle_lock_click(self, _: button) -> None:
        # HCI Error Prevention: require two-click confirmation when unlocking restricted zone
        if self.state.restricted_zone_locked and not self._confirm_lock_pending:
            self._confirm_lock_pending = True
            self.state.log("[CONFIRM] Click 'Toggle Zone Lock' again to unlock restricted zone.")
            self.refresh()
            return

        self._confirm_lock_pending = False
        self._on_toggle_lock()
        self.refresh()

    def _handle_door(self, _: button) -> None:
        self._confirm_lock_pending = False
        self._on_toggle_door()
        self.refresh()

    def _handle_trigger_scen(self, _: button) -> None:
        self._confirm_lock_pending = False
        self._on_trigger_scenario(self._selected_scenario)
        self.refresh()

    def _handle_resolve(self, _: button) -> None:
        self._confirm_lock_pending = False
        self._on_resolve_incident()
        self.refresh()

    def _handle_reset(self, _: button) -> None:
        self._confirm_lock_pending = False
        self._on_reset_sim()
        self.refresh()

    def refresh(self) -> None:
        report = evaluate_performance(self.state, initial_budget=self.initial_budget)
        open_incidents = self.state.active_incidents()
        latest_log = self.state.logs[-1] if self.state.logs else "Ready."

        lock_str = "LOCKED" if self.state.restricted_zone_locked else "UNLOCKED"
        alarm_str = "ACTIVE" if self.state.alarm_active else "NORMAL"
        evac_str = "ACTIVE" if self.state.evacuation_active else "STANDBY"

        self._3d_status_label.text = (
            f"Budget: ${self.state.budget:,.0f} | Safety: {self.state.safety_score:.0f}% | "
            f"Score: {report.overall_score:.1f} ({report.grade}) | Zone: {lock_str} | Alarm: {alarm_str}"
        )

        incident_lines = (
            "\n".join(f"  - [{i.incident_id}] {i.description}" for i in open_incidents)
            if open_incidents
            else "  - None"
        )
        recent_logs = "\n".join(f"  {line}" for line in self.state.logs[-5:])

        self._hud_text.text = (
            f"<b>DASHBOARD</b>  |  Budget: <b>${self.state.budget:,.0f}</b>  |  "
            f"Safety Score: <b>{self.state.safety_score:.1f}/100</b>  |  "
            f"Overall: <b>{report.overall_score:.1f} ({report.grade})</b>\n"
            f"Status: Restricted Zone=<b>{lock_str}</b> | Alarm=<b>{alarm_str}</b> | "
            f"Evacuation=<b>{evac_str}</b> | Staff=<b>{len(self.state.staff)}</b> | "
            f"Equipment=<b>{len(self.state.equipment)}</b>\n"
            f"Scores -> Safety: {report.safety_component:.1f} | Budget: {report.budget_component:.1f} | "
            f"Staff: {report.staff_component:.1f} | Equip: {report.equipment_component:.1f} | "
            f"Mission: {report.mission_component:.1f}\n"
            f"<b>Active Incidents ({len(open_incidents)}):</b>\n{incident_lines}\n"
            f"<b>Latest Feedback:</b> {latest_log}\n"
            f"<b>Recent Log:</b>\n{recent_logs}\n"
            f"<i>Tip: Click 3D staff/equipment to select; click floor while staff is selected to move them.</i>"
        )