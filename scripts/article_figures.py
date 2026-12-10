"""Render Figures 2 and 3 of the article "Who Counts in the Takedown Reports?".

Figure 1 of the article is outputs/figures/fig1_ssa_visibility (made by analyze.py).
Run from the repository root after analyze.py:  python scripts/article_figures.py
Outputs: outputs/figures/article_fig2_russia_network.png|svg
         outputs/figures/article_fig3_origin_indicators.png|svg
"""
from __future__ import annotations

import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "outputs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

for f in font_manager.findSystemFonts():
    if "Inter" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "svg.fonttype": "none"})
T, T2, BLUE, GREY, LB = "#191919", "#555555", "#1757ac", "#efefef", "#dcebfd"


def save(fig, stem):
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"{stem}.{ext}", facecolor="white")
    plt.close(fig)


# ------------------------------------------------ Figure 2: Russia-based network
entries = pd.read_csv(ROOT / "data" / "processed" / "aiota_entries.csv", dtype=str).fillna("")
ru = entries.set_index("record_id").loc["META-H2-09"]
regions = [("Europe", ["Ukraine", "Moldova"]),
           ("Middle East", ["UAE", "Syria"]),
           ("Africa", ["Libya", "Central African Republic"])]
coded = [c.strip() for c in ru.target_countries.split(";")]
assert sorted(coded) == sorted(c for _, cs in regions for c in cs), coded

raw = (ROOT / "data" / "raw" / "meta_threat_research_indicators" / "meta-h2-2026-russia-cib-based-network.md").read_text()
iocs = re.findall(r"^\| Social Media Account \| `([^`]+)` \|$", raw, flags=re.M)
assert len(iocs) == int(ru.public_indicators_count) == 2, iocs
assert all(v.startswith("t[.]me/") for v in iocs), iocs
assert int(ru.africa_facing_indicators) == 0

fig = plt.figure(figsize=(7.2, 4.3), dpi=220)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 100)
ax.set_ylim(0, 60)
ax.axis("off")


def box(x, y, w, h, text, fc, ec="none", ls="-", color=T, size=9, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=fc, ec=ec, ls=ls, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=color,
            fontweight=weight, linespacing=1.4)


names = {"UAE": "United Arab Emirates"}
ax.text(2, 57, "One Russia-based network: what Meta described and what it published",
        fontsize=11.5, fontweight="semibold", color=T, va="center")
ax.text(2, 50.5, "Meta's summary says it targeted", fontsize=8.5, color=T2)
ax.text(60, 50.5, "Published indicators for that part", fontsize=8.5, color=T2)
for y, (region, cs) in zip((38, 27, 16), regions):
    af = region == "Africa"
    label = f"{region}\n" + ", ".join(names.get(c, c) for c in cs)
    box(2, y, 40, 9, label, LB if af else GREY, ec=BLUE if af else "none", weight="semibold" if af else "normal")
box(60, 38, 38, 9, f"{len(iocs)} Telegram channels impersonating\nUkrainian politicians", GREY, size=8.5)
box(60, 16, 38, 9, "No identifier tied to\nLibya or the CAR", "white", ec=BLUE, ls="--", color=BLUE, weight="semibold")
for y, c, ls in [(42.5, T2, "-"), (20.5, BLUE, "--")]:
    ax.annotate("", xy=(59, y), xytext=(43, y), arrowprops=dict(arrowstyle="->", color=c, lw=1.3, ls=ls))
ax.text(2, 5, f"The file lists {'two' if len(iocs) == 2 else len(iocs)} indicators in total. Both are Telegram channels "
        "impersonating Ukrainian politicians.\nSource: Meta, H2 2026 threat indicators, Russia-based network "
        "(github.com/meta/threat-research).", fontsize=7, color=T2, linespacing=1.5)
save(fig, "article_fig2_russia_network")

# ------------------------------------------- Figure 3: origin and indicators
m = pd.read_csv(ROOT / "outputs" / "disclosure_quality_matrix.csv").set_index("dimension")
cols = ["Google: African entries", "Google: all other entries", "Meta: African networks", "Meta: all other networks"]
rows = [("Origin country named", "Origin country named"),
        ("Indicators (IOCs) published", "Any indicator published"),
        ("IOCs cover the African-facing assets", "Indicators cover the\nAfrican-facing assets")]
fig = plt.figure(figsize=(7.2, 3.5), dpi=220)
ax = fig.add_axes([0.27, 0.14, 0.71, 0.55])
ax.set_xlim(0, 4)
ax.set_ylim(0, 3)
ax.axis("off")
for r, (key, label) in enumerate(rows):
    y = 2 - r
    ax.text(-0.08, y + 0.5, label, ha="right", va="center", fontsize=8.5, color=T)
    for c, col in enumerate(cols):
        v = m.loc[key, col]
        if pd.isna(v) or str(v) == "n/a":
            ax.add_patch(Rectangle((c + 0.03, y + 0.05), 0.94, 0.9, fc="white", ec="#cccccc", lw=0.8))
            ax.text(c + 0.5, y + 0.5, "not applicable", ha="center", va="center", fontsize=7.5, color=T2)
            continue
        a, b = map(int, v.split("/"))
        s = a / b
        fc = "#0e3d7e" if s >= 0.75 else "#338ced" if s >= 0.5 else "#cce3fd" if s > 0 else GREY
        ink = "white" if s >= 0.5 else T
        ax.add_patch(Rectangle((c + 0.03, y + 0.05), 0.94, 0.9, fc=fc, ec="none"))
        ax.text(c + 0.5, y + 0.6, f"{a} of {b}", ha="center", va="center", fontsize=10, fontweight="semibold", color=ink)
        ax.text(c + 0.5, y + 0.27, f"{int(s * 100 + 0.5)}%", ha="center", va="center", fontsize=7.5, color=ink)
for c, col in enumerate(cols):
    ax.text(c + 0.5, 3.1, col.replace(": ", ":\n"), ha="center", va="bottom", fontsize=8.5, color=T, clip_on=False)
ax.plot([2, 2], [0, 3], color=T2, lw=0.8)
fig.text(0.015, 0.955, "Origin and indicators: African entries vs. the rest", fontsize=11.5,
         fontweight="semibold", color=T, va="top")
fig.text(0.015, 0.02, "Google: Q2 and Q3 2026 bulletins. Meta: H2 2026 network summaries; the six others include one "
         "citing unnamed 'African nations'.\nCompare within each company, not across them. Source: AIOTA pilot dataset.",
         fontsize=7, color=T2, va="bottom")
save(fig, "article_fig3_origin_indicators")
print("wrote article_fig2_russia_network and article_fig3_origin_indicators (png, svg)")
