#!/usr/bin/env python3
"""
Pre-resolution inter-rater agreement (IRR) of the deep coding: the two coders' answers BEFORE disagreements were
resolved in negotiation, computed from the released CSVs (Python 3, standard library only):

    python3 scripts/compute_agreement.py      # prints a summary and rewrites the three irr_pre_resolution_*.csv files

One statistic is reported: Krippendorff's alpha with the MASI set distance (Passonneau 2006).
  * Coders often entered several codes for one question (a list), and two coders can match on one code but not on
    another. MASI gives partial credit for such overlaps (identical lists: distance 0; one list contained in the
    other: 1 - 2/3 * Jaccard; overlapping lists: 1 - 1/3 * Jaccard; no overlap: 1). For a question with a single
    answer (e.g., year, yes/no) MASI is the usual nominal distance, so the coefficient is the ordinary nominal alpha.
  * Krippendorff's alpha does not assume the same two coders for every paper (the coder pairs varied) and is 1 for
    perfect agreement and 0 for agreement at chance level.
  * Answers that say the same thing count as the same answer: case and spacing, punctuation, plurals, misspellings,
    placeholders, the notation of a legal provision, a venue's abbreviation and full name, a code with or without its
    example text, and a few rewordings (see RULES below). Every entry that was merged with a differently written entry
    is listed in irr_pre_resolution_collapsed_answers.csv and on the visualizer's IRR tab.
  * A coder who voted a paper not relevant entered 'noGoodFit' in place of codes for most or all questions
    (coded_papers.csv, coder_relevance_votes). That record is a relevance vote, not a coding of the paper, so for the coded questions such
    a paper has only one coder's answers and is not compared: Krippendorff's alpha leaves out units with fewer than two
    values. The relevance votes themselves are compared in the 'include' row. Each coder's latest record is used.
  * Each per-question value is ONE alpha computed over all compared papers at once (each paper is one unit coded by
    two coders); it is not an average of per-paper values.

Scope: the final-corpus papers that both coders coded (11 of the 84 final papers had a not-relevant vote by one coder
and are left out) and the 21 coded questions (a blank answer is compared as 'nothing named'). Not included: the paper's
primary-conclusion quote (recorded for reference, not coded).
Outputs: per question; all questions pooled (each question's chance disagreement computed from its own answers); the
two deep coders' relevance ("include") votes on every paper they both voted on; the list of merged answers; and each
compared paper's two answers per question as they were compared (after the merging; a list of several answers is a
JSON array, an answer that names nothing is "(nothing named)").
"""
from __future__ import annotations

import csv
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMPTY = {"", "--", "na", "n/a", "none", "none listed", "nothing specific mentioned", "not mentioned"}
EXCLUDED_QUESTIONS = {"papers_main_conclusion_is": "free-text quotation of the paper's conclusion (not negotiated, not analyzed)"}


# ---------------------------------------------------------------- statistics
def masi(a, b):
    """MASI distance between two answer sets."""
    a, b = set(a), set(b)
    if a == b:
        return 0.0
    inter, union = len(a & b), len(a | b)
    m = 2 / 3 if (a <= b or b <= a) else (1 / 3 if inter else 0.0)
    return 1 - (inter / union) * m


def kripp_alpha(units, delta=masi):
    """Krippendorff's alpha. units: list of lists of values (one list per unit; missing values left out)."""
    o = Counter()
    for u in units:
        if len(u) < 2:
            continue
        m, cnt = len(u), Counter(u)
        for c in cnt:
            for k in cnt:
                pairs = cnt[c] * (cnt[k] - (1 if c == k else 0))
                if pairs:
                    o[(c, k)] += pairs / (m - 1)
    nc = Counter()
    for (c, _k), w in o.items():
        nc[c] += w
    n = sum(nc.values())
    if n <= 1:
        return None
    do = sum(w * delta(c, k) for (c, k), w in o.items())
    cats = list(nc)
    de = sum(nc[c] * nc[k] * delta(c, k) for c in cats for k in cats)
    if de == 0:
        return None                       # no variation at all: alpha is undefined
    return 1 - (n - 1) * do / de


def expected_disagreement(values, delta=masi):
    """D_e of one variable from all its pairable values."""
    nc = Counter(values)
    n = sum(nc.values())
    if n <= 1:
        return 0.0
    cats = list(nc)
    return sum(nc[c] * nc[k] * delta(c, k) for c in cats for k in cats) / (n * (n - 1))


def r3(x):
    return "" if x is None else f"{x:.3f}"


# ---------------------------------------------------------------- input helpers
def read(rel):
    with open(ROOT / rel, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def answer_items(v):
    """The entries of one answer, as entered (spaces collapsed): a list in the coding tool, or one text."""
    s = (v or "").strip()
    items = None
    if s.startswith("["):
        try:
            items = [str(x) for x in json.loads(s)]
        except ValueError:
            items = None
    if items is None:
        items = [s]
    return [" ".join(x.split()) for x in items if x.strip()]


def norm_set(v):
    """Light normalization only (lower case, spaces, list order, placeholders): used to check the release's
    per-row 'agreement' column, which was computed this way."""
    return frozenset(i for i in (x.lower() for x in answer_items(v)) if i not in EMPTY)


# ---------------------------------------------------------------- when two answers count as the same answer
NM_CODE = "not mentioned; authors themselves but on a high level using terms like purpose, consent without further clarifications"
RULES = {   # rule -> what it means (also shown on the visualizer's IRR tab)
    "case": "upper/lower case and extra spaces are ignored (the order of a list is ignored as well)",
    "placeholder": "a placeholder ('--', 'na', 'n/a', 'none', 'none listed', 'not mentioned', 'nothing specific "
                   "mentioned'; for 'Pincite used' also 'no') means that nothing was named, like a blank answer",
    "encoding": "a character the coding tool stored as an HTML code (e.g., '&lt;' for '<')",
    "punctuation": "the same words with different punctuation, quotation marks, brackets or spacing",
    "plural": "the same words in singular and plural",
    "example": "the same code with a different example or detail in parentheses, or none (e.g., 'lower bound' and "
               "'lower bound (e.g., not all code paths tested)'); not applied to venues, laws, years or pincites, nor "
               "when the paper's thematic analysis counts the variants under different themes (the 'presence of "
               "something (...)' codes)",
    "typo": "the same answer with a misspelling (e.g., 'GPDR', 'GPPR', 'GDP' for GDPR; 'EDP' for the ePrivacy Directive; "
            "'artile' for article; 'anonymous are attempted anonymity' for 'anonymous or attempted anonymity'; 'postal mal' "
            "for 'postal mail'; 'cryptograpic' for 'cryptographic'; CCPA '178.140' for '1798.140')",
    "pincite": "the same legal provision in another notation (e.g., '13.1(c) (GDPR)', 'GDPR 13 1.c' and 'Article "
               "13(1)(c)' are article 13 (1)(c) (gdpr); 'article (13) (GDPR)' is article 13 (gdpr)); an article or recital "
               "cited without a law is read as GDPR, a "
               "section 1798.x or 999.x as CCPA; a remark next to the provision is ignored (e.g., 'Article 20 (right to "
               "data portability)' is article 20)",
    "split": "several provisions typed into one entry are read as separate entries (e.g., 'Recital 26; Recital 32'; "
             "'Article 15-17' is articles 15, 16 and 17)",
    "epd53": "'Article 5(3)' cited without a law, or as GDPR (which has no Article 5(3)), is Article 5(3) of the "
             "ePrivacy Directive (consent to cookies)",
    "wp29": "the Article 29 Working Party (also written 'working group'), however the entry is worded",
    "name": "the same venue written as an abbreviation or in full (e.g., PoPETs and Proceedings on Privacy Enhancing "
            "Technologies; Oakland and IEEE Symposium on Security and Privacy)",
    "ccpa": "the CPRA amends the CCPA; the paper counts the two together (CCPA/CPRA)",
    "meaning": "the same answer in other words: a shortened code ('dataset' for 'dataset issues'); two codes the "
               "coders settled as the same in negotiation (paper C5623: 'IRB not human subjects research' and 'ethics "
               "approval, IRB not human subjects research'); for 'Resources used to define law', naming nothing and "
               "'not mentioned; authors themselves ...' (both say that no source was named)",
}
NONE_WORDS = {"legal_pincites": {"no"}}               # answers that mean 'none' for that question
BLANK_MEANS = {"legal_definition_of_law": NM_CODE}    # for this question, naming nothing is the code 'not mentioned; ...'
NAMED = {"conference_list", "main_regulations_list", "years_list", "legal_pincites"}   # names, not codes: no 'example' rule
CURATED = {     # (question_key, entry in lower case) -> (treated as, rule)
    ("conference_list", "pets"): ("popets", "name"),
    ("conference_list", "privacy enhancing technologies symposium"): ("popets", "name"),
    ("conference_list", "proceedings on privacy enhancing technologies"): ("popets", "name"),
    ("conference_list", "workshop on privacy in the electronic society"): ("wpes", "name"),
    ("conference_list", "proceedings of the 21st workshop on privacy in the electronic society"): ("wpes", "name"),
    ("conference_list", "oakland"): ("ieee symposium on security and privacy", "name"),
    ("conference_list", "ieee s&p"): ("ieee symposium on security and privacy", "name"),
    ("conference_list", "internet policy review"): ("ipr", "name"),
    ("conference_list", "international data privacy law"): ("idpl", "name"),
    ("main_regulations_list", "cpra"): ("ccpa", "ccpa"),
    ("legal_pincites", "161.116"): ("section 161.116 swiss federal ordinance", "pincite"),   # its number, without the name
    ("technical_type_of_study", "cryptograpic proofs"): ("cryptographic proofs", "typo"),
    ("technical_tools_used", "cryptograpic proofs"): ("cryptographic proofs", "typo"),
    ("technical_tools_used", "postal mal"): ("postal mail", "typo"),
    ("main_regulations_list", "general data protection regulation"): ("gdpr", "name"),
    ("legal_definition_of_law", "not really mentioned"): (NM_CODE, "meaning"),
    ("technical_limitations_were", "dataset"): ("dataset issues", "meaning"),
    ("ethics_methods_were", "irb not human subjects research"): ("ethics approval, irb not human subjects research", "meaning"),
    ("ethics_methods_were", "anonymous are attempted anonymity when referring to targets"):
        ("anonymous or attempted anonymity when referring to targets", "typo"),
}
_LAW = [  # (name used in the label, pattern, the pattern is a misspelling)
    ("gdpr", r"\b(?:gdpr|general data protection regulation)\b", False),
    ("gdpr", r"\b(?:gpdr|gppr|gdp)\b", True),
    ("epd", r"\bepd\b|\be-?\s?privacy directive\b|\beprivacy\b|directive on (?:the )?privacy and electronic "
            r"communications(?: directive)?|\b2002/58(?:/ec)?\b", False),
    ("epd", r"\bedp\b", True),
    ("ccpa", r"\b(?:ccpa|cpra|california consumer privacy act)\b|\b(?:11\s+)?ca\s+adc\b", False),
    ("coppa", r"\bcoppa\b", False),
    ("e-commerce directive", r"\be-?\s?commerce directive\b", False),
    ("uwg", r"\buwg\b|act against unfair competition", False),
    ("dpd", r"\bdpd\b|\b95/46(?:/ec)?\b", False),
    ("swiss federal ordinance", r"swiss federal ordinance", False),
]


def _provisions(t, kind_ctx):
    """One provision in any notation ('article 13 (1)(c)', '13.1(c)', '§999.308 (c)(2)', '6.1b-f', 'article 15-17')
    -> [(kind, main number, [sub-parts])]; [] if the text is not a provision."""
    t = t.strip(" ,;.()")
    kind = None
    m = re.match(r"(article|recital|section|§)\s*", t)
    if m:
        kind = "section" if m.group(1) == "§" else m.group(1)
        t = re.sub(r"^§\s*", "", t[m.end():])
    kind = kind or kind_ctx
    m = re.match(r"(\d+(?:\.\d+)*)\.?", t)
    if not m:
        return []
    num, rest = m.group(1), t[m.end():]
    if kind == "section" or re.match(r"(?:1798|999)\.", num):
        kind, main, subs = "section", num, []
    else:
        kind = kind or "article"
        main, *subs = num.split(".")
    rng = re.fullmatch(r"\s*-\s*(\d+)\s*", rest)
    if rng and not subs and kind in ("article", "recital"):
        a, b = int(main), int(rng.group(1))
        return [(kind, str(i), []) for i in range(a, b + 1)] if a < b <= a + 20 else []
    if re.sub(r"\d+|\b[a-z]\b|[-().,\s§]", "", rest):
        return []                                     # words left over: not a provision
    for tok in re.findall(r"\d+|\b[a-z]\b|-", rest):
        if tok == "-":
            if not subs or subs[-1] == "-":
                return []
            subs.append("-")
        elif subs and subs[-1] == "-":
            subs[-2:] = [f"{subs[-2]}-{tok}"]
        else:
            subs.append(tok)
    if subs and subs[-1] == "-":
        return []
    return [(kind, main, subs)]


def _fmt(kind, main, subs, laws):
    s = f"{kind} {main}"
    if subs:
        s += " " + "".join("({})-({})".format(*x.split("-")) if "-" in x else f"({x})" for x in subs)
    return f"{s} ({', '.join(sorted(laws))})"


def canon_pincite(v):
    """One pincite entry (lower case) -> ([canonical provision labels], rules); ([], set()) if it is not a provision."""
    rules = set()
    t = v.replace("–", "-").replace("—", "-")
    t2 = re.sub(r"\bartile\b|\bartcile\b", "article", t)
    if t2 != t:
        rules.add("typo")
    t = t2
    if re.search(r"working\s+(?:party|group)|\bwp\s?29\b", t) and "29" in t:
        return ["article 29 (gdpr, working party)"], rules | {"wp29"}
    laws = set()
    for name, pat, typo in _LAW:
        if re.search(pat, t):
            laws.add(name)
            if typo:
                rules.add("typo")
            t = re.sub(pat, " ", t)
    if "ccpa" in laws:                                                 # the CCPA's sections are 1798.100 to 1798.199
        t2 = re.sub(r"(?<![\d.])178\.(1\d\d)\b", r"1798.\1", t)
        if t2 != t:
            rules.add("typo")
        t = t2
    t = re.sub(r"\btitle\s+(\d+)\s+(\d[\d.]*)\s*\(\s*c\.?\s?f\.?\s?r\.?\s*\)", r"\1 cfr \2", t)   # 'title 45 164.514 (cfr)'
    cfr = re.search(r"\b(\d+)\s*c\.?\s?f\.?\s?r\.?", t)
    if cfr:
        laws.add(f"{cfr.group(1)} cfr")
        t = t[:cfr.start()] + " section " + t[cfr.end():]
    t = re.sub(r"\([^()\d]*[a-z]{2}[^()\d]*\)", " ", t)             # a remark in parentheses (no numbers)
    t = re.sub(r"\(\s*\)", " ", t)
    t = re.sub(r"\b(article|recital|section)s?\s*\(\s*(\d+)\s*\)", r"\1 \2", t)   # 'article (13)' is article 13
    t = re.sub(r"\barticles\b|\bart\b\.?", "article ", t)
    t = re.sub(r"\brecitals\b|\brec\b\.?", "recital ", t)
    t = re.sub(r"\bsec(?:tion)?s?\b\.?", "section ", t)
    t = re.sub(r"(\d)\s*[a-z]{3,}(?:\s+[a-z]+)*\s*$", r"\1", t)     # words after the number (a remark)
    t = " ".join(t.split())
    if not re.search(r"\d", t):
        return [], set()
    parts = [x for x in re.split(r";|,|\band\b", t) if x.strip(" .()")]
    found, kind_ctx = [], None
    for part in parts:
        ps = _provisions(part, kind_ctx)
        if not ps:
            found = _provisions(t, None) if len(parts) > 1 else []
            break
        found += ps
        kind_ctx = ps[-1][0]
    if not found:
        return [], set()
    labels = []
    for kind, main, subs in found:
        ls = set(laws) or {"ccpa" if kind == "section" else "gdpr"}
        if kind == "section" and not laws and not re.match(r"(?:1798|999)\.", main):
            return [], set()
        if ls == {"gdpr"} and main.isdigit() and int(main) > (173 if kind == "recital" else 99):
            return [], set()                          # GDPR has 99 articles and 173 recitals
        if kind == "article" and main == "5" and subs[:1] == ["3"] and ls <= {"gdpr"}:
            ls = {"epd"}
            rules.add("epd53")
        labels.append(_fmt(kind, main, subs, ls))
    labels = list(dict.fromkeys(labels))
    if len(labels) > 1:
        rules.add("split")
    return labels, rules | {"pincite"}


def _squash(v):
    return re.sub(r"[^a-z0-9]", "", v)


def _plural(v):
    return re.sub(r"(?<=[a-z])s\b", "", v)


_EG = re.compile(r"\s*\((?:e\.?\s?g\.?|i\.?\s?e\.?)")


def _strip_example(v):
    """Drop '(e.g. ...)' / '(i.e. ...)' groups, nested parentheses included, and a final '(...)'."""
    h = v
    while True:
        m = _EG.search(h)
        if not m:
            break
        depth, end = 0, len(h)                 # an unclosed group runs to the end of the entry
        for i in range(h.index("(", m.start()), len(h)):
            depth += {"(": 1, ")": -1}.get(h[i], 0)
            if depth == 0:
                end = i + 1
                break
        h = h[:m.start()] + h[end:]
    h = re.sub(r"\s*\([^()]*\)\s*$", "", h).strip(" ,;:-()")
    return h if h and h not in EMPTY else v


def canon_entry(q, raw, example=True):
    """One entry as entered -> (comparison keys, display texts, rules applied). No keys: the entry names nothing."""
    rules = set()
    low = raw.lower()
    if low != raw:
        rules.add("case")
    t = html.unescape(low)
    if t != low:
        rules.add("encoding")
    if t in EMPTY or t in NONE_WORDS.get(q, ()):
        return [], [], rules | {"placeholder"}
    if (q, t) in CURATED:
        t, r = CURATED[(q, t)]
        rules.add(r)
    if q == "legal_pincites" and t != "nogoodfit":
        labels, prules = canon_pincite(t)
        if labels:
            return labels, labels, rules | prules
        return [t], [t], rules
    if q not in NAMED and example:
        h = _strip_example(t)
        if h != t:
            rules.add("example")
            t = h
            if (q, t) in CURATED:
                t, r = CURATED[(q, t)]
                rules.add(r)
    return [_squash(_plural(t))], [t], rules


def themes_of_codes():
    """(question_key, code) -> themes, from the paper's thematic analysis (data/4_thematic_analysis)."""
    out = defaultdict(set)
    path = ROOT / "data/4_thematic_analysis/code_to_theme_mapping.csv"
    if path.exists():
        for r in read("data/4_thematic_analysis/code_to_theme_mapping.csv"):
            code = html.unescape(" ".join(r["code_as_entered (after a.py normalization)"].lower().split()))
            out[(r["question_key"], code)].add(r["theme (a.py)"])
    return out


def collapse(q, qtext, rows, themes=None, canon_out=None):
    """rows: [(paper, answer of coder 1, answer of coder 2)] -> ([(paper, keys 1, keys 2)], merged-answer rows, the text
    each merged answer is shown as). canon_out (a dict), if given, receives entry as entered -> (keys, texts, rules)."""
    times, canon = Counter(), {}
    for _pid, a, b in rows:
        for raw in answer_items(a) + answer_items(b):
            times[raw] += 1
            canon.setdefault(raw, canon_entry(q, raw))
    if themes:                         # no 'example' merge across variants the paper counts under different themes
        by_key = defaultdict(list)
        for raw, (keys, _t, rules) in canon.items():
            if len(keys) == 1:
                by_key[keys[0]].append(raw)
        for k, raws in by_key.items():
            ts = {frozenset(themes[(q, html.unescape(r.lower()))]) for r in raws if themes.get((q, html.unescape(r.lower())))}
            if len(ts) > 1 and any("example" in canon[r][2] for r in raws):
                for r in raws:
                    canon[r] = canon_entry(q, r, example=False)
    disp, members = defaultdict(Counter), defaultdict(set)
    for raw, n in times.items():
        keys, texts, _r = canon[raw]
        for k, t in zip(keys, texts):
            disp[k][t] += n
            if len(keys) == 1:
                members[k].add(raw)
    label = {k: sorted(c, key=lambda t: (-c[t], len(t), t))[0] for k, c in disp.items()}
    blank = BLANK_MEANS.get(q)
    bkey = _squash(_plural(blank)) if blank else None
    if blank:
        label.setdefault(bkey, blank)

    def keyset_raw(ans):
        ks = set()
        for raw in answer_items(ans):
            ks.update(canon[raw][0])
        return ks

    def keyset(ans):
        return frozenset(keyset_raw(ans) or ([bkey] if blank else []))

    units = [(pid, keyset(a), keyset(b)) for pid, a, b in rows]
    out = []
    shown = dict(label)                        # the text each merged answer is shown as (one per key)
    if canon_out is not None:
        canon_out.update(canon)

    def add(treated, raw, n, rules):
        out.append(dict(question_key=q, question=qtext, treated_as=treated, answer_as_entered=raw, times_entered=n,
                        rule="; ".join(r for r in RULES if r in rules)))

    shared = defaultdict(set)                  # key -> every entry that yields it, including entries split in several
    for raw in times:
        for k in canon[raw][0]:
            shared[k].add(raw)
    for k in sorted(members, key=lambda k: label[k]):
        if len(shared[k]) < 2:                 # an entry no other entry was merged with counts as written
            continue
        for raw in sorted(members[k], key=lambda r: (-times[r], r)):
            rules = set(canon[raw][2])
            t = canon[raw][1][0]
            if t != label[k]:
                rules.add("punctuation" if _squash(t) == _squash(label[k]) else "plural")
            add(label[k], raw, times[raw], rules if raw != label[k] else set())
    for raw in sorted(times):
        keys, _t, rules = canon[raw]
        if len(keys) > 1:
            add(" + ".join(label[k] for k in keys), raw, times[raw], rules)
        elif not keys:
            add("(nothing named)", raw, times[raw], rules)
    if blank:                                  # an answer that names nothing at all counts as the code 'not mentioned; ...'
        nb = sum((not keyset_raw(a)) + (not keyset_raw(b)) for _pid, a, b in rows)
        if nb:
            add(blank, "(an answer that names nothing: blank, or only placeholders)", nb, {"meaning"})
    return units, out, shown


# ---------------------------------------------------------------- deep coding
def coding():
    papers = {r["paper_id"]: r for r in read("data/3_deep_coding/coded_papers.csv")}
    qs = read("data/3_deep_coding/question_set.csv")
    qinfo = {q["question_key"]: q for q in qs}
    final = {p for p, r in papers.items() if r["coding_status"].startswith("final")}
    # a not-relevant vote (noGoodFit in place of codes) is not a coding of the paper: those papers have one coder's
    # answers to the coded questions and are not compared
    one_coder = {p for p in final if "not relevant" in (papers[p]["coder_relevance_votes"] or "")}
    compared = final - one_coder
    dec = [r for r in read("data/3_deep_coding/coding_decisions.csv") if r["paper_id"] in compared]
    rows_q = defaultdict(list)          # q -> [(pid, answer 1, answer 2)] as entered
    who = {}                            # (pid, q) -> (coder 1, coder 2)
    mismatch = 0
    for r in dec:
        q = r["question_key"]
        coded = q in qinfo and qinfo[q].get("coded", "yes").startswith("yes")
        if q in EXCLUDED_QUESTIONS or not coded or r["agreement"] not in ("agree", "disagree"):
            continue
        rows_q[q].append((r["paper_id"], r["coder_1_code"], r["coder_2_code"]))
        who[(r["paper_id"], q)] = (r["coder_1"], r["coder_2"])
        if (norm_set(r["coder_1_code"]) == norm_set(r["coder_2_code"])) != (r["agreement"] == "agree"):
            mismatch += 1
    per_q, shown_q, collapsed, now_same, themes = {}, {}, [], 0, themes_of_codes()
    for q, rows in rows_q.items():
        per_q[q], listed, shown_q[q] = collapse(q, qinfo[q]["question (Table 2)"], rows, themes)
        collapsed += listed
        now_same += sum(1 for (_p, a, b), (_p2, ka, kb) in zip(rows, per_q[q]) if norm_set(a) != norm_set(b) and ka == kb)
    qrows, de_q, tot_do, tot_de = [], {}, 0.0, 0.0
    for q in [x["question_key"] for x in qs]:
        if q in EXCLUDED_QUESTIONS or not qinfo[q].get("coded", "yes").startswith("yes"):
            continue                      # not coded (the conclusion quote): not part of any statistic
        us = per_q.get(q, [])
        is_list = any(len(a) > 1 or len(b) > 1 for _, a, b in us)
        kind = "yes-no" if "Yes" in qinfo[q]["values"] else ("free text, list" if is_list else "free text, one value")
        de_q[q] = expected_disagreement([a for _, a, _b in us] + [b for _, _a, b in us])
        tot_do += sum(masi(a, b) for _, a, b in us)
        tot_de += len(us) * de_q[q]
        qrows.append(dict(question_key=q, section=qinfo[q]["section"], question=qinfo[q]["question (Table 2)"], answer_type=kind,
                          n_papers_compared=len(us), krippendorff_alpha=r3(kripp_alpha([[a, b] for _, a, b in us]))))
    n_used = sum(1 for r in qrows if r["krippendorff_alpha"] != "")
    compared_rows = []                  # each compared paper's two answers, as compared (after the merging)

    def as_text(keys, lab):
        names = sorted({lab[k] for k in keys}, key=lambda t: (t.casefold(), t))
        return "(nothing named)" if not names else names[0] if len(names) == 1 else json.dumps(names, ensure_ascii=False)

    def pid_order(pid):
        return re.sub(r"\d+", "", pid), int(re.sub(r"\D", "", pid) or 0)
    for r in qrows:
        q = r["question_key"]
        for pid, ka, kb in sorted(per_q.get(q, []), key=lambda u: pid_order(u[0])):
            c1, c2 = who[(pid, q)]
            compared_rows.append(dict(question_key=q, question=r["question"], paper_id=pid, coder_1=c1,
                                      coder_1_answer=as_text(ka, shown_q[q]), coder_2=c2,
                                      coder_2_answer=as_text(kb, shown_q[q])))
    overall = dict(question_key="ALL", section="", question=f"all {n_used} compared questions, pooled", answer_type="",
                   n_papers_compared=len({pid for v in per_q.values() for pid, _a, _b in v}),
                   krippendorff_alpha=r3(1 - tot_do / tot_de if tot_de else None))
    inc = []
    for _p, r in papers.items():
        v = {}
        for part in (r["coder_relevance_votes"] or "").split("; "):
            if ": " in part:
                who, x = part.split(": ", 1)
                v[who.strip()] = frozenset(["relevant" if x.startswith("relevant") else "not relevant"])
        if len(v) == 2:
            inc.append(list(v.values()))
    include = dict(question_key="include", section="Relevance", question="Include (each deep coder's relevance vote)", answer_type="yes-no",
                   n_papers_compared=len(inc), krippendorff_alpha=r3(kripp_alpha(inc)))
    return qrows + [overall, include], mismatch, collapsed, now_same, len(compared), len(one_coder), compared_rows


def write(rel, rows, fields=None):
    with open(ROOT / rel, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main(root=None, quiet=False):
    global ROOT
    if root:
        ROOT = Path(root)
    q, mismatch, collapsed, now_same, n_compared, n_one, compared = coding()
    write("data/3_deep_coding/irr_pre_resolution_by_question.csv", q)
    write("data/3_deep_coding/irr_pre_resolution_collapsed_answers.csv", collapsed,
          ["question_key", "question", "treated_as", "answer_as_entered", "times_entered", "rule"])
    write("data/3_deep_coding/irr_pre_resolution_compared_answers.csv", compared,
          ["question_key", "question", "paper_id", "coder_1", "coder_1_answer", "coder_2", "coder_2_answer"])
    if not quiet:
        print(f"Pre-resolution IRR, deep coding: Krippendorff's alpha (MASI distance), one value per question over the "
              f"{n_compared} final papers both coders coded ({n_one} final papers had a not-relevant vote by one coder)")
        for r in q:
            print(f"  {r['question'][:52]:<52} n={str(r['n_papers_compared']):<5} alpha={r['krippendorff_alpha']}")
        print(f"  merged answers: {len(collapsed)} entries listed; {now_same} paper-question pairs differ only in how "
              f"the same answer was written")
        print("  written: data/3_deep_coding/irr_pre_resolution_by_question.csv, _collapsed_answers.csv, _compared_answers.csv")
        if mismatch:
            print(f"  note: {mismatch} rows where the light normalization and the release's 'agreement' column differ")
    return q, mismatch, collapsed


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
