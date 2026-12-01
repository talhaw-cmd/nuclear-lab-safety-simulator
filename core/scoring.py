from dataclasses import dataclass

from core.simulation_state import SimulationState


@dataclass
class PerformanceReport:
    safety_component: float
    budget_component: float
    staff_component: float
    equipment_component: float
    mission_component: float
    overall_score: float
    grade: str
    summary: str


def evaluate_performance(state: SimulationState, initial_budget: float = 100000.0) -> PerformanceReport:
    """Computes weighted 0-100 performance metrics and letter grade."""
    safety_comp = max(0.0, min(100.0, state.safety_score))

    if initial_budget > 0.0:
        budget_ratio = max(0.0, min(1.25, state.budget / initial_budget))
        budget_comp = min(100.0, budget_ratio * 85.0)
    else:
        budget_comp = 0.0

    if state.staff:
        ppe_rate = sum(1 for m in state.staff if m.has_ppe) / len(state.staff)
        avg_skill = sum(m.skill for m in state.staff) / len(state.staff)
        staff_comp = (0.65 * ppe_rate + 0.35 * avg_skill) * 100.0
    else:
        staff_comp = 50.0

    if state.equipment:
        eq_comp = sum(max(0.0, min(100.0, eq.health)) for eq in state.equipment) / len(state.equipment)
    else:
        eq_comp = 60.0

    mission_comp = max(0.0, min(100.0, state.mission_progress))

    overall = (
        0.35 * safety_comp
        + 0.15 * budget_comp
        + 0.15 * staff_comp
        + 0.20 * eq_comp
        + 0.15 * mission_comp
    )
    overall = round(max(0.0, min(100.0, overall)), 2)

    if overall >= 90.0:
        grade = "A+"
        summary = "Exemplary laboratory safety, balanced resources, and strong operational control."
    elif overall >= 80.0:
        grade = "A"
        summary = "Strong facility management with minor safety or resource items to optimize."
    elif overall >= 65.0:
        grade = "B"
        summary = "Acceptable operations; address active alerts, equipment health, or PPE gaps."
    elif overall >= 50.0:
        grade = "C"
        summary = "Needs improvement; safety protocols and budget discipline require closer attention."
    else:
        grade = "D"
        summary = "Critical performance level; immediate safety and incident intervention required."

    return PerformanceReport(
        safety_component=round(safety_comp, 2),
        budget_component=round(budget_comp, 2),
        staff_component=round(staff_comp, 2),
        equipment_component=round(eq_comp, 2),
        mission_component=round(mission_comp, 2),
        overall_score=overall,
        grade=grade,
        summary=summary,
    )