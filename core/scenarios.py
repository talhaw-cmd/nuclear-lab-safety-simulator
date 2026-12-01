import random
from typing import Optional

from core.simulation_state import ActiveIncident, SimulationState


SCENARIO_KINDS = (
    "malfunction",
    "alarm",
    "unauthorized_access",
    "ppe_violation",
    "evacuation",
)


class ScenarioEngine:
    """Triggers and resolves predefined laboratory safety & hazard scenarios."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)
        self._counter = 0

    def _next_id(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}_{self._counter:03d}"

    def trigger_scenario(self, state: SimulationState, kind: Optional[str] = None) -> ActiveIncident:
        chosen = kind if kind in SCENARIO_KINDS else self._rng.choice(SCENARIO_KINDS)

        if chosen == "malfunction" and state.equipment:
            target_eq = self._rng.choice(state.equipment)
            target_eq.status = "malfunction"
            target_eq.health = max(15.0, target_eq.health - 25.0)
            state.safety_score = max(0.0, state.safety_score - 8.0)
            inc = ActiveIncident(
                incident_id=self._next_id("INC"),
                kind="malfunction",
                severity=2,
                description=f"Equipment malfunction detected on {target_eq.name} ({target_eq.eq_id}).",
                target_id=target_eq.eq_id,
            )
        elif chosen == "alarm":
            state.alarm_active = True
            state.safety_score = max(0.0, state.safety_score - 6.0)
            inc = ActiveIncident(
                incident_id=self._next_id("INC"),
                kind="alarm",
                severity=2,
                description="Laboratory safety warning alarm triggered. Inspection required.",
            )
        elif chosen == "unauthorized_access":
            state.safety_score = max(0.0, state.safety_score - 10.0)
            inc = ActiveIncident(
                incident_id=self._next_id("INC"),
                kind="unauthorized_access",
                severity=3,
                description="Unauthorized access attempt near restricted laboratory zone.",
            )
        elif chosen == "ppe_violation":
            state.safety_score = max(0.0, state.safety_score - 7.0)
            target_staff_id = None
            if state.staff:
                staff_member = self._rng.choice(state.staff)
                staff_member.has_ppe = False
                target_staff_id = staff_member.staff_id
                desc = f"PPE violation: {staff_member.name} lacks protective gear."
            else:
                desc = "PPE compliance check failed: protective gear missing in active zone."
            inc = ActiveIncident(
                incident_id=self._next_id("INC"),
                kind="ppe_violation",
                severity=2,
                description=desc,
                target_id=target_staff_id,
            )
        else:  # "evacuation"
            state.alarm_active = True
            state.evacuation_active = True
            state.safety_score = max(0.0, state.safety_score - 12.0)
            inc = ActiveIncident(
                incident_id=self._next_id("INC"),
                kind="evacuation",
                severity=3,
                description="Emergency evacuation drill/protocol active. Clear hazard zone and verify safety.",
            )

        state.incidents.append(inc)
        state.log(f"[ALERT] {inc.description}")
        return inc

    def resolve_incident(self, state: SimulationState, incident_id: str, action: str = "standard") -> bool:
        for inc in state.incidents:
            if inc.incident_id == incident_id and not inc.resolved:
                if inc.kind == "malfunction":
                    repair_cost = 1500.0 if action == "quick_patch" else 2500.0
                    if not state.spend_budget(repair_cost, f"repair for {inc.incident_id}"):
                        return False
                    for eq in state.equipment:
                        if eq.eq_id == inc.target_id:
                            eq.status = "operational"
                            eq.health = min(100.0, eq.health + (25.0 if action == "quick_patch" else 40.0))
                            break
                    state.safety_score = min(100.0, state.safety_score + 5.0)
                elif inc.kind == "alarm":
                    state.alarm_active = False
                    state.safety_score = min(100.0, state.safety_score + 4.0)
                elif inc.kind == "unauthorized_access":
                    state.restricted_zone_locked = True
                    state.safety_score = min(100.0, state.safety_score + 7.0)
                elif inc.kind == "ppe_violation":
                    for member in state.staff:
                        if inc.target_id is None or member.staff_id == inc.target_id:
                            member.has_ppe = True
                    state.safety_score = min(100.0, state.safety_score + 5.0)
                elif inc.kind == "evacuation":
                    state.evacuation_active = False
                    state.alarm_active = False
                    state.safety_score = min(100.0, state.safety_score + 8.0)

                inc.resolved = True
                state.mission_progress = min(100.0, state.mission_progress + 10.0)
                state.log(f"[RESOLVED] {inc.incident_id} ({inc.kind}) handled via '{action}'.")
                return True
        return False