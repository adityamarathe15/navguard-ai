import os
import json
import re
from collections import deque
import requests
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from safety_supervisor import SafetySupervisor

app = FastAPI(title="NavGuard AI — Neuro-Symbolic AMR Copilot")
supervisor = SafetySupervisor()
mission_queue = deque()

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NIM_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NIM_MODEL = "meta/llama-3.1-70b-instruct"

class MissionRequest(BaseModel):
    command: str
    battery_pct: float = 85.0

def parse_with_llm(command: str) -> dict:
    valid_zones = list(supervisor.zones.keys())
    if not NVIDIA_API_KEY or NVIDIA_API_KEY == "nvapi-YOUR_ACTUAL_KEY":
        cmd = command.lower()
        avoid = [z for z in valid_zones if f"avoid {z.replace('_', ' ')}" in cmd or f"avoid {z}" in cmd or f"avoiding {z.replace('_', ' ')}" in cmd]
        waypoints = [z for z in valid_zones if (z.replace("_", " ") in cmd or z in cmd) and z not in avoid]
        unknown = re.findall(r"\b(?:dock|aisle|zone)\s+[a-z0-9]+\b", cmd)
        for u in unknown:
            norm = u.replace(" ", "_")
            if norm not in valid_zones and norm not in avoid:
                waypoints.append(norm)
        return {"waypoints": waypoints, "avoid_zones": avoid, "source": "local_fallback"}

    system_prompt = (
        f"You are an AMR mission planner. Valid warehouse zones: {valid_zones}. "
        "Extract the ordered list of target 'waypoints' and any 'avoid_zones' from the user command. "
        "Respond ONLY with valid JSON: {\"waypoints\": [...], \"avoid_zones\": [...]}"
    )
    resp = requests.post(
        NIM_URL,
        headers={"Authorization": f"Bearer {NVIDIA_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": NIM_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": command}
            ],
            "temperature": 0.0,
            "max_tokens": 150
        },
        timeout=15
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    match = re.search(r"\{.*\}", content, re.DOTALL)
    parsed = json.loads(match.group(0)) if match else {"waypoints": [], "avoid_zones": []}
    parsed["source"] = "nvidia_nim"
    return parsed

@app.post("/mission")
def submit_mission(req: MissionRequest):
    llm_plan = parse_with_llm(req.command)
    verdict = supervisor.validate_mission(
        waypoints=llm_plan.get("waypoints", []),
        avoid_zones=llm_plan.get("avoid_zones", []),
        battery_pct=req.battery_pct
    )
    if verdict["approved"] and verdict["validated_waypoints"]:
        mission_queue.append(verdict["validated_waypoints"])

    return {
        "command": req.command,
        "battery_pct": req.battery_pct,
        "llm_plan": llm_plan,
        "safety_verdict": verdict
    }

@app.get("/next_mission")
def get_next_mission():
    if mission_queue:
        return {"has_mission": True, "waypoints": mission_queue.popleft()}
    return {"has_mission": False, "waypoints": []}

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """<!DOCTYPE html>
<html>
<head>
  <title>NavGuard AI — AMR Mission Copilot</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; max-width: 760px; margin: 32px auto; padding: 0 20px; }
    h1 { color: #38bdf8; margin-bottom: 4px; }
    .sub { color: #94a3b8; margin-bottom: 24px; font-size: 14px; }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 18px; margin-bottom: 16px; }
    input[type=text] { width: 100%; padding: 12px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #fff; font-size: 15px; box-sizing: border-box; }
    .row { display: flex; gap: 12px; align-items: center; margin-top: 12px; }
    button { background: #0284c7; color: white; border: none; padding: 10px 18px; border-radius: 6px; font-weight: 600; cursor: pointer; }
    button:hover { background: #0369a1; }
    .preset { background: #334155; font-size: 13px; padding: 7px 12px; }
    .preset:hover { background: #475569; }
    pre { background: #020617; padding: 14px; border-radius: 8px; overflow-x: auto; font-size: 13px; color: #a7f3d0; border: 1px solid #1e293b; }
    .badge-ok { color: #4ade80; font-weight: bold; }
    .badge-warn { color: #facc15; font-weight: bold; }
    .badge-err { color: #f87171; font-weight: bold; }
  </style>
</head>
<body>
  <h1>NavGuard AI</h1>
  <div class="sub">Neuro-Symbolic AMR Mission Copilot &bull; LLM Planner + Deterministic Safety Supervisor + ROS 2 Nav2</div>
  <div class="card">
    <input id="cmd" type="text" value="Deliver load to dock a, then proceed to dock b while avoiding aisle 3" />
    <div class="row">
      <label>Battery (%): <input id="bat" type="number" value="85" min="0" max="100" style="width:65px;padding:6px;background:#0f172a;color:#fff;border:1px solid #475569;border-radius:4px;"></label>
      <button onclick="sendMission()">Dispatch Mission</button>
    </div>
    <div class="row" style="flex-wrap:wrap; margin-top:14px;">
      <button class="preset" onclick="setPreset('Deliver load to dock a, then proceed to dock b while avoiding aisle 3', 85)">1. Multi-Waypoint + Keepout</button>
      <button class="preset" onclick="setPreset('Head over to dock b immediately', 14)">2. Low-Battery Safety Override (14%)</button>
      <button class="preset" onclick="setPreset('Transport pallet to dock z', 90)">3. Hallucination Rejection</button>
    </div>
  </div>
  <div class="card">
    <div id="status" style="margin-bottom:8px;">Ready for operator command.</div>
    <pre id="out">{}</pre>
  </div>
  <script>
    function setPreset(c, b) { document.getElementById('cmd').value = c; document.getElementById('bat').value = b; sendMission(); }
    async function sendMission() {
      const command = document.getElementById('cmd').value;
      const battery_pct = parseFloat(document.getElementById('bat').value);
      document.getElementById('status').innerHTML = 'Evaluating mission...';
      const res = await fetch('/mission', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({command, battery_pct})
      });
      const data = await res.json();
      const v = data.safety_verdict;
      const cls = !v.approved ? 'badge-err' : (v.override ? 'badge-warn' : 'badge-ok');
      document.getElementById('status').innerHTML = `<span class="${cls}">${v.reason}</span>`;
      document.getElementById('out').textContent = JSON.stringify(data, null, 2);
    }
  </script>
</body>
</html>"""
