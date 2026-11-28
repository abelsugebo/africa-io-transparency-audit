# AIOTA Codebook (pilot v0.1, 27 Nov 2026)

Africa Influence Operations Transparency Audit. This codebook defines the unit of analysis, the sample, every field in `data/processed/aiota_entries.csv` and `data/processed/independent_evidence.csv`, and the decision rules applied by `scripts/build_dataset.py`.

## 1. Research question and hypotheses

How adequately do major technology companies' public influence-operation disclosures represent Sub-Saharan African (SSA) information environments, and what limits do those disclosures place on independent researchers, civil society and policymakers?

| ID | Hypothesis | Pilot verdict |
|---|---|---|
| H1 Geographic visibility | African countries receive uneven coverage across public threat reports | Supported, with a caveat: coverage is uneven between companies (Google 3.2% of entries; Meta 40% of networks; OpenAI 0 of 3) but entry definitions differ, so cross-company shares are not comparable |
| H2 Linguistic visibility | Local African languages are less visible or less consistently identified | Not supported as stated. Google names content languages for 98% of all entries and for all 8 African entries (including Lingala and Zulu). Meta names no content language for any network, African or not. The gap is company-wide, not Africa-specific |
| H3 Disclosure quality | Reporting often lacks detail on audiences, tactics, infrastructure and impact | Supported for Google (one-line entries; no audiences, tactics, reach or indicators for any entry). Partly supported for Meta: full write-ups, but indicators rarely cover the African-facing parts of operations (1 of 4 networks) |
| H4 Civil-society disconnect | African researchers document manipulation that cannot readily be matched with platform disclosures | Supported in the pilot: of 12 independent investigations, none could be confirmed against an in-window disclosure; 3 had no corresponding disclosure; 1 (Graphika and Code for Africa, published in the window with Meta's support) has no platform disclosure of its own; 3 overlap plausibly but cannot be confirmed because platforms publish no channel names, identifiers or attribution |

New finding not in the original hypotheses: in Google's two in-window bulletins, 1 of 8 African entries named the country the operation was linked to, against 154 of 243 other entries (Fisher's exact p = 0.006; small n). In the Q1 2026 bulletin (outside the window) all five Africa-related entries were attributed, so this is not a fixed practice.

## 2. Sample

| Parameter | Rule |
|---|---|
| Publication window | 1 July to 26 November 2026 (publication date, not activity date) |
| Core platforms | Google, Meta, OpenAI |
| Google | Every entry in each Influence Operations Bulletin published in the window: Q2 2026 (published 31 Jul 2026, 158 entries) and Q3 2026 (published 30 Oct 2026, 93 entries) |
| Meta | Every H2 2026 row in the Threat Research Indicators index on GitHub (10 networks). These are the CIB networks in the Adversarial Threat Report H2 2026, published August 2026 and covering enforcement primarily in H1 2026. Snapshot commit recorded in `data/raw/meta_threat_research_indicators/_SNAPSHOT_COMMIT.txt` |
| OpenAI | Every influence-operation case published in the window: 25 Aug 2026 (1 case) and 8 Oct 2026 (2 cases) |
| Supplementary | Anthropic's September 2026 threat report case GTG-84002 is logged with `core_sample = no (supplementary)` because it is an AI-company disclosure in the window with a Sudan dimension. It is excluded from all statistics |
| Context only | Google Q1 2026 bulletin (published 8 May 2026): totals and Africa-related entries in `data/raw/google_q1_2026_context.psv`; not coded |

Unit of analysis: one reporting entry as the company presents it. A Google entry is one bullet (one enforcement action); a Meta entry is one network write-up; an OpenAI entry is one named case. Entries are not necessarily unique operations: the same Russia-linked consulting-firm campaign appears in several Google bullets.

## 3. Geography and language rules

**3.1 SSA definition.** World Bank Sub-Saharan Africa region (48 economies), which includes Sudan (Meta's own index also groups Sudan with SSA). North African countries (Morocco, Algeria, Tunisia, Libya, Egypt) are flagged separately in `north_africa_countries` and do not count as SSA.

**3.2 `ssa_relevance`** (applied in this order, first match wins):

| Value | `ssa_basis` | Rule |
|---|---|---|
| yes | explicit_target | An SSA country is named as a target audience (Meta targets field; OpenAI/Anthropic stated targets) |
| yes | narrative_subject | An SSA country is the subject of the content (e.g. Google: "supportive of the Benin government") |
| yes | african_language_only | No SSA country named, but content is in an African language |
| uncertain | unnamed_african_countries | The text refers to Africa, African countries or the Sahel without naming any |
| no | | None of the above |

Google bulletins describe what content says, not who it targets. A Google entry that supports the Benin government is coded `narrative_subject`, not `explicit_target`; the audience is not disclosed.

**3.3 Languages.** `languages` records content languages exactly as stated. `african_languages` lists any of: Lingala, Swahili, Zulu, Xhosa, Hausa, Yoruba, Igbo, Amharic, Oromo, Tigrinya, Somali, Wolof, Bambara, Fula/Fulfulde, Kinyarwanda, Kirundi, Shona, Sesotho, Setswana, Afrikaans, Luganda, Malagasy, Sango. A language is coded only when the company states it; a brand name that sounds Hungarian, for example, is not a language statement.

## 4. Field dictionary (`aiota_entries.csv`)

**Core rule: code missing information as `not_disclosed`, never as "did not occur."**

| Field | Definition |
|---|---|
| record_id | `GQ2-<Mon>-<nn>` / `GQ3-...` (Google bulletin, month, entry number), `META-H2-<nn>`, `OAI-<date>[-A/B]`, `ANT-<date>` |
| platform | Reporting company |
| core_sample | yes / no (supplementary) |
| report_title, report_url | Verifiable primary source |
| publication_date | Date the disclosure was published |
| activity_period | Period of the operation's activity, if stated |
| enforcement_period | Period of enforcement, if stated (Google: month of termination) |
| entry_label | Entry as labelled by the company |
| operation_origin | Country the company links the operation to. Google: the "linked to X" phrase; `not_disclosed` when absent |
| target_countries | Explicitly stated audiences only |
| narrative_summary | Company's description of the content (Google: verbatim gist; Meta: full network summary) |
| languages | Content languages as stated |
| ssa_relevance, ssa_basis, ssa_countries, african_languages, north_africa_countries | See section 3 |
| actor_attribution | Attribution as stated, with level (country-level vs named entity) |
| actor_named | yes = specific organisation named (e.g. Social Design Agency, ANO Dialog, UAE government officials); partial = prior named entity referenced (e.g. "some individuals previously suspected of ties to the Internet Research Agency"); no = country-level only |
| youtube_channels ... play_developers | Google enforcement counts by asset type |
| facebook_accounts ... instagram_accounts | Meta enforcement counts (Doppelganger entry sums its three described campaigns) |
| chatgpt_or_model_accounts | AI-company account counts ("cluster" where no number is given) |
| reach_disclosed, reach_detail | Whether audience size or impact is reported (followers, views, Breakout Scale) |
| tactics_described | yes if behaviours/TTPs are described beyond a one-line topic summary |
| ai_involvement | Company-stated use of generative AI. Meta: report-level statement that every CIB network in the report used some form of generative AI |
| public_indicators_count | Number of indicators of compromise (IOCs) in the public indicator file; OpenAI/Anthropic: description of named assets |
| africa_facing_indicators | Number of published IOCs that relate to the African-facing part of the operation (manual assessment of the IOC values) |
| detection_source | How the company says it found the operation. Google: credited outside leads only (four Q3 entries: Anthropic, Amnesty International, Meta twice; none Africa-related) |
| local_partner_credited | Whether an African researcher or organisation is credited |
| disarm_techniques | Analyst mapping to DISARM Red Framework techniques, supported by the company's own description only. Pilot mapping is provisional and should be checked against the current DISARM release before publication |
| local_corroboration | Link to `independent_evidence.csv` (see section 5) |
| evidence_notes | Limitations and analyst notes |

## 5. Independent evidence (`independent_evidence.csv`)

**Methodological rule:** a debunked false claim is not evidence of an influence operation. Each item is classed as `misinformation_landscape`, `coordinated_manipulation` or `attributed_foreign_interference`, and only the last two can corroborate a platform disclosure.

`match_status` values:

| Value | Meaning |
|---|---|
| linked_pre_window | The investigation explicitly builds on a platform disclosure, but that disclosure predates the window |
| possible_overlap_unconfirmed | Same country, narrative or platform as an in-window entry; public disclosures do not contain enough detail (names, IDs, indicators, attribution) to confirm |
| partial_thematic | Shared theme or actor, different operation |
| different_actor | Same country, but the platform disclosure concerns a different actor |
| no_corresponding_disclosure | No in-window disclosure covers this country/actor |
| platform_supported_no_platform_disclosure | A platform supported or tipped the research, but published no disclosure of its own in the window |
| context_only | Landscape study; cannot corroborate an IO |
| to_code | Not yet reviewed in full |

`review_status` records how much of each source was read; items marked `secondary_citation_only` or `landing_page_only` must be checked against the primary report before publication.

## 6. Disclosure-quality matrix

`outputs/disclosure_quality_matrix.csv` reports, for African entries and for all other entries separately, the share of entries in which each element is disclosed: origin, target audience, content language, tactics, reach, any IOCs, and IOCs covering African-facing assets. Comparing African entries with the same company's other entries isolates Africa-specific gaps from company-wide reporting formats.

## 7. Known limitations

1. Google bulletin entries were first transcribed through a web-fetch tool, then verified on 27 Nov 2026 against the live pages in a browser: all 251 entries match on asset counts, linked-to country and content languages, and the eight African entries match word for word (`verification/compare_google_transcriptions.py`). The Q1, Q2 and Q3 bulletins are archived on the Wayback Machine (links in SOURCES.md). Descriptions of non-African entries are condensed paraphrases.
2. The Meta Adversarial Threat Report PDF was read from a third-party mirror; network summaries were taken from Meta's own GitHub repository, which reproduces the report text.
3. Small numbers: 8 African Google entries, 4 African Meta networks, 3 OpenAI cases. Treat percentages as pilot signals.
4. Disclosure is not enforcement. Absence of an African entry shows what a company published, not what it detected or removed.
5. The independent-evidence search was a bounded pilot (12 items). HaqCheck/Inform Africa, PesaCheck and Africa Check case files have not yet been added.
