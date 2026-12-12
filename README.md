# NavGuard AI — Neuro-Symbolic AMR Mission Copilot

A safety-critical Neuro-Symbolic Autonomous Mobile Robot (AMR) Mission Copilot built on ROS 2 Humble, Nav2, FastAPI, and NVIDIA NIM. Translates natural-language warehouse operator commands into deterministic, multi-waypoint Nav2 missions guarded by a formal Python safety supervisor.

## System Architecture
1. LLM Mission Planner (backend/main.py): Extracts structured JSON intents (waypoints, avoid_zones) from natural-language operator commands without exposing raw map coordinates to the LLM.
2. Deterministic Safety Supervisor (backend/safety_supervisor.py): Validates every mission against warehouse_map.json prior to ROS 2 dispatch:
   - Hallucination Rejection: Blocks unmapped or invalid semantic zones (e.g., dock_z).
   - Keepout Enforcement: Rejects trajectories entering operator-restricted aisles.
   - Deterministic Battery Override: Overrides LLM targets and forces immediate rerouting to charger when battery falls below 20%.
3. ROS 2 / Nav2 Bridge (ros2_ws/src/navguard_amr): Polls verified mission queues and dispatches PoseStamped trajectories to BasicNavigator (followWaypoints) in Gazebo and RViz2.

## Quick Start
chmod +x run_navguard.sh
./run_navguard.sh
# Open Operator Control Dashboard at http://127.0.0.1:8000
