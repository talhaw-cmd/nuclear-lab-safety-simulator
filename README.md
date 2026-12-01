# Nuclear Science Laboratory Management & Safety Simulator

An interactive 3D simulation game built in **Python** using **VPython** for the **Human Computer Interaction (HCI) & Computer Graphics (CG)** course at **KICSIT, Institute of Space Technology**.

The player establishes, organizes, and operates a virtual nuclear science research laboratory—managing departments, recruiting staff, allocating budgets, inspecting safety systems, and responding to predefined hazard scenarios while demonstrating core HCI and 3D Computer Graphics principles.

---

## Project Scope & Disclaimer

This simulator is designed strictly for **educational laboratory management, safety awareness, and HCI/CG demonstration**[cite: 1, 6].

* **Included:** Virtual facility setup, department & staff management, budget allocation, interactive 3D equipment, safety inspections, predefined emergency challenges, and performance evaluation[cite: 6].
* **Excluded:** Nuclear weapon design/engineering, radioactive material enrichment/processing, real-world nuclear reaction calculations, and multiplayer networking[cite: 6].

---

## Core Features

* **Interactive 3D Laboratory Environment:** Modular laboratory hall with perimeter walls, tiled floor grid, overhead/zone lighting, and a clearly marked restricted containment zone[cite: 2, 5].
* **Department & Staff Management:** Recruit Scientists, Technicians, and Safety Officers across four departments (*Research*, *Equipment & Maintenance*, *Safety & Inspection*, and *Administration*) and dispatch them interactively in 3D space[cite: 2].
* **Equipment & Budget Control:** Purchase, place, and monitor laboratory equipment (`Analyzer`, `Fume Hood`, `Containment Unit`, `Control Console`) while tracking operational budgets and maintenance expenses[cite: 2, 3].
* **Safety & Security Mechanics:** Hinged restricted-zone door animations, two-step confirmation locks (HCI error prevention), PPE compliance badges, and dynamic visual warning beacons[cite: 3, 4, 5].
* **Emergency & Hazard Scenarios:** Predefined educational scenarios including equipment malfunction, safety warning alarms, unauthorized restricted-zone access, PPE violations, and emergency evacuation drills[cite: 3].
* **Weighted Performance Evaluation:** Real-time scoring (`0–100` with letter grading) across safety, budget discipline, staff readiness, equipment health, and mission progress[cite: 3].

---

## Computer Graphics & Physics Implementation

* **3D Transformations:** Local and world-space translation, yaw rotation (`atan2`), and scaling across compound 3D models[cite: 5].
* **Hinge Pivot Kinematics:** Smooth angular interpolation for doors rotating around an offset hinge axis in the XZ plane (`cx = hx + (w/2)cos(θ)`, `cz = hz - (w/2)sin(θ)`).
* **Staff Steering & Collision Bounds:** Euclidean distance checks, normalized velocity vectors (`v = dir * speed * dt`), walking phase oscillation, room boundary clamping, and restricted-zone entry blocking.
* **Dynamic Lighting & State Feedback:** Ambient, directional, and local point lights paired with harmonic oscillation (`sin`/`cos`) for equipment warnings and alarm pulses[cite: 5].
* **3D Ray-Plane Picking & Camera Presets:** Floor-plane projection for selecting staff/equipment, dispatching movement targets, and switching camera viewpoints[cite: 5].

---

## Project Structure

```text
nuclear-lab-safety-simulator/
├── main.py                      # Entry point: scene assembly, input binding, and 60 FPS loop
├── core/
│   ├── __init__.py
│   ├── simulation_state.py      # Central state: budget, departments, staff, equipment, logs
│   ├── scenarios.py             # Predefined hazard/emergency trigger and resolution engine
│   └── scoring.py               # Multi-factor performance evaluation and grading
├── environments/
│   ├── __init__.py
│   ├── base_room.py             # Floor grid, perimeter walls, lighting, and boundary helpers
│   └── main_lab_env.py          # Main lab hall, restricted zone bounds, and status beacons
├── models/
│   ├── __init__.py
│   ├── doors_and_locks.py       # Hinged laboratory doors with pivot rotation and lock states
│   ├── lab_equipment.py         # 3D equipment models, selection highlights, and fault pulses
│   └── staff_avatar.py          # 3D staff characters, kinematic movement, and PPE badges
├── ui/
│   ├── __init__.py
│   └── hud_and_menus.py         # VPython controls, confirmation prompts, and live dashboard
└── README.md