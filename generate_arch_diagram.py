import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

fig, ax = plt.subplots(figsize=(10.5, 4.2), dpi=300)
ax.set_xlim(0, 10.5)
ax.set_ylim(0, 4.2)
ax.axis("off")

def draw_box(x, y, w, h, title, body, facecolor, edgecolor):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.15",
                         facecolor=facecolor, edgecolor=edgecolor, linewidth=1.8)
    ax.add_patch(box)
    ax.text(x + w/2, y + h - 0.35, title, ha="center", va="center",
            fontsize=10.5, fontweight="bold", color="#0f172a")
    ax.text(x + w/2, y + h/2 - 0.18, body, ha="center", va="center",
            fontsize=8.5, color="#1e293b", linespacing=1.35)

# Boxes
draw_box(0.3, 1.1, 2.0, 2.0, "Operator UI",
         "Natural-Language\nMission Prompt &\nTelemetry Dashboard\n(Warehouse / AgriBot)",
         "#f1f5f9", "#475569")

draw_box(2.9, 1.1, 2.2, 2.0, "Tier 1: LLM Planner",
         "FastAPI + NVIDIA NIM\nSemantic Intent Parser\n(Waypoints & Keepouts;\nNo Raw Coordinates)",
         "#e0f2fe", "#0284c7")

draw_box(5.7, 1.1, 2.3, 2.0, "Tier 2: Safety Supervisor",
         "Deterministic Guardrails\n1. Hallucination Filter\n2. Keepout Enforcement\n3. Battery <20% Reroute",
         "#fef3c7", "#d97706")

draw_box(8.5, 1.1, 1.7, 2.0, "Tier 3: ROS 2",
         "ROS 2 Humble\nNav2 BasicNavigator\nGazebo & RViz2\nExecution Bridge",
         "#dcfce7", "#16a34a")

# Arrows
arrow_kw = dict(arrowstyle="->,head_width=0.25,head_length=0.25", lw=1.8, color="#334155")
ax.annotate("", xy=(2.82, 2.1), xytext=(2.38, 2.1), arrowprops=arrow_kw)
ax.annotate("", xy=(5.62, 2.1), xytext=(5.18, 2.1), arrowprops=arrow_kw)
ax.annotate("", xy=(8.42, 2.1), xytext=(8.08, 2.1), arrowprops=arrow_kw)

# Feedback loop
ax.annotate("", xy=(1.3, 1.02), xytext=(9.35, 1.02),
            arrowprops=dict(arrowstyle="->,head_width=0.22,head_length=0.22",
                            lw=1.4, ls="--", color="#64748b",
                            connectionstyle="arc3,rad=0.16"))
ax.text(5.3, 0.25, "Real-Time Pose, Battery State (<20%), & Audit Log Feedback",
        ha="center", va="center", fontsize=8.5, style="italic", color="#475569")

plt.tight_layout()
plt.savefig("results/system_architecture.png", dpi=300)
print("Saved 300-DPI architecture diagram to: results/system_architecture.png")
