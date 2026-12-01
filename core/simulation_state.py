from dataclasses import dataclass, field
from typing import Dict, List, Optional


DEPARTMENTS = (
    "Research",
    "Equipment & Maintenance",
    "Safety & Inspection",
    "Administration",
)


@dataclass
class StaffMember:
    staff_id: str
    name: str
    role: str  # "Scientist", "Technician", "Safety Officer"
    department: str
    skill: float  # 0.0 to 1.0
    has_ppe: bool = True
    assigned_target: Optional[str] = None
    status: str = "idle"  # "idle", "moving", "working", "alert_response"


@dataclass
class LabEquipment:
    eq_id: str
    name: str
    eq_type: str  # "analyzer", "fume_hood", "containment", "console"
    cost: float
    maintenance_cost: float
    position: tuple[float, float, float]
    rotation_y: float = 0.0
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0)
    health: float = 100.0  # 0 to 100
    status: str = "operational"  # "operational", "warning", "malfunction"
    is_powered: bool = True


@dataclass
class ActiveIncident:
    incident_id: str
    kind: str  # "malfunction", "alarm", "unauthorized_access", "ppe_violation", "evacuation"
    severity: int  # 1 (low) to 3 (critical)
    description: str
    target_id: Optional[str] = None
    resolved: bool = False


@dataclass
class SimulationState:
    budget: float = 100000.0
    safety_score: float = 100.0
    reputation_score: float = 100.0
    mission_progress: float = 0.0
    alarm_active: bool = False
    evacuation_active: bool = False
    restricted_zone_locked: bool = True
    sim_time: float = 0.0

    departments: Dict[str, float] = field(
        default_factory=lambda: {dept: 0.25 for dept in DEPARTMENTS}
    )
    staff: List[StaffMember] = field(default_factory=list)
    equipment: List[LabEquipment] = field(default_factory=list)
    incidents: List[ActiveIncident] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)

    def log(self, message: str) -> None:
        timestamp = f"[{self.sim_time:06.1f}s]"
        self.logs.append(f"{timestamp} {message}")
        if len(self.logs) > 100:
            self.logs.pop(0)

    def can_afford(self, amount: float) -> bool:
        return amount >= 0.0 and self.budget >= amount

    def spend_budget(self, amount: float, reason: str) -> bool:
        if amount < 0.0:
            self.log(f"Invalid expense blocked: {reason}")
            return False
        if self.budget < amount:
            self.log(f"Insufficient budget (${self.budget:,.0f}) for: {reason} (${amount:,.0f})")
            return False
        self.budget -= amount
        self.log(f"Spent ${amount:,.0f} on {reason}. Remaining: ${self.budget:,.0f}")
        return True

    def allocate_department_shares(self, shares: Dict[str, float]) -> bool:
        total = sum(max(0.0, v) for v in shares.values())
        if abs(total - 1.0) > 1e-3:
            self.log("Department allocation rejected: shares must sum to 1.0 (100%).")
            return False
        for dept in DEPARTMENTS:
            self.departments[dept] = max(0.0, shares.get(dept, 0.0))
        self.log("Updated department resource allocations.")
        return True

    def recruit_staff(
        self,
        staff_id: str,
        name: str,
        role: str,
        department: str,
        skill: float = 0.75,
        hiring_cost: float = 5000.0,
        has_ppe: bool = True,
    ) -> bool:
        if department not in DEPARTMENTS:
            self.log(f"Invalid department '{department}' for {name}.")
            return False
        if not self.spend_budget(hiring_cost, f"recruit {name} ({role})"):
            return False
        member = StaffMember(
            staff_id=staff_id,
            name=name,
            role=role,
            department=department,
            skill=max(0.1, min(1.0, skill)),
            has_ppe=has_ppe,
        )
        self.staff.append(member)
        self.log(f"Recruited {name} into {department} department.")
        return True

    def purchase_equipment(self, item: LabEquipment) -> bool:
        if not self.spend_budget(item.cost, f"purchase {item.name}"):
            return False
        self.equipment.append(item)
        self.log(f"Installed equipment: {item.name} at {item.position}.")
        return True

    def active_incidents(self) -> List[ActiveIncident]:
        return [inc for inc in self.incidents if not inc.resolved]