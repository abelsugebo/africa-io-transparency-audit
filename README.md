# Africa Influence Operations Transparency Audit (AIOTA), pilot

**Who counts in the takedown reports?** A reproducible audit of how Google, Meta and OpenAI's public influence-operation disclosures represent Sub-Saharan Africa, July 1 to November 26, 2026.

Author: Abel W. Sugebo, Inform Africa. Pilot dataset v0.1, 27 November 2026.

## Headline findings

1. **Visibility is uneven and not comparable across companies.** 8 of 251 Google bulletin entries (3.2%) concern Sub-Saharan Africa, covering 281 of 59,939 terminated YouTube channels (0.47%). 4 of Meta's 10 H2 2026 networks target African countries, plus a fifth that cites "several African nations" without naming them. None of OpenAI's 3 in-window cases does.
2. **Google rarely says who is behind its African takedowns.** 1 of 8 African entries names the country an operation is linked to, versus 154 of 243 other entries (12.5% vs 63.4%; Fisher's exact p = 0.006, small n). In Q3, 0 of 3 African entries were attributed versus 75 of 90 others. Google's Q1 bulletin attributed all five of its Africa-related entries, so this is a recent pattern, not a fixed rule.
3. **Language visibility is a company-level issue, not an African one.** Google states content languages for 98% of all entries and for every African entry, including Lingala and Zulu. Meta states no content language for any network.
4. **Meta's indicators skip the African side of its operations.** 3 of 4 African networks have published indicators, but only 1 (Iran's network targeting Nigeria, South Africa, Kenya, Ethiopia and Sudan) has indicators for its African-facing assets. The largest, a France/Spain-based network with about 184,200 Page followers and $21,400 in ad spend, targeting France and seven Francophone African countries, has none.
5. **African investigations cannot be matched to platform disclosures.** None of 12 independent African investigations could be confirmed against an in-window disclosure. Ethiopia's June 2026 election, Uganda's January 2026 election and Sudan's SAF-aligned networks have no corresponding disclosure. The one clear link, Code for Africa's "Dr Manuel Godsin" work, built on OpenAI and Meta reports from earlier in 2026. Graphika and Code for Africa's August 2026 ghost-reporter study, produced with Meta's support, maps in detail a tactic that Meta's H1 2026 report mentioned in one sentence, and ties it to two amplification networks Meta disclosed before the window.

## Repository layout

```
data/raw/        primary-source snapshots and transcriptions (Google bulletins; Meta GitHub indicators at a recorded commit)
data/processed/  aiota_entries.csv (265 coded records), independent_evidence.csv (12 items)
docs/            CODEBOOK.md (definitions, rules, limitations), SOURCES.md
verification/    live-page extractions of the Google bulletins and the comparison script
scripts/         build_dataset.py, analyze.py, article_figures.py
outputs/         summary_stats.md/.json, disclosure_quality_matrix.csv, figures/
AIOTA_pilot_dataset.xlsx  the same data as a workbook
```

## Reproduce

```bash
pip install -r requirements.txt
python scripts/build_dataset.py   # raw -> data/processed/aiota_entries.csv
python scripts/analyze.py         # statistics, matrix, figures
python scripts/article_figures.py # article Figures 2 and 3
python scripts/build_workbook.py  # AIOTA_pilot_dataset.xlsx (formulas compute when opened in Excel)
```

## Figures in the article

| Article | File in `outputs/figures/` | Data behind it |
|---|---|---|
| Figure 1 | `fig1_ssa_visibility` | `summary_stats.json` (visibility) |
| Figure 2 | `article_fig2_russia_network` | record META-H2-09 in `aiota_entries.csv`; Meta indicator file in `data/raw/meta_threat_research_indicators/` |
| Figure 3 | `article_fig3_origin_indicators` | three rows of `disclosure_quality_matrix.csv` |

`fig2_disclosure_quality` is the full seven-row matrix; the article uses the three-row version.

## Before publication

- Done 27 Nov 2026: all 251 Google rows verified against the live bulletins; Q1-Q3 bulletins archived (see `verification/` and SOURCES.md).
- Read the primary reports for evidence items marked `secondary_citation_only` or `landing_page_only`.
- Add HaqCheck/Inform Africa, PesaCheck and Africa Check cases that can be cited publicly.
- Make this repository public before the article is submitted.
- Have a second coder independently code the 17 Africa-related records and report agreement.

## Licence

Data: CC BY 4.0. Code: MIT. Platform texts quoted in the raw files remain the property of their publishers and are included for verification only.
