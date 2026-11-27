"""Write AIOTA_pilot_dataset.xlsx from the processed CSVs. Summary and matrix cells are live formulas."""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
ent = pd.read_csv(ROOT / "data/processed/aiota_entries.csv", dtype=str).fillna("")
ie = pd.read_csv(ROOT / "data/processed/independent_evidence.csv", dtype=str).fillna("")

F = "Arial"
H = Font(name=F, bold=True, color="FFFFFF", size=10)
HF = PatternFill("solid", fgColor="1F3A5F")
B = Font(name=F, size=10)
BB = Font(name=F, size=10, bold=True)
T = Font(name=F, size=14, bold=True)
NOTE = Font(name=F, size=9, italic=True, color="555555")
SSA_FILL = PatternFill("solid", fgColor="E3EEFB")
INPUT = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="D0D0D0")
GRID = Border(bottom=thin)

NUMERIC = {"youtube_channels", "blogger_blogs", "ads_accounts", "news_domains_blocked", "play_developers",
           "facebook_accounts", "facebook_pages", "facebook_groups", "instagram_accounts",
           "public_indicators_count", "africa_facing_indicators"}

wb = Workbook()

# ----------------------------------------------------------------- README
ws = wb.active
ws.title = "README"
lines = [
    ("AIOTA pilot dataset v0.1 (27 Nov 2026)", T),
    ("Africa Influence Operations Transparency Audit. Author: Abel W. Sugebo, Inform Africa.", B),
    ("", B),
    ("Sheets", BB),
    ("Entries: 265 coded disclosure entries (Google 251, Meta 10, OpenAI 3, Anthropic 1 supplementary). SSA-related rows are shaded blue.", B),
    ("Summary: visibility and attribution statistics, computed live from Entries with COUNTIFS/SUMIFS.", B),
    ("Disclosure_Matrix: share of entries disclosing each element, African entries vs the rest (live formulas).", B),
    ("Independent_Evidence: 12 African investigations and their match status against platform disclosures.", B),
    ("Codebook: field definitions. Full rules in docs/CODEBOOK.md.", B),
    ("", B),
    ("How to add a record", BB),
    ("1. Append a row to Entries using the same record_id pattern (e.g. GQ4-Oct-01, META-H1-2027-01).", B),
    ("2. Fill platform, core_sample (yes / no (supplementary)) and ssa_relevance (yes / uncertain / no); write not_disclosed for anything the company does not state.", B),
    ("3. Summary and Disclosure_Matrix update automatically. Formulas read whole columns, so do not insert columns in Entries.", B),
    ("Example of the expected format: row GQ3-Aug-40 (Google, 39 YouTube channels, French and Lingala, origin not_disclosed).", B),
    ("", B),
    ("Core rule: missing information is coded not_disclosed, never as 'did not occur'. Disclosure is not enforcement.", BB),
    ("Sources: see docs/SOURCES.md and the report_url column. Window: publications 1 Jul - 26 Nov 2026.", B),
]
for i, (txt, font) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=txt)
    c.font = font
ws.column_dimensions["A"].width = 140

# ----------------------------------------------------------------- Entries
we = wb.create_sheet("Entries")
cols = list(ent.columns)
for j, c in enumerate(cols, 1):
    cell = we.cell(row=1, column=j, value=c)
    cell.font, cell.fill = H, HF
    cell.alignment = Alignment(wrap_text=True, vertical="top")
for i, row in enumerate(ent.itertuples(index=False), 2):
    ssa = row.ssa_relevance in ("yes", "uncertain")
    for j, c in enumerate(cols, 1):
        v = getattr(row, c)
        if c in NUMERIC and v != "" and v.lstrip("-").isdigit():
            v = int(v)
        cell = we.cell(row=i, column=j, value=v)
        cell.font = B
        cell.alignment = Alignment(vertical="top", wrap_text=c in ("narrative_summary", "evidence_notes", "target_countries"))
        if ssa:
            cell.fill = SSA_FILL
widths = {"record_id": 16, "platform": 10, "core_sample": 12, "report_title": 30, "report_url": 30,
          "entry_label": 28, "narrative_summary": 60, "target_countries": 32, "evidence_notes": 40,
          "actor_attribution": 30, "disarm_techniques": 36, "local_corroboration": 40}
for j, c in enumerate(cols, 1):
    we.column_dimensions[get_column_letter(j)].width = widths.get(c, 15)
we.freeze_panes = "B2"
we.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(ent) + 1}"

col = {c: get_column_letter(j) for j, c in enumerate(cols, 1)}
def R(c):  # whole-column reference into Entries
    return f"Entries!${col[c]}:${col[c]}"

# ----------------------------------------------------------------- Summary
wsum = wb.create_sheet("Summary")
wsum["A1"] = "Visibility of Sub-Saharan Africa (core sample)"; wsum["A1"].font = T
hdr = ["Platform", "Entries", "SSA entries", "Uncertain (unnamed African countries)", "SSA share of entries"]
for j, h in enumerate(hdr, 1):
    c = wsum.cell(row=3, column=j, value=h); c.font, c.fill = H, HF
    c.alignment = Alignment(wrap_text=True)
for i, p in enumerate(["Google", "Meta", "OpenAI"], 4):
    wsum.cell(row=i, column=1, value=p).font = B
    wsum.cell(row=i, column=2, value=f'=COUNTIFS({R("platform")},A{i},{R("core_sample")},"yes")')
    wsum.cell(row=i, column=3, value=f'=COUNTIFS({R("platform")},A{i},{R("core_sample")},"yes",{R("ssa_relevance")},"yes")')
    wsum.cell(row=i, column=4, value=f'=COUNTIFS({R("platform")},A{i},{R("core_sample")},"yes",{R("ssa_relevance")},"uncertain")')
    c = wsum.cell(row=i, column=5, value=f"=IFERROR(C{i}/B{i},0)"); c.number_format = "0.0%"
    for j in range(1, 6):
        wsum.cell(row=i, column=j).font = B
wsum["A8"] = "Entry definitions differ by company (Google: one-line enforcement items; Meta: network write-ups; OpenAI: case studies). Compare within platforms, not across them."
wsum["A8"].font = NOTE

wsum["A10"] = "Google: YouTube channels terminated"; wsum["A10"].font = BB
wsum["A11"] = "All entries"; wsum["B11"] = f'=SUMIFS({R("youtube_channels")},{R("platform")},"Google")'
wsum["A12"] = "SSA-related entries"; wsum["B12"] = f'=SUMIFS({R("youtube_channels")},{R("platform")},"Google",{R("ssa_relevance")},"yes")'
wsum["A13"] = "SSA share of channels"; wsum["B13"] = "=IFERROR(B12/B11,0)"; wsum["B13"].number_format = "0.00%"
wsum["B11"].number_format = wsum["B12"].number_format = "#,##0"

wsum["A15"] = "Google: is the country behind the operation named?"; wsum["A15"].font = BB
for j, h in enumerate(["Group", "Entries", "Origin named", "Share named"], 1):
    c = wsum.cell(row=16, column=j, value=h); c.font, c.fill = H, HF
wsum["A17"] = "African entries"
wsum["B17"] = f'=COUNTIFS({R("platform")},"Google",{R("ssa_relevance")},"yes")'
wsum["C17"] = f'=COUNTIFS({R("platform")},"Google",{R("ssa_relevance")},"yes",{R("operation_origin")},"<>not_disclosed")'
wsum["A18"] = "All other entries"
wsum["B18"] = f'=COUNTIFS({R("platform")},"Google",{R("ssa_relevance")},"<>yes")'
wsum["C18"] = f'=COUNTIFS({R("platform")},"Google",{R("ssa_relevance")},"<>yes",{R("operation_origin")},"<>not_disclosed")'
for r in (17, 18):
    c = wsum.cell(row=r, column=4, value=f"=IFERROR(C{r}/B{r},0)"); c.number_format = "0.0%"
wsum["A19"] = "Fisher's exact test (two-sided), computed in scripts/analyze.py: p = 0.0057. n = 8 African entries: a pilot signal, not a settled pattern."
wsum["A19"].font = NOTE
wsum["A20"] = "Context (outside window): Google's Q1 2026 bulletin named an origin for all 5 Africa-related entries and 77 of 86 others."
wsum["A20"].font = NOTE

wsum["A22"] = "Meta: indicators for African networks"; wsum["A22"].font = BB
wsum["A23"] = "African networks"; wsum["B23"] = f'=COUNTIFS({R("platform")},"Meta",{R("ssa_relevance")},"yes")'
wsum["A24"] = "...with any published IOC"; wsum["B24"] = f'=COUNTIFS({R("platform")},"Meta",{R("ssa_relevance")},"yes",{R("public_indicators_count")},">0")'
wsum["A25"] = "...with IOCs covering African-facing assets"; wsum["B25"] = f'=COUNTIFS({R("platform")},"Meta",{R("ssa_relevance")},"yes",{R("africa_facing_indicators")},">0")'
wsum["A26"] = "IOCs published for African networks"; wsum["B26"] = f'=SUMIFS({R("public_indicators_count")},{R("platform")},"Meta",{R("ssa_relevance")},"yes")'
wsum["A27"] = "...of which African-facing"; wsum["B27"] = f'=SUMIFS({R("africa_facing_indicators")},{R("platform")},"Meta",{R("ssa_relevance")},"yes")'
for row in wsum.iter_rows(min_row=10, max_row=27):
    for c in row:
        if c.font != H and c.font not in (BB, NOTE, T):
            c.font = B
for a in ("A10", "A15", "A22"):
    wsum[a].font = BB
for a in ("A19", "A20"):
    wsum[a].font = NOTE
wsum.column_dimensions["A"].width = 46
for L in "BCDE":
    wsum.column_dimensions[L].width = 18

# ------------------------------------------------------- Disclosure matrix
wm = wb.create_sheet("Disclosure_Matrix")
wm["A1"] = "Share of entries disclosing each element: African entries vs the same company's other entries"; wm["A1"].font = T
groups = [("Google: African entries", "Google", '"yes"'), ("Google: all other entries", "Google", '"<>yes"'),
          ("Meta: African networks", "Meta", '"yes"'), ("Meta: all other networks", "Meta", '"<>yes"')]
for j, (g, _, _) in enumerate(groups, 2):
    c = wm.cell(row=3, column=j, value=g); c.font, c.fill = H, HF; c.alignment = Alignment(wrap_text=True)
c = wm.cell(row=3, column=1, value="Element"); c.font, c.fill = H, HF
dims = [("Origin country named", "operation_origin", '"<>not_disclosed"'),
        ("Target audience stated", "target_countries", '"<>not_disclosed"'),
        ("Content language stated", "languages", '"<>not_disclosed"'),
        ("Tactics described", "tactics_described", '"yes"'),
        ("Reach or audience size given", "reach_disclosed", '"yes"'),
        ("Indicators (IOCs) published", "public_indicators_count", '">0"'),
        ("IOCs cover the African-facing assets", "africa_facing_indicators", '">0"')]
for i, (label, field, crit) in enumerate(dims, 4):
    wm.cell(row=i, column=1, value=label).font = B
    for j, (g, plat, ssa) in enumerate(groups, 2):
        cell = wm.cell(row=i, column=j)
        if field == "africa_facing_indicators" and "other" in g:
            cell.value = "n/a"
        else:
            num = f'COUNTIFS({R("platform")},"{plat}",{R("core_sample")},"yes",{R("ssa_relevance")},{ssa},{R(field)},{crit})'
            den = f'COUNTIFS({R("platform")},"{plat}",{R("core_sample")},"yes",{R("ssa_relevance")},{ssa})'
            cell.value = f"=IFERROR({num}/{den},0)"
            cell.number_format = "0%"
        cell.font = B
        cell.alignment = Alignment(horizontal="center")
wm["A12"] = "OpenAI omitted: none of its 3 in-window cases concerned Africa. 'Other' groups include rows coded uncertain."
wm["A12"].font = NOTE
wm.column_dimensions["A"].width = 38
for L in "BCDE":
    wm.column_dimensions[L].width = 20

# --------------------------------------------------- Independent evidence
wi = wb.create_sheet("Independent_Evidence")
for j, c in enumerate(ie.columns, 1):
    cell = wi.cell(row=1, column=j, value=c); cell.font, cell.fill = H, HF
for i, row in enumerate(ie.itertuples(index=False), 2):
    for j, v in enumerate(row, 1):
        cell = wi.cell(row=i, column=j, value=v); cell.font = B
        cell.alignment = Alignment(vertical="top", wrap_text=True)
        if ie.columns[j - 1] == "review_status" and v.startswith(("secondary_citation", "landing_page")):
            cell.fill = INPUT
            cell.comment = Comment("Check against the primary report before publication.", "AIOTA")
iw = {"evidence_id": 9, "organization": 26, "title": 34, "publication_date": 13, "countries": 20, "evidence_type": 22,
      "platforms": 18, "key_findings": 60, "platform_disclosure_link": 28, "in_window_match": 34, "match_status": 22,
      "review_status": 22, "url": 40}
for j, c in enumerate(ie.columns, 1):
    wi.column_dimensions[get_column_letter(j)].width = iw.get(c, 18)
wi.freeze_panes = "B2"

# ---------------------------------------------------------------- Codebook
wc = wb.create_sheet("Codebook")
cb = [
    ("record_id", "GQ2/GQ3-<Mon>-<nn> Google bulletin entries; META-H2-<nn>; OAI-<date>; ANT-<date>"),
    ("core_sample", "yes = Google, Meta, OpenAI disclosures published 1 Jul - 26 Nov 2026; 'no (supplementary)' excluded from statistics"),
    ("operation_origin", "Country the company links the operation to; not_disclosed if absent (Google: no 'linked to X' phrase)"),
    ("target_countries", "Explicitly stated audiences only. Google bulletins describe content, not audiences: always not_disclosed"),
    ("ssa_relevance", "yes / uncertain / no. World Bank SSA definition (includes Sudan). North Africa flagged separately"),
    ("ssa_basis", "explicit_target > narrative_subject > african_language_only > unnamed_african_countries"),
    ("actor_named", "yes = specific organisation named; partial = prior named entity referenced; no = country-level only"),
    ("tactics_described", "yes if behaviours are described beyond a one-line topic summary"),
    ("reach_disclosed", "yes if followers, views or an impact scale are reported"),
    ("public_indicators_count", "IOC rows in the company's public indicator file"),
    ("africa_facing_indicators", "IOCs relating to the African-facing part of the operation (manual assessment)"),
    ("disarm_techniques", "Provisional analyst mapping to DISARM Red Framework, from the company's description only"),
    ("local_corroboration", "Link to Independent_Evidence; see match_status definitions in docs/CODEBOOK.md"),
    ("not_disclosed", "Core rule: missing information is never coded as 'did not occur'"),
]
for j, h in enumerate(["Field", "Definition"], 1):
    c = wc.cell(row=1, column=j, value=h); c.font, c.fill = H, HF
for i, (f_, d_) in enumerate(cb, 2):
    wc.cell(row=i, column=1, value=f_).font = BB
    c = wc.cell(row=i, column=2, value=d_); c.font = B; c.alignment = Alignment(wrap_text=True)
wc.column_dimensions["A"].width = 26
wc.column_dimensions["B"].width = 110

out = ROOT / "AIOTA_pilot_dataset.xlsx"
wb.save(out)
print(out)
