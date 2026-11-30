"""Render the LinkedIn thumbnail (1200x627, saved at 2x) for the rcat project.

Numbers shown come from the README demo results (synthetic scenario).
Run: python docs/make_thumbnail.py  ->  docs/linkedin_thumbnail.png
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG = "#0d1f1a"
PANEL = "#132b24"
INK = "#eef4f0"
MUTED = "#8fb3a5"
ACCENT = "#5fd49a"   # embodied
OPER = "#3a5f52"     # operational
FONT = "Segoe UI"
HEAD = "Bahnschrift"

fig = plt.figure(figsize=(12.0, 6.27), dpi=200, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1200)
ax.set_ylim(0, 627)
ax.axis("off")

# Left column: identity
ax.add_patch(plt.Rectangle((70, 450), 56, 5, color=ACCENT, lw=0))
ax.text(66, 345, "rcat", color=INK, fontsize=72, family=HEAD, weight="bold")
ax.text(70, 290, "Real-asset Carbon", color=INK, fontsize=28, family=HEAD)
ax.text(70, 248, "Accounting Tool", color=INK, fontsize=28, family=HEAD)
ax.text(70, 190, "Financed emissions  ·  Data centres  ·  Embodied carbon",
        color=MUTED, fontsize=13.5, family=FONT)

# Right column: one key result
px, py, pw, ph = 690, 140, 440, 350
ax.add_patch(FancyBboxPatch((px, py), pw, ph,
                            boxstyle="round,pad=0,rounding_size=18",
                            fc=PANEL, ec="#1f3d33", lw=1.2))
ax.text(px + 32, py + ph - 62, "Data centre carbon", color=INK,
        fontsize=19, family=HEAD)

bar_w = pw - 64
rows = [("Dirty grid", 0.11), ("Clean grid", 0.95)]
for i, (label, emb) in enumerate(rows):
    y0 = py + ph - 170 - i * 115
    ax.text(px + 32, y0 + 50, label, color=MUTED, fontsize=13, family=FONT)
    ax.add_patch(FancyBboxPatch((px + 32, y0), bar_w, 36,
                                boxstyle="round,pad=0,rounding_size=6",
                                fc=OPER, lw=0))
    ax.add_patch(FancyBboxPatch((px + 32, y0), bar_w * emb, 36,
                                boxstyle="round,pad=0,rounding_size=6",
                                fc=ACCENT, lw=0))
    pct = f"{emb:.0%} embodied"
    if emb > 0.5:
        ax.text(px + 44, y0 + 11, pct, color=BG, fontsize=13,
                family=FONT, weight="bold")
    else:
        ax.text(px + 44 + bar_w * emb, y0 + 11, pct, color=INK,
                fontsize=13, family=FONT, weight="bold")

ax.text(px + 32, py + 28, "Synthetic scenario", color=MUTED,
        fontsize=10, family=FONT, alpha=0.8)

out = Path(__file__).with_name("linkedin_thumbnail.png")
fig.savefig(out, facecolor=BG)
print(out)
