"""One drug and every partner DDInter lists for it, grouped by severity.
No Streamlit code here, so everything can be tested on its own."""
import math

from ml.lookup_predictions import resolve

LEVELS = ("Major", "Moderate", "Minor", "Unknown")
PARTNER_CAP = 100

NOT_SAFE = "Not documented does not mean safe."
OUTSIDE_DRUG = ("This drug sits outside the 8 DDInter class files used here. Only its pairs "
                "with drugs from those files can be listed, so this list is incomplete. "
                + NOT_SAFE)
NO_PARTNERS = ("No partner is documented for this drug in the 8 DDInter files used here. "
               + NOT_SAFE)
LIST_NOTE = ("Every drug listed here is documented with this one in DDInter. A drug that is not "
             "listed has no record in the 8 DDInter files used here. " + NOT_SAFE)


def build_partner_index(sev):
    """{drug id: [(partner id, severity), ...]} from the {frozenset(pair): severity} map."""
    index = {}
    for pair, s in sev.items():
        a, b = tuple(pair)
        index.setdefault(a, []).append((b, s))
        index.setdefault(b, []).append((a, s))
    return index


def drug_page(name, ids, index, covered, names_of):
    """Returns a dict. status is ok or needs_fix. Confirmed DDInter records only."""
    if not name.strip():
        return {"status": "needs_fix", "messages": ["Enter a drug name."]}
    A, note, prob = resolve(name, ids)
    if prob:
        return {"status": "needs_fix", "messages": [prob[1]]}

    seen = {}
    for x in A:
        for partner, s in index.get(x, []):
            if partner not in A:
                seen[partner] = s
    groups = {level: [] for level in LEVELS}
    for partner, s in seen.items():
        groups[s].append(names_of.get(partner, partner))
    for level in LEVELS:
        groups[level].sort(key=lambda n: (n.lower(), n))
    counts = {level: len(groups[level]) for level in LEVELS}
    return {"status": "ok",
            "drug": names_of[sorted(A)[0]],
            "note": note,
            "outside": not (set(A) & set(covered)),
            "total": sum(counts.values()),
            "counts": counts,
            "groups": groups}


def visible(items, text="", cap=PARTNER_CAP):
    """(shown, matching): the first cap names that contain text, and how many match."""
    t = text.strip().lower()
    match = [n for n in items if t in n.lower()] if t else list(items)
    return match[:cap], len(match)


def columns_of(items, n=3):
    """Split a list into n runs of consecutive names, so each column stays A to Z."""
    if not items:
        return [[] for _ in range(n)]
    size = math.ceil(len(items) / n)
    return [items[i * size:(i + 1) * size] for i in range(n)]


def md_escape(text):
    """Stops a drug name from being read as Markdown or HTML."""
    out = []
    for ch in str(text):
        out.append("\\" + ch if ch in "\\`*_{}[]()#+-.!|<>~$&" else ch)
    return "".join(out)