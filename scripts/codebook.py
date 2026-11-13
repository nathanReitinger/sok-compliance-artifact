#!/usr/bin/env python3
"""
The codebook as it was used: every code of the consensus records of the 84 final-corpus papers, for each coded
question of the Question Set (Table 2), with the wordings of both coders' own records merged into it; from the released
CSVs (Python 3, standard library only):

    python3 scripts/codebook.py      # writes data/3_deep_coding/codebook.csv

One code, several wordings: entries that write the same code differently are one code (case and spacing, punctuation,
plurals, misspellings, characters the coding tool stored as HTML codes, the notation of a legal provision, a venue's
abbreviation and its full name, a code with or without its example text; the rules of compute_agreement.py, RULES).
The CCPA and the CPRA stay two codes (the paper counts them together, as CCPA/CPRA). Not listed: a code that a coder
entered but no consensus record kept; noGoodFit (a coder's vote that the paper is not relevant), the coding tool's
marker "other", and answers that name nothing ("", "--", "na", "none", ...), except where the paper's thematic analysis
counts such an answer under a theme (for example "na" under "N/A -- the authors did not specify").

Themes: for the questions with themes (data/4_thematic_analysis/theme_counts.csv) the themes the paper counts the code
under, and for Primary law the law as the paper groups it; from code_to_theme_mapping.csv, or, for a wording the mapping
does not list, from the themes counted for the papers with the code (coding_decisions.csv, themes_counted_in_paper).

One row per question and code, in Question Set order, the most used codes first:
    section, question_key, question        the question (Table 2)
    code                                   a venue: its abbreviation in the paper (Table 9, as in the summary table); a
                                           legal provision: one notation (Art. 13(1)(c) GDPR, Recital 32 GDPR,
                                           § 1798.140(o) CCPA, 16 CFR § 312.2); otherwise
                                           the code in its most frequent wording (with its capitals where a coder wrote
                                           it so, e.g. GDPR for gdpr; not for yes/no answers); a wording with a bracket
                                           left open or closed twice is shown with the bracket fixed (as entered: under
                                           also_entered_as)
    also_entered_as                        its other wordings, most frequent first (JSON list; empty if none)
    papers_consensus                       final papers whose consensus record has the code
    papers_coders                          final papers where at least one of the two coders entered it
    themes                                 the themes it is counted under (JSON list; empty for questions without themes)
    consensus_papers                       the final papers whose consensus record has the code (ids, "; ")
"""
from __future__ import annotations

import csv
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compute_agreement as cag  # noqa: E402  (the merging rules)
import soktable  # noqa: E402  (the venues' names and abbreviations of the paper's Table 9)

ROOT = Path(__file__).resolve().parents[1]
NOT_CODES = {"nogoodfit", "other"}
GROUPED_LAWS = "main_regulations_list"            # its "themes": the laws as the paper groups them (CCPA/CPRA, ...)
FIELDS = ["section", "question_key", "question", "code", "also_entered_as", "papers_consensus", "papers_coders", "themes",
          "consensus_papers"]


LAW_NAMES = {"gdpr": "GDPR", "epd": "ePrivacy Directive", "ccpa": "CCPA", "coppa": "COPPA", "dpd": "Data Protection Directive",
             "uwg": "UWG", "e-commerce directive": "e-Commerce Directive", "swiss federal ordinance": "Swiss Federal Ordinance"}
PROVISION = re.compile(r"(article|recital|section) ([\d.]+)(?: ([()a-z0-9-]+))? \(([^()]+)\)")


def pretty(label):
    """A legal provision in one notation: 'article 13 (1)(c) (gdpr)' -> 'Art. 13(1)(c) GDPR', 'recital 32 (gdpr)' ->
    'Recital 32 GDPR', 'section 1798.140 (o) (ccpa)' -> '§ 1798.140(o) CCPA', 'section 312.2 (16 cfr)' ->
    '16 CFR § 312.2'. Anything else is returned unchanged."""
    if label == "article 29 (gdpr, working party)":
        return "Article 29 Working Party"
    m = PROVISION.fullmatch(label)
    if not m:
        return label
    kind, num, laws = m.group(1), m.group(2) + (m.group(3) or ""), [x.strip() for x in m.group(4).split(",")]
    cfr = [x for x in laws if re.fullmatch(r"\d+ cfr", x)]
    if cfr:
        return f"{cfr[0].split()[0]} CFR § {num}"
    if laws == ["swiss federal ordinance"]:
        return f"Swiss Federal Ordinance {num}"
    law = " / ".join(LAW_NAMES.get(x, x) for x in laws)
    return f"{'Art.' if kind == 'article' else 'Recital' if kind == 'recital' else '§'} {num} {law}"


def top_level_split(raw):
    """The parts of an entry between semicolons that are not inside brackets."""
    parts, cur, depth = [], "", 0
    for ch in raw:
        depth += (ch == "(") - (ch == ")")
        if ch == ";" and depth <= 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    return [x.strip() for x in parts + [cur] if x.strip()]


def balanced(w):
    """The wording with its brackets fixed: an unmatched ')' dropped, an unmatched '(' at either end dropped, any
    other one closed at the end."""
    out, depth = [], 0
    for ch in w:
        if ch == ")" and depth == 0:
            continue
        depth += (ch == "(") - (ch == ")")
        out.append(ch)
    s = "".join(out).strip()
    while depth and (s.endswith("(") or s.startswith("(")):
        s = (s[:-1] if s.endswith("(") else s[1:]).strip()
        depth -= 1
    return s + ")" * max(0, s.count("(") - s.count(")"))


def paper_order(pid):
    """S1, S2, ..., C59, C308, ...: seed papers first, then by number."""
    return (pid[:1] != "S", int(re.sub(r"\D", "", pid) or 0), pid)


def shown(raw):
    """An entry as it is shown: HTML codes decoded, spaces collapsed."""
    return " ".join(html.unescape(raw).split())


NO_CODE = {}          # question -> final papers whose consensus has no code (filled by build)


def build(root=None):
    cag.ROOT = Path(root) if root else ROOT
    papers = {r["paper_id"]: r for r in cag.read("data/3_deep_coding/coded_papers.csv")}
    final = {p for p, r in papers.items() if r["coding_status"].startswith("final")}
    qs = cag.read("data/3_deep_coding/question_set.csv")
    dec = [r for r in cag.read("data/3_deep_coding/coding_decisions.csv") if r["paper_id"] in final]
    mapping = cag.themes_of_codes()                # (question, code as the thematic analysis wrote it) -> themes
    reported = defaultdict(set)                    # question -> the themes the paper reports
    for t in cag.read("data/4_thematic_analysis/theme_counts.csv"):
        reported[t["question_key"]].add(t["theme (a.py)"])
    out = []
    for q in qs:
        k = q["question_key"]
        if k in cag.EXCLUDED_QUESTIONS or not q.get("coded", "yes").startswith("yes"):
            continue
        rows = [r for r in dec if r["question_key"] == k]
        canon = {}
        _units, _listed, merged_as = cag.collapse(
            k, q["question (Table 2)"], [(r["paper_id"], r["coder_1_code"], r["coder_2_code"]) for r in rows]
            + [(r["paper_id"], r["consensus_code"], "") for r in rows], mapping, canon_out=canon)

        def keys_of(raw):
            if k == "legal_pincites" and not any(PROVISION.fullmatch(x) for x in canon[raw][0]):
                parts = top_level_split(raw)       # 'Article 6; ICANN ...': a provision and another code in one entry
                keys = [cag.canon_entry(k, x)[0] for x in parts]
                if len(parts) > 1 and any(PROVISION.fullmatch(y) for ks in keys for y in ks):
                    return [y for ks in keys for y in ks]
            ks, _texts, rules = canon[raw]
            if "ccpa" in rules:                    # the CPRA is a code of its own (it amends the CCPA)
                return ["law:" + shown(raw).casefold()]
            if not ks:                             # names nothing; may be a code of the thematic analysis (below)
                n = shown(raw).casefold()
                return ["none:" + n] if n else []
            return list(ks)
        by_cons, by_coders, words = defaultdict(set), defaultdict(set), defaultdict(Counter)
        cons_keys = defaultdict(set)
        for r in rows:
            for raw in cag.answer_items(r["consensus_code"]):
                for x in keys_of(raw):
                    by_cons[x].add(r["paper_id"])
                    cons_keys[r["paper_id"]].add(x)
            for a in (r["coder_1_code"], r["coder_2_code"]):
                for raw in cag.answer_items(a):
                    for x in keys_of(raw):
                        by_coders[x].add(r["paper_id"])
            for a in (r["coder_1_code"], r["coder_2_code"], r["consensus_code"]):
                for raw in cag.answer_items(a):
                    ks = keys_of(raw)
                    if len(ks) == 1:               # an entry with several codes is not a wording of any one of them
                        words[ks[0]][shown(raw)] += 1
        found = [x for x in set(by_cons) | set(by_coders)
                 if not words[x] or max(words[x], key=words[x].get).casefold() not in NOT_CODES]
        # themes: from the mapping by any wording; else from the themes counted for the papers with the code
        themed = k in reported or k == GROUPED_LAWS
        counted = {r["paper_id"]: {t for t in r["themes_counted_in_paper"].split(" | ") if t} for r in rows}
        th = {}
        for x in found:
            got = set()
            for w in words[x]:
                got |= mapping.get((k, " ".join(w.lower().split())), set())
            th[x] = got
        for x in found:
            if th[x] or not by_cons[x]:
                continue
            cands = []
            for p in by_cons[x]:
                others = set().union(*(th.get(y, set()) for y in cons_keys[p] if y != x))
                cands.append((counted[p] - others) or counted[p])
            th[x] = set.intersection(*cands) if cands else set()
        for x in found:
            th[x] = (th[x] & reported[k]) if k in reported else th[x] if themed else set()
        found = [x for x in found if not x.startswith("none:") or th[x]]     # a placeholder only where it is counted
        found = [x for x in found if by_cons[x]]   # only the codes of the consensus records (not one coder's alone)
        kept = set(found)
        NO_CODE[k] = sum(1 for r in rows if not (cons_keys[r["paper_id"]] & kept))
        yes_no = "Yes" in q.get("values", "")

        def label_of(x):
            c = words[x]
            if k == "conference_list":             # a venue: its abbreviation in the paper
                names = {soktable.VENUE.get(w.lower()) for w in c} - {None}
                if len(names) == 1 and soktable.VENUE_SHORT.get(next(iter(names))):
                    return soktable.VENUE_SHORT[next(iter(names))]
            if k == "legal_pincites" and (PROVISION.fullmatch(x) or x == "article 29 (gdpr, working party)"):
                return pretty(x)                   # a provision: always in one notation
            if not c:                              # only ever inside an entry with several codes: its merged form
                return pretty(merged_as.get(x, x))
            best = sorted(c, key=lambda w: (-c[w], w != w.lower() if yes_no else w == w.lower(), len(w), w))[0]
            if not yes_no:                         # its capitals where a coder wrote it so (gdpr -> GDPR)
                caps = [w for w in c if w.casefold() == best.casefold() and w != w.lower()]
                if caps:
                    best = sorted(caps, key=lambda w: (-c[w], w))[0]
            fixed = [cag.canon_entry(k, w)[1][0] for w in c if "typo" in cag.canon_entry(k, w)[2] and cag.canon_entry(k, w)[1]]
            if fixed and all("typo" in cag.canon_entry(k, w)[2] for w in c):   # only misspelled wordings: as corrected
                best = fixed[0][:1].upper() + fixed[0][1:] if best[:1].isupper() else fixed[0]
            if best.count("(") != best.count(")"):    # a bracket left open or closed twice: a wording that is right,
                good = [w for w in c if w.count("(") == w.count(")")]     # else the same with the bracket fixed
                best = sorted(good, key=lambda w: (-c[w], len(w), w))[0] if good else balanced(best)
            return best
        for x in sorted(found, key=lambda x: (-len(by_cons[x]), -len(by_coders[x]), label_of(x).casefold())):
            label = label_of(x)
            other = sorted((w for w in words[x] if w != label), key=lambda w: (-words[x][w], w.casefold(), w))
            out.append(dict(section=q["section"], question_key=k, question=q["question (Table 2)"], code=label,
                            also_entered_as=json.dumps(other, ensure_ascii=False) if other else "",
                            papers_consensus=len(by_cons[x]), papers_coders=len(by_coders[x]),
                            themes=json.dumps(sorted(th[x]), ensure_ascii=False) if th[x] else "",
                            consensus_papers="; ".join(sorted(by_cons[x], key=paper_order))))
    return out


def main(root=None, quiet=False):
    rows = build(root)
    with open(cag.ROOT / "data/3_deep_coding/codebook.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    if not quiet:
        per = Counter(r["question_key"] for r in rows)
        print(f"codebook: {len(rows)} codes for {len(per)} questions (final corpus); written: data/3_deep_coding/codebook.csv")
    return rows


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
