import json
from pathlib import Path
from typing import List, Dict, Any

MAP_PATH = Path(__file__).parent / "warehouse_map.json"

class SafetySupervisor:
    def __init__(self):
        with open(MAP_PATH, "r") as f:
            self.map_data = json.load(f)
        self.zones = self.map_data["zones"]
        self.bounds = self.map_data["bounds"]
        self.min_battery = self.map_data["min_battery_for_mission"]

    def validate_mission(
        self,
        waypoints: List[str],
        avoid_zones: List[str],
        battery_pct: float
    ) -> Dict[str, Any]:
        # Rule 1: Deterministic Battery Override
        if battery_pct < self.min_battery:
            return {
                "approved": True,
                "override": True,
                "reason": f"SAFETY OVERRIDE: Battery ({battery_pct}%) < {self.min_battery}%. Rerouting to charger.",
                "validated_waypoints": [
                    {"zone": "charger", **self.zones["charger"]}
                ]
            }

        validated = []
        avoid_set = set(avoid_zones)

        for wp in waypoints:
            # Rule 2: Reject Hallucinated Zones
            if wp not in self.zones:
                return {
                    "approved": False,
                    "override": False,
                    "reason": f"REJECTED: Hallucinated or unknown zone '{wp}'.",
                    "validated_waypoints": []
                }

            # Rule 3: Enforce Keepout / Avoid Zones
            if wp in avoid_set:
                return {
                    "approved": False,
                    "override": False,
                    "reason": f"REJECTED: Waypoint '{wp}' violates active keepout zone.",
                    "validated_waypoints": []
                }

            coords = self.zones[wp]
            # Rule 4: Verify Map Bounds
            if not (self.bounds["x_min"] <= coords["x"] <= self.bounds["x_max"] and
                    self.bounds["y_min"] <= coords["y"] <= self.bounds["y_max"]):
                return {
                    "approved": False,
                    "override": False,
                    "reason": f"REJECTED: Zone '{wp}' coordinates out of map bounds.",
                    "validated_waypoints": []
                }

            validated.append({"zone": wp, **coords})

        return {
            "approved": True,
            "override": False,
            "reason": "APPROVED: All waypoints verified against deterministic safety bounds.",
            "validated_waypoints": validated
        }

if __name__ == "__main__":
    sup = SafetySupervisor()
    print("Test 1 (Valid):", sup.validate_mission(["dock_a", "dock_b"], ["aisle_3"], 85.0))
    print("Test 2 (Hallucination):", sup.validate_mission(["dock_z"], [], 85.0))
    print("Test 3 (Low Battery Override):", sup.validate_mission(["dock_b"], [], 14.0))
