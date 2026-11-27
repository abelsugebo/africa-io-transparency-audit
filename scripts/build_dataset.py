"""Build the AIOTA (Africa Influence Operations Transparency Audit) pilot dataset.

Reads the raw transcriptions / snapshots in data/raw, applies the coding rules
documented in docs/CODEBOOK.md, and writes data/processed/aiota_entries.csv.

Run from the repository root:  python scripts/build_dataset.py
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
META_DIR = RAW / "meta_threat_research_indicators"

ND = "not_disclosed"  # codebook rule: missing information is coded as not disclosed, never as "did not occur"

# ---------------------------------------------------------------------------
# Geography and language dictionaries (codebook section 3)
# ---------------------------------------------------------------------------
# World Bank "Sub-Saharan Africa" region (48 economies). Sudan is included, as in Meta's own index.
SSA_COUNTRIES = {
    "Angola": ["Angola"], "Benin": ["Benin", "Beninese"], "Botswana": ["Botswana"],
    "Burkina Faso": ["Burkina Faso", "Burkinabe"], "Burundi": ["Burundi"], "Cabo Verde": ["Cabo Verde", "Cape Verde"],
    "Cameroon": ["Cameroon"], "Central African Republic": ["Central African Republic", "CAR"],
    "Chad": ["Chad"], "Comoros": ["Comoros"], "DR Congo": ["DRC", "Democratic Republic of Congo", "Democratic Republic of the Congo"],
    "Republic of Congo": ["Republic of Congo", "Republic of the Congo", "Congo-Brazzaville"],
    "Cote d'Ivoire": ["Côte d’Ivoire", "Côte d'Ivoire", "Cote d'Ivoire", "Ivory Coast"],
    "Equatorial Guinea": ["Equatorial Guinea"], "Eritrea": ["Eritrea"], "Eswatini": ["Eswatini"],
    "Ethiopia": ["Ethiopia"], "Gabon": ["Gabon"], "Gambia": ["Gambia"], "Ghana": ["Ghana", "Ghanaian"],
    "Guinea": ["Guinea"], "Guinea-Bissau": ["Guinea-Bissau"], "Kenya": ["Kenya"], "Lesotho": ["Lesotho"],
    "Liberia": ["Liberia"], "Madagascar": ["Madagascar"], "Malawi": ["Malawi"], "Mali": ["Mali"],
    "Mauritania": ["Mauritania"], "Mauritius": ["Mauritius"], "Mozambique": ["Mozambique"], "Namibia": ["Namibia"],
    "Niger": ["Niger"], "Nigeria": ["Nigeria"], "Rwanda": ["Rwanda"], "Sao Tome and Principe": ["Sao Tome", "São Tomé"],
    "Senegal": ["Senegal"], "Seychelles": ["Seychelles"], "Sierra Leone": ["Sierra Leone"], "Somalia": ["Somalia"],
    "South Africa": ["South Africa", "South African"], "South Sudan": ["South Sudan"], "Sudan": ["Sudan"],
    "Tanzania": ["Tanzania"], "Togo": ["Togo"], "Uganda": ["Uganda"], "Zambia": ["Zambia"], "Zimbabwe": ["Zimbabwe"],
}
NORTH_AFRICA = {"Morocco": ["Morocco", "Moroccan"], "Algeria": ["Algeria", "Algerian"], "Tunisia": ["Tunisia"],
                "Libya": ["Libya"], "Egypt": ["Egypt"]}
AFRICAN_LANGUAGES = ["Lingala", "Swahili", "Zulu", "Xhosa", "Hausa", "Yoruba", "Igbo", "Amharic", "Oromo",
                     "Tigrinya", "Somali", "Wolof", "Bambara", "Fula", "Fulfulde", "Kinyarwanda", "Kirundi",
                     "Shona", "Sesotho", "Setswana", "Afrikaans", "Luganda", "Malagasy", "Sango"]
GENERIC_AFRICA = re.compile(r"\b(Africa|African|Sahel|Sub-Saharan)\b", re.I)


def _find(names: dict[str, list[str]], text: str) -> list[str]:
    hits = []
    for canon, variants in names.items():
        for v in variants:
            pat = r"(?<![\w-])" + re.escape(v) + r"(?![\w-])"
            if v == "CAR":
                pat = r"\bCAR\b"  # case-sensitive acronym only
                if re.search(pat, text):
                    hits.append(canon)
                    break
                continue
            if re.search(pat, text, flags=re.I):
                # avoid "Sudan" matching inside "South Sudan" and "Guinea" inside compound names
                if canon == "Sudan" and re.search(r"South Sudan", text, re.I) and len(re.findall(r"(?<!South )Sudan", text)) == 0:
                    continue
                if canon == "Guinea" and not re.search(r"(?<!Equatorial )(?<!Papua New )Guinea(?!-Bissau)", text):
                    continue
                if canon == "Niger" and not re.search(r"\bNiger\b(?!ia)", text):
                    continue
                hits.append(canon)
                break
    return sorted(set(hits))


def code_africa(target_text: str, narrative_text: str, languages: str) -> dict:
    """Codebook 3.2: ssa_relevance and its basis."""
    tgt = _find(SSA_COUNTRIES, target_text)
    nar = _find(SSA_COUNTRIES, narrative_text)
    langs = [l for l in AFRICAN_LANGUAGES if re.search(rf"\b{l}\b", languages or "", re.I)]
    na = sorted(set(_find(NORTH_AFRICA, target_text) + _find(NORTH_AFRICA, narrative_text)))
    generic = bool(GENERIC_AFRICA.search(target_text + " " + narrative_text))
    if tgt:
        rel, basis = "yes", "explicit_target"
    elif nar:
        rel, basis = "yes", "narrative_subject"
    elif langs:
        rel, basis = "yes", "african_language_only"
    elif generic:
        rel, basis = "uncertain", "unnamed_african_countries"
    else:
        rel, basis = "no", ""
    return {
        "ssa_relevance": rel,
        "ssa_basis": basis,
        "ssa_countries": "; ".join(sorted(set(tgt + nar))),
        "african_languages": "; ".join(langs),
        "north_africa_countries": "; ".join(na),
    }


# ---------------------------------------------------------------------------
# Google bulletins
# ---------------------------------------------------------------------------
GOOGLE = [
    {"file": "google_q2_2026_entries.psv", "report": "Google Influence Operations Bulletin Q2 2026",
     "url": "https://blog.google/security/influence-operations-bulletin-q2-2026/",
     "publication_date": "2026-07-31", "period": "2026-04-01/2026-06-30", "rid": "GQ2"},
    {"file": "google_q3_2026_entries.psv", "report": "Google Influence Operations Bulletin Q3 2026",
     "url": "https://blog.google/security/influence-operations-bulletin-q3-2026/",
     "publication_date": "2026-10-30", "period": "2026-07-01/2026-09-30", "rid": "GQ3"},
]
# Entries whose text says "We received leads from X that supported us in this investigation" (live page, 27 Nov 2026)
GOOGLE_LEADS = {"GQ3-Aug-14": "leads from Anthropic", "GQ3-Aug-18": "leads from Amnesty International",
                "GQ3-Aug-26": "leads from Meta", "GQ3-Sep-03": "leads from Meta"}
ASSET_NAMES = {"YT": "youtube_channels", "BLOG": "blogger_blogs", "ADS": "ads_accounts",
               "DOMAIN": "news_domains_blocked", "PLAY": "play_developers"}


def parse_assets(s: str) -> dict:
    out = {v: 0 for v in ASSET_NAMES.values()}
    for part in s.split(";"):
        k, n = part.split(":")
        out[ASSET_NAMES[k.strip()]] += int(n)
    return out


def google_records() -> list[dict]:
    recs = []
    for g in GOOGLE:
        for line in (RAW / g["file"]).read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            month, no, assets, linked, langs, desc = [x.strip() for x in line.split("|")]
            a = parse_assets(assets)
            consulting = "consulting firm" in desc
            desc_clean = desc.replace(" [linked to a Russian consulting firm]", "")
            africa = code_africa(target_text="", narrative_text=desc_clean, languages=langs)
            if linked in NORTH_AFRICA:  # origin country counts toward the North Africa flag
                na = set(filter(None, africa["north_africa_countries"].split("; "))) | {linked}
                africa["north_africa_countries"] = "; ".join(sorted(na))
            recs.append({
                "record_id": f"{g['rid']}-{month}-{int(no):02d}",
                "platform": "Google", "core_sample": "yes",
                "report_title": g["report"], "report_url": g["url"],
                "publication_date": g["publication_date"], "activity_period": ND,
                "enforcement_period": f"{month} 2026 (month of termination)",
                "entry_label": f"{month} #{no}",
                "operation_origin": linked if linked != "NONE" else ND,
                "target_countries": ND,  # Google bulletins describe content, not audiences
                "narrative_summary": desc_clean,
                "languages": langs if langs != "NOT_STATED" else ND,
                **africa,
                "actor_attribution": "Russian consulting firm (unnamed)" if consulting else (
                    f"country-level: {linked}" if linked != "NONE" else ND),
                "actor_named": "no",
                **a,
                "facebook_accounts": "", "facebook_pages": "", "facebook_groups": "", "instagram_accounts": "",
                "chatgpt_or_model_accounts": "",
                "reach_disclosed": "no", "reach_detail": ND,
                "tactics_described": "no",
                "ai_involvement": ND,
                "public_indicators_count": 0,
                "africa_facing_indicators": 0,
                "detection_source": GOOGLE_LEADS.get(f"{g['rid']}-{month}-{int(no):02d}", ND),
                "local_partner_credited": "no",
                "disarm_techniques": "",
                "evidence_notes": "One-line bulletin entry.",
            })
    return recs


# ---------------------------------------------------------------------------
# Meta H2 2026 (GitHub index rows + network summaries; ATR published Aug 2026)
# ---------------------------------------------------------------------------
META_URL_BASE = "https://github.com/facebook/threat-research/blob/main/indicators/"
META_COMMON = {"platform": "Meta", "core_sample": "yes",
               "report_title": "Meta Adversarial Threat Report H2 2026 (published Aug 2026) + Threat Research Indicators index",
               "publication_date": "2026-08", "activity_period": ND,
               "enforcement_period": "primarily H1 2026 (per report executive summary)",
               "ai_involvement": "yes (report: every CIB network in the report used some form of generative AI)",
               "tactics_described": "yes", "reach_disclosed": "yes"}
# fb, pages, groups, ig, followers text, ad spend, origin, targets, actor attribution, actor_named, detection, disarm
META = [
    ("meta-h2-2026-russia-cib-based-network-2.md", 7, 9, 0, 8, "~200 Page followers; ~200 IG followers", "$6,400",
     "Russia", "Western audiences; France primary", "country-level: actors in Russia; front: 'International Burke Institute'", "no",
     "leads from OpenAI", "T0097.204 fake institution persona; T0086 AI-generated images/video; T0101 localized content"),
    ("meta-h2-2026-israel-cib-based-network.md", 215, 4, 0, 1044, "~32,500 Page followers; ~248,000 IG followers", "~$100",
     "Israel", "France; United Kingdom; Australia; Iran; Togo; Gabon; Angola; United States",
     "country-level: individuals in Israel; assessed influence-for-hire", "no",
     "Meta investigation into suspected CIB 'in the region'",
     "T0097 local-brand personas; T0049 flooding/automated comment clusters ('Mother-Child'); T0086 AI-generated comments"),
    ("meta-h2-2026-iran-cib-based-network.md", 4, 0, 0, 31, "~79,400 IG followers", ND,
     "Iran", "United States", "country-level: actors in Iran", "no", "internal investigation",
     "T0097 US-based personas; T0086 AI-generated content"),
    ("meta-h2-2026-iran-cib-based-network-3.md", 23, 13, 1, 11, "~12,800 Page followers; ~400 Group followers; ~4,200 IG followers", ND,
     "Iran", "Nigeria; South Africa; Kenya; Ethiopia; Sudan", "country-level: actors in Iran", "no", ND,
     "T0097 activist personas (researchers, nurses, women's-rights advocates); T0086 AI-generated graphics; T0104 posting into local activist Groups; T0049 self-amplifying comments"),
    ("meta-h2-2026-iran-cib-based-network-2.md", 15, 7, 0, 96, "~23,600 Page followers; ~77,200 IG followers", ND,
     "Iran", "Azerbaijan; Georgia; Armenia", "country-level: Azerbaijani individuals in Iran", "no", ND,
     "T0097 fake local news brands; T0086 AI-generated characters; T0049 engagement clusters"),
    ("meta-h2-2026-france-and-spain-cib-based-network.md", 8, 24, 0, 6, "~184,200 Page followers; ~5,400 IG followers", "$21,400",
     "France and Spain", "France; Mali; Chad; DRC; Senegal; Cameroon; Burkina Faso; Côte d'Ivoire",
     "foreign freelancers, likely working on behalf of Russian individuals", "no", ND,
     "T0097 local-branded Pages; T0114 paid ads (non-civic patriotic ads to build audience, then political seeding); account-farm profiles"),
    ("meta-h2-2026-russia-cib-based-network-3.md", 6, 4, 0, 0, "~15,200 Page followers", "$1,400",
     "Russia", "Hungary", "country-level: individuals in Russia", "no", "Meta investigation; pre-election",
     "T0097 fake local media; dormant-Page renaming; undeclared political ads; T0086 AI-generated content"),
    ("meta-h2-2026-russia-cib-based-network-4.md", 104, 78, 3, 31, "~1,300 / ~9,600 / ~8,000 Page followers; ~10,400 / ~900 IG followers (three campaigns)", ND,
     "Russia", "France; Germany; Hungary; EU; Ukraine; Armenia; Armenian diaspora; Moldova; United States; 'several African nations' (unnamed)",
     "Social Design Agency (SDA); ANO Dialog; us-media[.]ru", "yes", "automated detection + investigation; GLOBSEC credited for one front",
     "Doppelganger brute-force ads; spoofed sites; redirects/geofencing; manipulative polling"),
    ("meta-h2-2026-russia-cib-based-network.md", 16, 24, 1, 0, "~64,600 Page followers", "$27,600",
     "Russia", "Ukraine; Moldova; UAE; Syria; Libya; Central African Republic",
     "country-level: Russian individuals; some previously suspected of Internet Research Agency ties", "partial", ND,
     "T0097 fake local news agencies; fictitious opinion-research pages; Telegram impersonation of Ukrainian politicians"),
    ("h2-2026-ukraine-and-bulgaria-cib-based-network.md", 72, 0, 0, 16, "~500 IG followers", ND,
     "Ukraine and Bulgaria", "United States; Germany; Italy; United Kingdom; Netherlands; France; Belgium; Latvia; Ukraine; Moldova",
     "a Ukrainian expat in Bulgaria", "no", ND,
     "T0097 localized news Pages/sites; LLM-generated articles; fake bylines; scripted amplification"),
]
IOC_ROW = re.compile(r"^\| (Domain|URL|Social Media Account|IP|IP Address|Email|Hash) \|", re.M)
# Africa-facing indicators: assessed manually from the IOC values (see evidence_notes)
AFRICA_FACING_IOCS = {"meta-h2-2026-iran-cib-based-network-3.md": 7}


def meta_summary(fname: str) -> tuple[str, str, int]:
    txt = (META_DIR / fname).read_text(encoding="utf-8")
    title = txt.splitlines()[0].lstrip("# ").strip()
    m = re.search(r"## Meta’s Adversarial Threat Report Network Summary\n(.*?)## Indicators of Compromise", txt, re.S)
    summary = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    return title, summary, len(IOC_ROW.findall(txt))


def meta_records() -> list[dict]:
    recs = []
    for i, (f, fb, pg, gr, ig, fol, ads, origin, targets, actor, named, detect, disarm) in enumerate(META, 1):
        title, summary, iocs = meta_summary(f)
        africa = code_africa(target_text=targets, narrative_text=summary, languages="")
        notes = f"IOCs published: {iocs}. Ad spend: {ads}."
        if f in AFRICA_FACING_IOCS:
            notes += " All 7 IOCs are X accounts with persona names styled for African audiences."
        elif africa["ssa_relevance"] != "no":
            notes += " None of the published IOCs relates to the African-facing part of the operation."
        recs.append({
            **META_COMMON,
            "record_id": f"META-H2-{i:02d}", "report_url": META_URL_BASE + f, "entry_label": title,
            "operation_origin": origin, "target_countries": targets,
            "narrative_summary": summary,
            "languages": ND,  # no summary explicitly states content languages
            **africa,
            "actor_attribution": actor, "actor_named": named,
            "youtube_channels": "", "blogger_blogs": "", "ads_accounts": "", "news_domains_blocked": "", "play_developers": "",
            "facebook_accounts": fb, "facebook_pages": pg, "facebook_groups": gr, "instagram_accounts": ig,
            "chatgpt_or_model_accounts": "",
            "reach_detail": fol,
            "public_indicators_count": iocs,
            "africa_facing_indicators": AFRICA_FACING_IOCS.get(f, 0),
            "detection_source": detect,
            "local_partner_credited": "no",
            "disarm_techniques": disarm,
            "evidence_notes": notes,
        })
    return recs


# ---------------------------------------------------------------------------
# OpenAI (all influence-operation disclosures published in the window) and
# Anthropic (supplementary, outside the pre-registered three-platform sample)
# ---------------------------------------------------------------------------
AI_LAB = [
    dict(record_id="OAI-2026-08-25", platform="OpenAI", core_sample="yes",
         report_title="Disrupting a new covert influence campaign from Russia",
         report_url="https://openai.com/index/disrupting-malicious-uses-of-ai-influence-campaign-russia/",
         publication_date="2026-08-25", entry_label="International Burke Institute (IBI) operation",
         operation_origin="Russia (very likely)", target_countries="Western audiences (English-language posts on X, Facebook, LinkedIn, Telegram, Substack)",
         narrative_summary="ChatGPT used mainly to write promotional posts for the 'International Burke Institute', a purported Israel-based expert community; pro-Russia narratives; limited reach.",
         languages="Prompts in Russian; outputs mostly English",
         actor_attribution="country-level: Russia; front named (IBI)", actor_named="no",
         reach_detail="Limited: most posts received few views", tactics_described="yes",
         ai_involvement="yes", public_indicators_count="named front and personas (no machine-readable IOC file)",
         detection_source=ND, disarm_techniques="T0097.204 fake institution; T0049 comment/post amplification",
         evidence_notes="Same front reported by Meta (META-H2-01); Meta credits OpenAI leads."),
    dict(record_id="OAI-2026-10-08-A", platform="OpenAI", core_sample="yes",
         report_title="Disrupting AI-enabled 'false front' operations",
         report_url="https://openai.com/index/disrupting-ai-enabled-false-front-operations",
         publication_date="2026-10-08", entry_label="'Dark Clark' (Social Research Center front)",
         operation_origin="Russia", target_countries="Argentina; Bolivia; Ecuador; Peru; Panama; Poland",
         narrative_summary="Fake think-tank persona 'Mia Clark' controlling a Latin American 'Social Research Center'; anti-Ukraine messaging and local politics.",
         languages="Russian; Spanish", actor_attribution="country-level: Russia; consistent with a commercial for-hire actor", actor_named="no",
         reach_detail="Breakout Scale Category 5", tactics_described="yes", ai_involvement="yes",
         public_indicators_count="named fronts, personas and outlets (no machine-readable IOC file)",
         detection_source=ND, disarm_techniques="T0097.204 fake institution; T0097.202 fake researcher persona; media placement",
         evidence_notes="No African country, outlet or audience mentioned."),
    dict(record_id="OAI-2026-10-08-B", platform="OpenAI", core_sample="yes",
         report_title="Disrupting AI-enabled 'false front' operations",
         report_url="https://openai.com/index/disrupting-ai-enabled-false-front-operations",
         publication_date="2026-10-08", entry_label="'Bogus Bylines' (seven fake journalist personas)",
         operation_origin="Iran", target_countries="Global English-language outlets; US audiences",
         narrative_summary="~100 articles under seven fake bylines in roughly a dozen outlets, July 2025 - Oct 2026; US-Iran war narratives.",
         languages="Persian; English", actor_attribution="country-level: Iran", actor_named="no",
         reach_detail="Breakout Scale Category 4 (articles), Category 2 (comments)", tactics_described="yes", ai_involvement="yes",
         public_indicators_count="seven persona names; outlets not named", detection_source=ND,
         disarm_techniques="T0097.100 fake journalist personas; media placement; T0049 comment amplification",
         evidence_notes="Outlets not named, so audience geography cannot be checked. No African mention."),
    dict(record_id="ANT-2026-09-10", platform="Anthropic", core_sample="no (supplementary)",
         report_title="Detecting and countering misuse of AI: September 2026",
         report_url="https://www.anthropic.com/threat-intelligence-report-september-2026",
         publication_date="2026-09-10", entry_label="GTG-84002 (UAE-directed operation)",
         operation_origin="UAE (government officials, high confidence)",
         target_countries="Global Muslim Brotherhood discourse; European Parliament; UN Human Rights Council",
         narrative_summary="~300 inauthentic influencer accounts; front NGO; ghost-written UN HRC testimony; counter-accountability dossiers on UN special rapporteurs critical of the UAE's conduct in Sudan.",
         languages=ND, actor_attribution="UAE government officials (high confidence)", actor_named="yes",
         reach_detail="Could not determine whether materials reached audiences", tactics_described="yes", ai_involvement="yes",
         public_indicators_count=ND, detection_source=ND, disarm_techniques="T0097 fake NGO/persona; dossiers on critics; testimony laundering",
         evidence_notes="Outside the three-platform sample; logged because it is an AI-company disclosure in the window with a Sudan dimension."),
]


def ai_lab_records() -> list[dict]:
    recs = []
    for r in AI_LAB:
        africa = code_africa(target_text=r["target_countries"], narrative_text=r["narrative_summary"], languages=r["languages"])
        recs.append({
            "activity_period": "Jul 2025 - Oct 2026" if r["record_id"] == "OAI-2026-10-08-B" else ND,
            "enforcement_period": ND,
            **r, **africa,
            "youtube_channels": "", "blogger_blogs": "", "ads_accounts": "", "news_domains_blocked": "", "play_developers": "",
            "facebook_accounts": "", "facebook_pages": "", "facebook_groups": "", "instagram_accounts": "",
            "chatgpt_or_model_accounts": "cluster (count not disclosed)" if r["platform"] == "OpenAI" else ND,
            "reach_disclosed": "yes" if r["reach_detail"] != ND else "no",
            "africa_facing_indicators": 0,
            "local_partner_credited": "no",
        })
    return recs


FIELDS = [
    "record_id", "platform", "core_sample", "report_title", "report_url", "publication_date", "activity_period",
    "enforcement_period", "entry_label", "operation_origin", "target_countries", "narrative_summary", "languages",
    "ssa_relevance", "ssa_basis", "ssa_countries", "african_languages", "north_africa_countries",
    "actor_attribution", "actor_named",
    "youtube_channels", "blogger_blogs", "ads_accounts", "news_domains_blocked", "play_developers",
    "facebook_accounts", "facebook_pages", "facebook_groups", "instagram_accounts", "chatgpt_or_model_accounts",
    "reach_disclosed", "reach_detail", "tactics_described", "ai_involvement",
    "public_indicators_count", "africa_facing_indicators", "detection_source", "local_partner_credited",
    "disarm_techniques", "local_corroboration", "evidence_notes",
]

# Codebook 5: links to independent investigations (see data/processed/independent_evidence.csv)
CORROBORATION = {
    "GQ2-Jun-38": "IE-06 plausible overlap (pro-Traore YouTube ecosystem); not confirmable: no channel names or attribution published",
    "GQ2-Apr-22": "IE-11 and IE-04 document coordinated amplification and Russian operations in SA; thematic overlap only, not confirmable",
    "GQ2-May-55": "none found in pilot search",
    "GQ3-Jul-21": "none found in pilot search",
    "GQ3-Aug-40": "none found in pilot search",
    "GQ3-Aug-37": "none found in pilot search",
    "GQ2-Jun-07": "none found in pilot search",
    "GQ2-May-05": "none found in pilot search (CfA 2026 Ghana work concerns a pro-Russian campaign, not this domestic one)",
    "META-H2-04": "IE-01 lists Nigeria as a target of foreign campaigns but does not cite this Iranian network",
    "META-H2-06": "IE-04 (Africa Politology leak) documents Russian Sahel operations; Meta does not link this network to it",
    "META-H2-09": "IE-04 documents SVR-run operations in CAR; Meta cites earlier IRA ties instead; link not established publicly",
    "META-H2-02": "none found in pilot search",
    "META-H2-08": "African targets unnamed, so corroboration is impossible",
    "ANT-2026-09-10": "IE-09 reports UAE oversight of RSF media activity; thematic overlap with this disclosure",
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = google_records() + meta_records() + ai_lab_records()
    for r in rows:
        r.setdefault("local_corroboration", "")
        if r["record_id"] in CORROBORATION:
            r["local_corroboration"] = CORROBORATION[r["record_id"]]
        elif r["ssa_relevance"] == "no":
            r["local_corroboration"] = "n/a"
    with open(OUT / "aiota_entries.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} records -> {OUT / 'aiota_entries.csv'}")
    for r in rows:
        if r["ssa_relevance"] != "no" or r["north_africa_countries"]:
            print(f"  {r['record_id']:<16} {r['ssa_relevance']:<10} {r['ssa_basis']:<26} "
                  f"SSA=[{r['ssa_countries']}] lang=[{r['african_languages']}] NA=[{r['north_africa_countries']}] origin={r['operation_origin']}")


if __name__ == "__main__":
    main()
