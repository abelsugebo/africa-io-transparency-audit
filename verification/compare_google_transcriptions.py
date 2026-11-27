"""Compare live-page extractions of Google bulletins with the AIOTA raw transcriptions.

usage: python compare.py <live.txt> <transcription.psv>
Fields compared per entry: month, entry number, asset counts by type, linked-to country, languages.
"""
import re
import sys


def norm_country(s: str) -> str:
    s = s.strip()
    s = re.sub(r"^the ", "", s, flags=re.I)
    if "PRC" in s or "People" in s:
        return "PRC"
    return s


def norm_langs(s: str) -> frozenset:
    if s in ("NOT_STATED", ""):
        return frozenset()
    parts = re.split(r",\s*|\s+and\s+", s.replace(", and ", ", "))
    return frozenset(p.strip().lower() for p in parts if p.strip())


def norm_assets(s: str) -> frozenset:
    return frozenset(x.strip() for x in s.split(";") if x.strip())


def load(path, live):
    rows = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("|")
        mon, n, assets, linked, langs = parts[:5]
        rows[(mon, int(n))] = (norm_assets(assets), norm_country(linked), norm_langs(langs))
    return rows


live = load(sys.argv[1], True)
mine = load(sys.argv[2], False)
print(f"live entries: {len(live)} | transcribed entries: {len(mine)}")
missing = sorted(set(live) - set(mine))
extra = sorted(set(mine) - set(live))
if missing:
    print("MISSING from transcription:", missing)
if extra:
    print("EXTRA in transcription:", extra)
bad = 0
for k in sorted(set(live) & set(mine), key=lambda x: (["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"].index(x[0]), x[1])):
    for field, a, b in zip(("assets", "linked_to", "languages"), live[k], mine[k]):
        if a != b:
            bad += 1
            print(f"MISMATCH {k[0]} #{k[1]} {field}: live={sorted(a) if isinstance(a, frozenset) else a!r} | transcribed={sorted(b) if isinstance(b, frozenset) else b!r}")
print(f"field mismatches: {bad}")
