"""Compute AIOTA pilot statistics and render the two publication graphics.

Run from the repository root after build_dataset.py:  python scripts/analyze.py
Outputs: outputs/summary_stats.json, outputs/summary_stats.md,
         outputs/disclosure_quality_matrix.csv, outputs/figures/*.png|svg
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd
from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "aiota_entries.csv"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

ND = "not_disclosed"
df = pd.read_csv(DATA, dtype=str).fillna("")
core = df[df.core_sample == "yes"].copy()
core["is_ssa"] = core.ssa_relevance == "yes"

stats: dict = {}

# ---------------------------------------------------------------- visibility
vis = []
for plat in ["Google", "Meta", "OpenAI"]:
    d = core[core.platform == plat]
    n, k = len(d), int(d.is_ssa.sum())
    unc = int((d.ssa_relevance == "uncertain").sum())
    vis.append({"platform": plat, "entries": n, "ssa_entries": k, "uncertain_entries": unc,
                "ssa_share_pct": round(100 * k / n, 1)})
stats["visibility"] = vis

g = core[core.platform == "Google"].copy()
for c in ["youtube_channels"]:
    g[c] = pd.to_numeric(g[c], errors="coerce").fillna(0).astype(int)
yt_total, yt_ssa = int(g.youtube_channels.sum()), int(g[g.is_ssa].youtube_channels.sum())
stats["google_youtube_channels"] = {"total": yt_total, "ssa": yt_ssa,
                                    "ssa_share_pct": round(100 * yt_ssa / yt_total, 2)}
stats["google_by_bulletin"] = []
for rid, label in [("GQ2", "Q2 2026 (pub. 2026-07-31)"), ("GQ3", "Q3 2026 (pub. 2026-10-30)")]:
    d = g[g.record_id.str.startswith(rid)]
    s, o = d[d.is_ssa], d[~d.is_ssa]
    stats["google_by_bulletin"].append({
        "bulletin": label, "entries": len(d), "ssa_entries": len(s),
        "ssa_origin_named": int((s.operation_origin != ND).sum()),
        "other_origin_named": int((o.operation_origin != ND).sum()), "other_entries": len(o)})

# --------------------------------------------------------------- attribution
s, o = g[g.is_ssa], g[~g.is_ssa]
a = [[int((s.operation_origin != ND).sum()), int((s.operation_origin == ND).sum())],
     [int((o.operation_origin != ND).sum()), int((o.operation_origin == ND).sum())]]
odds, p = fisher_exact(a)
stats["google_attribution"] = {
    "ssa_named": a[0][0], "ssa_total": len(s), "ssa_pct": round(100 * a[0][0] / len(s), 1),
    "other_named": a[1][0], "other_total": len(o), "other_pct": round(100 * a[1][0] / len(o), 1),
    "fisher_exact_p_two_sided": round(float(p), 4),
    "caveat": "n=8 African entries; treat as a pilot signal, not a settled pattern",
    "q1_context": "Q1 2026 bulletin (outside window): all 5 Africa-related entries named an origin; 77 of 86 other entries did",
}

# ------------------------------------------------------- language visibility
g_lang = g[g.languages != ND]
stats["google_languages"] = {
    "entries_with_language": len(g_lang), "entries": len(g),
    "african_languages_named": sorted(set(x for v in g.african_languages if v for x in v.split("; "))),
}
m = core[core.platform == "Meta"].copy()
m["iocs"] = pd.to_numeric(m.public_indicators_count, errors="coerce").fillna(0).astype(int)
m["afr_iocs"] = pd.to_numeric(m.africa_facing_indicators, errors="coerce").fillna(0).astype(int)
ms = m[m.is_ssa]
stats["meta_indicators"] = {
    "ssa_networks": len(ms), "ssa_networks_with_any_ioc": int((ms.iocs > 0).sum()),
    "ssa_networks_with_africa_facing_ioc": int((ms.afr_iocs > 0).sum()),
    "iocs_published_for_ssa_networks": int(ms.iocs.sum()), "africa_facing_iocs": int(ms.afr_iocs.sum()),
    "largest_ssa_network_by_page_followers": "France and Spain-based network: ~184,200 Page followers, $21,400 ad spend, 0 IOCs",
    "languages_stated_in_any_meta_summary": 0,
}
stats["meta_unnamed_african_targets"] = "Doppelganger/ANO Dialog campaign lists 'several African nations' without naming them (coded uncertain)"

# ------------------------------------------------------- local corroboration
ie = pd.read_csv(ROOT / "data" / "processed" / "independent_evidence.csv", dtype=str).fillna("")
stats["independent_evidence"] = ie.match_status.value_counts().to_dict()
stats["independent_evidence_n"] = len(ie)

# ------------------------------------------------- disclosure-quality matrix
def frac(d, cond):
    return int(cond(d).sum()), len(d)

groups = {
    "Google: African entries": g[g.is_ssa], "Google: all other entries": g[~g.is_ssa],
    "Meta: African networks": m[m.is_ssa], "Meta: all other networks": m[~m.is_ssa],
}
rows = [
    ("Origin country named", lambda d: d.operation_origin != ND),
    ("Target audience stated", lambda d: d.target_countries != ND),
    ("Content language stated", lambda d: d.languages != ND),
    ("Tactics described", lambda d: d.tactics_described == "yes"),
    ("Reach or audience size given", lambda d: d.reach_disclosed == "yes"),
    ("Indicators (IOCs) published", lambda d: pd.to_numeric(d.public_indicators_count, errors="coerce").fillna(0) > 0),
    ("IOCs cover the African-facing assets", lambda d: pd.to_numeric(d.africa_facing_indicators, errors="coerce").fillna(0) > 0),
]
mat = []
for rname, fn in rows:
    rec = {"dimension": rname}
    for gname, d in groups.items():
        if rname.startswith("IOCs cover") and "other" in gname:
            rec[gname] = "n/a"
            continue
        k, n = frac(d, fn)
        rec[gname] = f"{k}/{n}"
    mat.append(rec)
mat_df = pd.DataFrame(mat)
mat_df.to_csv(OUT / "disclosure_quality_matrix.csv", index=False)
stats["disclosure_quality_matrix"] = mat

(OUT / "summary_stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False))

# ============================================================== FIGURES
for f in font_manager.findSystemFonts():
    if "Inter" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 10, "svg.fonttype": "none"})
TEXT, TEXT2, GRID, SURF = "#191919", "#666666", "#e4e4e4", "#ffffff"
BLUE, REST = "#257de0", "#d9d9d9"
SEQ = ["#efefef", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

# ---- Figure 1: visibility (share of entries concerning Sub-Saharan Africa)
fig, ax = plt.subplots(figsize=(7.2, 2.9), dpi=200)
labels = ["Google bulletins\n(Q2 + Q3 2026)", "Meta H2 2026\nthreat indicators", "OpenAI\n(Aug + Oct 2026)"]
for i, v in enumerate(vis):
    y = len(vis) - 1 - i
    share = v["ssa_entries"] / v["entries"]
    ax.barh(y, 1, height=0.56, color=REST, edgecolor=SURF, linewidth=2)
    if share > 0:
        ax.barh(y, share, height=0.56, color=BLUE, edgecolor=SURF, linewidth=2)
    unit = "entries" if v["platform"] == "Google" else ("networks" if v["platform"] == "Meta" else "cases")
    txt = f"{v['ssa_entries']} of {v['entries']} {unit}  ({v['ssa_share_pct']:.1f}%)"
    if v["uncertain_entries"]:
        txt += f"\n+ {v['uncertain_entries']} more citing unnamed 'African nations'"
    ax.text(share + 0.012, y, txt, va="center", ha="left", color=TEXT, fontsize=8.6)
ax.set_yticks(range(len(vis)))
ax.set_yticklabels(labels[::-1], color=TEXT, fontsize=9)
ax.set_xlim(0, 1)
ax.set_ylim(-0.55, len(vis) - 0.45)
ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
ax.tick_params(axis="x", colors=TEXT2, labelsize=8, length=0)
ax.tick_params(axis="y", length=0)
for sp in ax.spines.values():
    sp.set_visible(False)
ax.grid(axis="x", color=GRID, linewidth=0.8)
ax.set_axisbelow(True)
fig.text(0.01, 0.97, "How often do platform disclosures concern Sub-Saharan Africa?", fontsize=11.5,
         fontweight="semibold", color=TEXT, va="top")
fig.text(0.01, 0.885, "Share of reported entries naming an SSA country as target or subject, or using an African language.",
         fontsize=8.5, color=TEXT2, va="top")
fig.text(0.01, 0.02, "Entry definitions differ by company (Google: one-line enforcement items; Meta: network write-ups; OpenAI: case studies),\n"
         "so compare within platforms, not across them. Publication window Jul 1 - Nov 26, 2026. Source: AIOTA pilot dataset.",
         fontsize=7, color=TEXT2, va="bottom")
fig.subplots_adjust(left=0.2, right=0.97, top=0.78, bottom=0.2)
for ext in ("png", "svg"):
    fig.savefig(FIG / f"fig1_ssa_visibility.{ext}", facecolor=SURF)
plt.close(fig)

# ---- Figure 2: disclosure-quality matrix
cols = list(groups.keys())
fig, ax = plt.subplots(figsize=(7.6, 4.1), dpi=200)
for r, rec in enumerate(mat):
    for c, col in enumerate(cols):
        val = rec[col]
        y = len(mat) - 1 - r
        if val == "n/a":
            ax.add_patch(plt.Rectangle((c, y), 1, 1, facecolor=SURF, edgecolor=SURF, lw=3, hatch="////", alpha=1))
            ax.add_patch(plt.Rectangle((c + 0.03, y + 0.06), 0.94, 0.88, facecolor="none", edgecolor=GRID, lw=0.8, hatch="////"))
            ax.text(c + 0.5, y + 0.5, "n/a", ha="center", va="center", color=TEXT2, fontsize=8.5)
            continue
        k, n = map(int, val.split("/"))
        share = k / n if n else 0
        step = SEQ[min(int(round(share * (len(SEQ) - 1))), len(SEQ) - 1)]
        ax.add_patch(plt.Rectangle((c + 0.03, y + 0.06), 0.94, 0.88, facecolor=step, edgecolor=SURF, lw=0))
        ink = "#ffffff" if share >= 0.6 else TEXT
        ax.text(c + 0.5, y + 0.56, f"{share:.0%}", ha="center", va="center", color=ink, fontsize=10, fontweight="semibold")
        ax.text(c + 0.5, y + 0.26, f"{k} of {n}", ha="center", va="center", color=ink, fontsize=7.5)
ax.set_xlim(0, len(cols))
ax.set_ylim(0, len(mat))
ax.set_xticks([i + 0.5 for i in range(len(cols))])
ax.set_xticklabels([c.replace(": ", ":\n") for c in cols], color=TEXT, fontsize=8.5)
ax.xaxis.tick_top()
ax.set_yticks([len(mat) - 1 - i + 0.5 for i in range(len(mat))])
ax.set_yticklabels([r["dimension"] for r in mat], color=TEXT, fontsize=8.5)
ax.tick_params(length=0)
for sp in ax.spines.values():
    sp.set_visible(False)
ax.axvline(2, color=TEXT2, lw=0.8)
fig.text(0.01, 0.985, "What the disclosures tell researchers, African entries vs. the rest", fontsize=11.5,
         fontweight="semibold", color=TEXT, va="top")
fig.text(0.01, 0.92, "Share of entries in which each element is disclosed. Darker = disclosed more often.", fontsize=8.5,
         color=TEXT2, va="top")
fig.text(0.01, 0.015, "Google: Q2 + Q3 2026 bulletins (8 African entries, 243 others). Meta: H2 2026 (4 African networks; the 6 others include one naming\n"
         "unspecified 'African nations'). OpenAI omitted: none of its 3 in-window cases concerned Africa. Source: AIOTA pilot dataset.",
         fontsize=7, color=TEXT2, va="bottom")
fig.subplots_adjust(left=0.3, right=0.985, top=0.75, bottom=0.12)
for ext in ("png", "svg"):
    fig.savefig(FIG / f"fig2_disclosure_quality.{ext}", facecolor=SURF)
plt.close(fig)

# ------------------------------------------------------------- markdown summary
L = ["# AIOTA pilot: summary statistics", "", "Generated by scripts/analyze.py from data/processed/aiota_entries.csv.", ""]
L += ["## Visibility", "", "| Platform | Entries | SSA entries | Share |", "|---|---|---|---|"]
L += [f"| {v['platform']} | {v['entries']} | {v['ssa_entries']} (+{v['uncertain_entries']} uncertain) | {v['ssa_share_pct']}% |" for v in vis]
ga = stats["google_attribution"]
yt = stats["google_youtube_channels"]
L += ["", f"Google YouTube channels: {yt['ssa']:,} of {yt['total']:,} terminated channels were in SSA-related entries ({yt['ssa_share_pct']}%).",
      "", "## Google attribution", "",
      f"- African entries naming an origin: {ga['ssa_named']} of {ga['ssa_total']} ({ga['ssa_pct']}%)",
      f"- All other entries naming an origin: {ga['other_named']} of {ga['other_total']} ({ga['other_pct']}%)",
      f"- Fisher's exact test, two-sided p = {ga['fisher_exact_p_two_sided']} ({ga['caveat']})",
      f"- Context: {ga['q1_context']}", ""]
for b in stats["google_by_bulletin"]:
    L.append(f"- {b['bulletin']}: African {b['ssa_origin_named']}/{b['ssa_entries']} named; other {b['other_origin_named']}/{b['other_entries']} named")
mi = stats["meta_indicators"]
L += ["", "## Meta indicators", "",
      f"- African networks with any published IOC: {mi['ssa_networks_with_any_ioc']} of {mi['ssa_networks']}",
      f"- African networks whose IOCs cover their African-facing assets: {mi['ssa_networks_with_africa_facing_ioc']} of {mi['ssa_networks']}",
      f"- IOCs published for African networks: {mi['iocs_published_for_ssa_networks']}, of which Africa-facing: {mi['africa_facing_iocs']}",
      f"- {mi['largest_ssa_network_by_page_followers']}", "",
      "## Disclosure-quality matrix", "", mat_df.to_markdown(index=False), "",
      "## Independent evidence match status", ""]
L += [f"- {k}: {v}" for k, v in stats["independent_evidence"].items()]
(OUT / "summary_stats.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
