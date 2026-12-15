#!/usr/bin/env python3
"""
The paper's data-driven tables, computed from the released data. Standard library only.

    python3 scripts/paper_tables.py            # writes visualizer/figures/paper_tables/ and prints every table

For each table it writes tab_<name>.tex (LaTeX, in the paper's layout) and tab_<name>.csv (the same rows with their
counts, denominators and the papers counted), and all tables together in paper_tables.json, which the visualizer
shows (Themes > The paper's tables). Rows, counts and percentages come from the data files below; only the captions,
the column headings and the example column of Tables 3 to 8 are fixed text (the paper's wording).

  Table 1    tab:targets                 data/1_initial_corpus/initial_pull_2018_2022.csv (the sources of the pull)
  Table 2    tab:questions               data/3_deep_coding/question_set.csv
  Table 3    tab:technical_methods       data/3_deep_coding/coding_decisions.csv, final corpus: the theme(s) each
  Table 4    tab:technical_limitations       paper was counted under (column themes_counted_in_paper), with each
  Table 5    tab:legal_translation           theme's label in the paper from
  Table 6    tab:legal_limitations           data/4_thematic_analysis/code_to_theme_mapping.csv
  Table 7    tab:ethics_methods
  Table 8    tab:ethics_limitations
  Table 9    tab:venues                  data/3_deep_coding/coding_decisions.csv (consensus answer to "Conference")
  Table 10   app:exclusions              data/2_culling/exclusionary_criteria.csv
  App. F     the final corpus            data/3_deep_coding/coded_papers.csv (appendix_F_number, appendix_F_tag)

Percentages are whole numbers, rounded half up. Denominators: Tables 3 and 5, all papers of the final corpus;
Table 4, papers whose consensus answer to "Technical limitations noted" is yes; Table 6, "Were legal limitations
noted" yes; Tables 7 and 8, "Did this paper discuss ethics" yes.

Checks printed at the end (nothing is changed to make them pass):
  * Tables 3 to 8: each paper's themes are recomputed from its consensus codes through code_to_theme_mapping.csv
    and compared with themes_counted_in_paper;
  * Tables 3 to 8: the paper used as the example of a row is counted in that row.
"""
import csv
import html
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from soktable import VENUE, VENUE_SHORT, items, norm, percent, tex   # noqa: E402  (the same venue names as the summary table)

SEP = " | "
GRAY = r"\rowcolor[HTML]{EFEFEF} "
SECTION_GRAY = r"\rowcolor[HTML]{A9A9A9} "

# ---------------------------------------------------------------------------------------------------- fixed text
# Table 1: the full names of the sources of the initial pull (the data holds their short names)
CONFERENCES = {
    "CCS": ("ACM Conference on Computer and Communications Security", "CCS"),
    "CHI": ("ACM Conference on Human Factors in Computing Systems", "CHI"),
    "WWW": ("ACM The Web Conference", "WWW"),
    "WPES": ("ACM Workshop on Privacy in the Electronic Society", "WPES"),
    "IEEE": ("IEEE Symposium on Security and Privacy", "S&P"),
    "IPR": ("Internet Policy Review", "IPR"),
    "NDSS": ("Network and Distributed System Security Symposium", "NDSS"),
    "PoPETS": ("Privacy Enhancing Technologies Symposium", "PoPETS"),
    "SOUPS": ("Symposium on Usable Privacy and Security", "SOUPS"),
    "USENIX": ("USENIX Security Symposium", "USENIX"),
}
LAWS = {
    "CCPA": "California Consumer Privacy Act",
    "COPPA": "Children's Online Privacy Protection Act",
    "CPRA": "California Privacy Rights Act",
    "FERPA": "Family Educational Rights and Privacy Act",
    "GDPR": "General Data Protection Regulation",
    "HIPAA": "Health Insurance Portability and Accountability Act",
}

# Tables 3 to 8: (table, LaTeX label, question, denominator question or None for all papers, first column, caption,
# LaTeX environment, size, column spec, first row gray?, the rows in the paper's order with their examples)
# An example is (LaTeX text, the released ids of the papers it describes).
THEMED = [
    ("Table 3", "tab:technical_methods", "technical_type_of_study", None, "Method",
     "Technical approaches used by papers in our corpus. Individual papers may use more than one method.",
     "table*", r"\footnotesize", "lp{4.5in}r", True, [
         ("Website analysis", "Crawling many websites to check for the presence of a required hyperlink", ["C6132"]),
         ("Document analysis", "Smart home device privacy policy text analyzed for data collection disclosures", ["C6493"]),
         ("Self-management request", "Sending right to portability requests via an automated email program", ["C9363"]),
         ("Tool developed", "Developing tool to automatically analyze cookies, assessing tool on web corpora", ["C6685"]),
         ("Mobile app analysis", "Analyzing compliance on a large set of mobile apps", ["C6045"]),
         ("Qualitative or quantitative work", "Survey used to learn more from certain companies following a direct measurement", ["C6123"]),
         ("Custom resource analysis", "Domain registrations checked for GDPR-required redaction", ["C5483"]),
         ("Adversarial experiment", "Sending simulated SARs to targeted entities", ["S8"]),
         ("Software tool analysis", "Analyzing database software for compliance", ["C9287"]),
         ("Static or dynamic analysis", "Using static analysis to analyze compliance", ["C9222"]),
         ("Re-identification attack", "Proof of concept re-identification attack on $k$-anonymized dataset", ["C6445"]),
         ("Theory-based proofs", "Using cryptographic analysis to show how an attacker could undermine legal requirements", ["C4881"]),
         ("VPA analysis", "Analyzing voice assistant skills for vulnerabilities affecting consent", ["C9145"]),
     ]),
    ("Table 4", "tab:technical_limitations", "technical_limitations_were", "technical_limitations_noted", "Limitation",
     "Technical limitations noted by papers in our corpus; individual papers may include more than one limitation.",
     "table*", r"\footnotesize", "lp{4.2in}r", False, [
         ("Dataset issues", "Limited in scope, convenience sample, language exclusions", ["C9014", "C2616", "C6132"]),
         ("False negatives/positives", "Keyword matching creates false positives in classification", ["C8964"]),
         ("Lower bound identified, but not upper", "Network traffic time window observed, more data possibly sent outside window", ["C5951"]),
         ("Tool-based imperfections", "Tool used to collect privacy policies could have missed ``layered'' policies", ["C6113"]),
         ("Ecological validity issues", "Help given by authors to participants to successfully complete a SAR request", ["C2616"]),
         ("Imperfect ML/NLP", "Noting machine learning imprecision in classifier that infers purposes from cookies", ["C6685"]),
         ("Partial observations", "Traffic analysis limited to knowledge of what happens client-side", ["C9670"]),
         ("Anti-audit techniques possible", "Mobile apps may detect and react to testing device (i.e., jailbroken phone)", ["C5951"]),
         ("Manual limits", "Targeting a limited number of entities because of the manual effort each one required", ["C5951"]),
         ("Ground truth unknown", "Unsure what a complete data access request consists of", ["C6269"]),
         ("Abnormal circumstances", "COVID impacted business operations", ["C6102"]),
         ("Unstudied factors impacted results", "Study conditions did not cover all features that may impact participant decisions", ["C2616"]),
         ("Unverified external data used", "Relying on tracking blocklists that were not fully validated", ["C5623"]),
         ("No optimizations implemented", "Performance degradation in speed of relational database not investigated", ["C9287"]),
     ]),
    ("Table 5", "tab:legal_translation", "legal_application_of_definition_of_law_method", None, "Method",
     "Operationalization of the law (e.g., how legal terms were measured). One paper may use multiple methods.",
     "table*", r"\footnotesize", "llr", True, [
         ("Presence of information", "Privacy policy failing to mention specific information sharing practices", ["S11"]),
         ("Measured behavior", "Covert data collection from children", ["S1"]),
         ("Custom legal-to-technical", "Interpreting the GDPR's right to portability to require CSV, JSON or a similar format", ["C9363"]),
         ("Legal opinion", "Using an expert to determine specific requirements of a law", ["S2"]),
         ("N/A", "The authors did not specify", []),
         ("Tool determined compliance", "Classifying privacy policy text (ML) into categories deemed necessary for compliance", ["C9795"]),
         ("Timing", "Checking adherence to time limits set by law", ["C5219"]),
         ("Formal logic, proof, or graph", "Process used to analyze system architecture against legal requirements", ["C6156"]),
         ("User opinion", "Whether a SAR seemed complete to a user", ["C2616", "C59"]),
         ("Medical opinion", "Opinions from medical students about validity of app-based medical diagnosis", ["C10726"]),
     ]),
    ("Table 6", "tab:legal_limitations", "legal_limitations_were", "legal_limitations_noted", "Limitation",
     "Legal limitations noted. One paper may note several limitations. Percentages out of papers noting legal limitations.",
     "table*", r"\small", "p{2.8in}p{3.4in}r", True, [
         ("Court/authority not yet considered terms exactly", "Noting only judicial assessment can provide legal certainty", ["C9469"]),
         ("How data processed by entity changes legal outcome", "Purposes for processing data are unknown", ["C7288"]),
         ("Exceptions not analyzed", "Permissible purposes for processing data unknown", ["C8156"]),
         ("Other non-compliance may exist", "Study focused on one type of compliance assessment; others exist", ["C1133"]),
         ("Law studied not in force yet", "Leaving changes after the law goes into effect for future work", ["C6346"]),
         ("Non-legal interpretation of legal instruments", "Noting how legal advice is not being offered", ["C6045"]),
         ("Biases in comparing multiple methods to fulfill law", "Noting how the law may be fulfilled in multiple ways", ["C6123"]),
         ("Finding compliance, but non-compliance may exist", r"Satisfied studied law, not \textit{any} law", ["C1308"]),
         ("Who non-compliant entity is is unclear", "Multiple parties could have violated the law", ["C7904"]),
         ("Results based on current law and law might change", "Noting how legal interpretations could change in future", ["C9287"]),
     ]),
    ("Table 7", "tab:ethics_methods", "ethics_methods_were", "discuss_ethics", "Method",
     "Methods addressing ethics. Percentages of papers considering ethics (not total papers). One paper may use several methods.",
     "table", r"\small", "p{2.8in}r", False, [
         (label, None, []) for label in (
             "IRB, institutional guidance, or ethics committee", "Targeted entities' information kept private",
             "Coordinated disclosure of non-compliance", "Ethics review unnecessary", "No breaking laws (e.g., no falsified documents)",
             "Fictitious accounts or data used", "Minimization of data used or collected", "Steps taken to minimize human risk or exposure",
             "Authors' own accounts or data used", "Secure data handling practices (e.g., encryption)", "Consent",
             "Ensuring study does not deviate from standard workflow of company", "Preemptively sharing purpose of study",
             "Legal review of study", "Debriefing about study purpose")
     ]),
    ("Table 8", "tab:ethics_limitations", "ethical_limitations_were", "discuss_ethics", "Limitation",
     "Ethical limitations noted in papers. Individual papers may include multiple limitations.",
     "table*", r"\small", "llr", True, [
         ("No consent obtained", "Deception deemed necessary, but consent was desirable", ["S3"]),
         ("Research caused company effort", "Study may have caused more work or stress for website owners", ["C6881"]),
         ("Felt it necessary to follow the law", "Avoided falsifying government documents to ``prove'' identity of SAR author", ["S7"]),
         ("No ethics review available", "Noting that ethics review does not exist at researchers' institution", ["S7"]),
         ("Breaking entities' terms of use", "Untruthful information used to sign up for a service", ["C6123"]),
         ("Failed ethical method", "Attempted coordinated disclosure failed because of failed email contact points", ["C9222"]),
     ]),
]
DENOMINATOR_TEXT = {None: "papers in the final corpus", "technical_limitations_noted": "papers that noted technical limitations",
                    "legal_limitations_noted": "papers that noted legal limitations", "discuss_ethics": "papers that discussed ethics"}
TAG_TEX = {"Seed": r"\colorbox[HTML]{E5F2FF}{Seed}", "Question Set": r"\colorbox[HTML]{FFEAE9}{\questionSet}"}


# ---------------------------------------------------------------------------------------------------- helpers
def read(root, *parts):
    with open(os.path.join(root, *parts), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def key(label):
    """Labels compared without regard to the apostrophe's shape or to case."""
    return label.replace("’", "'").replace("‘", "'").strip().casefold()


def plain_from_tex(s):
    """The few LaTeX constructs of the fixed example text, as plain text for the visualizer and the CSV."""
    return (s.replace("``", "“").replace("''", "”").replace(r"\textit{any}", "any").replace("$k$", "k")
            .replace(r"\&", "&"))


def rows_tex(cells_list, first_gray):
    out = []
    for i, cells in enumerate(cells_list):
        gray = (i % 2 == 0) == first_gray
        out.append((GRAY if gray else "") + " & ".join(cells) + r" \\")
    return out


def table_tex(env, caption, label, size, spec, header, body, place=""):
    return "\n".join([
        "% generated by scripts/paper_tables.py from the released data -- do not edit by hand",
        rf"\begin{{{env}}}{place}", r"\centering", rf"\caption{{{caption}}}", r"\vspace{-10pt}", rf"\label{{{label}}}", size,
        rf"\begin{{tabular}}{{{spec}}}", r"\toprule", " & ".join(rf"\textbf{{{h}}}" for h in header) + r" \\", r"\midrule",
        *body, r"\bottomrule", r"\end{tabular}%", rf"\end{{{env}}}", ""])


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


# ---------------------------------------------------------------------------------------------------- the tables
def table_targets(root):
    pull = read(root, "data", "1_initial_corpus", "initial_pull_2018_2022.csv")
    n = Counter((r["source_type"], r["venue_or_keyword"]) for r in pull)
    years = defaultdict(set)
    for r in pull:
        years[(r["source_type"], r["venue_or_keyword"])].add(r["year"])
    checks = []
    conf, law = [], []
    for (stype, name), cnt in n.items():
        yrs = sorted(y for y in years[(stype, name)] if y)
        span = f"{yrs[0]}-{yrs[-1]}" if yrs else ""
        if stype == "conference":
            full, short = CONFERENCES.get(name, (name, name))
            if name not in CONFERENCES:
                checks.append(f"source {name!r} has no full name in this script")
            conf.append((full, short, name, cnt, span))
        else:
            full = LAWS.get(name, name)
            if name not in LAWS:
                checks.append(f"keyword {name!r} has no full name in this script")
            law.append((full, name, name, cnt, span))
    conf.sort(key=lambda r: r[0].casefold())
    law.sort(key=lambda r: r[1])
    body = rows_tex([[tex(f), tex(s)] for f, s, *_ in conf], False)
    body += [r"\multicolumn{1}{l}{} & \multicolumn{1}{l}{} \\", r"\toprule",
             r"\textbf{ACM Digital Library---Target Law} & \textbf{Keyword} \\", r"\midrule"]
    body += rows_tex([[tex(f), tex(s)] for f, s, *_ in law], False)
    src = "\n".join([
        "% generated by scripts/paper_tables.py from the released data -- do not edit by hand",
        r"\begin{table}[]", r"\caption{Conferences and keywords for literature search.}", r"\vspace{-10pt}", r"\label{tab:targets}",
        r"\resizebox{\columnwidth}{!}{%", r"\centering", r"\begin{tabular}{lr}", r"\toprule",
        r"\textbf{Conference} & \textbf{Short Name} \\", r"\midrule", *body, r"\bottomrule", r"\end{tabular}%", "}", r"\end{table}", ""])
    rows = [{"cells": [f, s], "n": cnt, "extra": {"in the data": code, "records in the initial pull": cnt, "years": span},
             "group": "Conference"} for f, s, code, cnt, span in conf]
    rows += [{"cells": [f, s], "n": cnt, "extra": {"in the data": code, "records in the initial pull": cnt, "years": span},
              "group": "ACM Digital Library keyword"} for f, s, code, cnt, span in law]
    csv_rows = [[r["group"], r["cells"][0], r["cells"][1], r["extra"]["in the data"], r["n"], r["extra"]["years"]] for r in rows]
    return dict(key="targets", number="Table 1", label="tab:targets", caption="Conferences and keywords for literature search.",
                sources=["data/1_initial_corpus/initial_pull_2018_2022.csv"], columns=["Conference / target law", "Short name / keyword"],
                extra_columns=["records in the initial pull", "years"], rows=rows, tex=src, checks=checks,
                total=sum(n.values()),
                csv=(["group", "name", "short_name_or_keyword", "venue_or_keyword (data)", "records_in_initial_pull", "years"], csv_rows),
                what=f"{sum(n.values()):,} records: {sum(c[3] for c in conf):,} from {len(conf)} conferences, "
                     f"{sum(c[3] for c in law):,} from {len(law)} ACM Digital Library keyword searches.")


def table_questions(root):
    qs = read(root, "data", "3_deep_coding", "question_set.csv")
    body, rows, csv_rows = [], [], []
    for section in ("General", "Technical", "Legal", "Ethics"):
        body.append(SECTION_GRAY + r"\multicolumn{3}{l}{\phantom{xxx}\textbf{" + section + r"}} \\")
        part = [q for q in qs if q["section"] == section]
        body += rows_tex([[tex(q["question (Table 2)"]), tex(q["values"].replace("–", "--")), tex(q["comment (Table 2)"])]
                          for q in part], False)
        for q in part:
            rows.append({"cells": [q["question (Table 2)"], q["values"], q["comment (Table 2)"]], "group": section,
                         "extra": {"question_key": q["question_key"], "coded": q["coded"]}})
            csv_rows.append([section, q["question (Table 2)"], q["values"], q["comment (Table 2)"], q["question_key"], q["coded"]])
    left = [q["question_key"] for q in qs if q["section"] not in ("General", "Technical", "Legal", "Ethics")]
    src = "\n".join([
        "% generated by scripts/paper_tables.py from the released data -- do not edit by hand",
        r"\begin{table*}[]", r"\caption{The final \questionSet{} answered by coders per paper. }", r"\vspace{-10pt}", r"\centering",
        r"\footnotesize", r"\label{tab:questions}", r"\begin{tabular}{lll}", r"\toprule",
        r"\textbf{} & \textbf{Values} & \textbf{Comment} \\ \midrule", *body, r"\bottomrule", r"\end{tabular}%", r"\end{table*}", ""])
    return dict(key="questions", number="Table 2", label="tab:questions", caption="The final Question Set answered by coders per paper.",
                sources=["data/3_deep_coding/question_set.csv"], columns=["Question", "Values", "Comment"], extra_columns=[],
                rows=rows, tex=src, checks=[f"question(s) in no section: {left}"] if left else [],
                csv=(["section", "question", "values", "comment", "question_key", "coded"], csv_rows),
                what=f"{len(qs)} questions in {len({q['section'] for q in qs})} sections.")


def themed_tables(root):
    dec = read(root, "data", "3_deep_coding", "coding_decisions.csv")
    final = [r for r in dec if r["coding_status"] == "final"]
    papers = sorted({r["paper_id"] for r in final})
    cons = {(r["paper_id"], r["question_key"]): r["consensus_code"] for r in final}
    mapping = read(root, "data", "4_thematic_analysis", "code_to_theme_mapping.csv")
    label = {}                                   # (question, theme) -> label printed in the paper
    where = {}
    code_theme = defaultdict(lambda: defaultdict(set))
    for m in mapping:
        code_theme[m["question_key"]][m["code_as_entered (after a.py normalization)"]].add(m["theme (a.py)"])
        if m["label_in_paper"]:
            label[(m["question_key"], m["theme (a.py)"])] = m["label_in_paper"]
            where[m["question_key"]] = m["where_in_paper"]
    counted = defaultdict(set)                   # (question, theme) -> papers counted under it
    per_paper = {}
    for r in final:
        th = {t.strip() for t in r["themes_counted_in_paper"].split(SEP) if t.strip()}
        per_paper[(r["paper_id"], r["question_key"])] = th
        for t in th:
            counted[(r["question_key"], t)].add(r["paper_id"])

    def yes(q):
        return [p for p in papers if norm(cons.get((p, q), "")) == "yes"]

    out = []
    for number, lab, q, den_q, head, caption, env, size, spec, first_gray, spec_rows in THEMED:
        den_papers = papers if den_q is None else yes(den_q)
        den = len(den_papers)
        checks = []
        if where.get(q) != number:
            checks.append(f"code_to_theme_mapping.csv places {q} in {where.get(q)!r}, not {number}")
        # rows: every theme of this question that has a label in the paper
        by_label = defaultdict(set)
        themes_of_label = defaultdict(list)
        for (qq, t), l in label.items():
            if qq == q:
                by_label[l] |= counted.get((q, t), set())
                themes_of_label[l].append(t)
        order = {key(l): i for i, (l, _e, _p) in enumerate(spec_rows)}
        example = {key(l): (e, p) for l, e, p in spec_rows}
        for l in by_label:
            if key(l) not in order:
                checks.append(f"label {l!r} (from the data) has no example text in this script")
        for l, _e, _p in spec_rows:
            if not any(key(x) == key(l) for x in by_label):
                checks.append(f"row {l!r} of this script is not a label in code_to_theme_mapping.csv")
        labels = sorted(by_label, key=lambda l: (-len(by_label[l]), order.get(key(l), 999), l))
        outside = [p for l in labels for p in by_label[l] if p not in den_papers]
        if outside:
            checks.append(f"{len(set(outside))} counted paper(s) are not in the denominator: {sorted(set(outside))}")
        has_ex = any(e is not None for _l, e, _p in spec_rows)
        rows, cells_tex, csv_rows = [], [], []
        for l in labels:
            ps = sorted(by_label[l], key=lambda p: (p[0], int(p[1:])))
            n, pct = len(ps), percent(len(ps), den)
            ex_tex, ex_ids = example.get(key(l), ("", []))
            ex_tex, ex_ids = ex_tex or "", list(ex_ids or [])
            not_counted = [p for p in ex_ids if p not in by_label[l]]
            if not_counted:
                checks.append(f"{number}, row {l!r}: example paper(s) {', '.join(not_counted)} not counted in this row")
            cells_tex.append([tex(l), ex_tex, str(pct)] if has_ex else [tex(l), str(pct)])
            rows.append({"cells": [l] + ([plain_from_tex(ex_tex)] if has_ex else []) + [pct], "n": n, "pct": pct, "papers": ps,
                         "example_papers": ex_ids, "examples_counted": not not_counted, "themes": sorted(themes_of_label[l])})
            csv_rows.append([l, plain_from_tex(ex_tex), n, den, pct, "; ".join(ex_ids), "; ".join(ps),
                             SEP.join(sorted(themes_of_label[l]))])
        header = [head, "Example", r"\%"] if has_ex else [head, r"\%"]
        src = table_tex(env, caption, lab, size, spec, header, rows_tex(cells_tex, first_gray),
                        "[ht]" if number == "Table 8" else "[]")
        # themes of this question that are counted in the data but not printed in the table
        unprinted = sorted(((t, len(ps)) for (qq, t), ps in counted.items() if qq == q and (q, t) not in label), key=lambda x: -x[1])
        # recount: consensus codes -> themes through the mapping, compared with themes_counted_in_paper. The theme
        # analysis read some answers "na" (not applicable) as "none" or "not mentioned"; those are matched as such.
        diff, aliased = [], []
        for p in papers:
            got = set()
            for it in items(cons.get((p, q), "")):
                cands = [it, it.lower(), it.strip().lower(), html.unescape(it), html.unescape(it).lower()]
                if norm(it) == "na":
                    cands += ["none", "not mentioned"]
                for c in cands:
                    if c in code_theme[q]:
                        got |= code_theme[q][c]
                        if c in ("none", "not mentioned") and norm(it) == "na":
                            aliased.append(p)
                        break
            want = per_paper.get((p, q), set())
            if {t for t in got if (q, t) in label} != {t for t in want if (q, t) in label}:
                diff.append(p)
        if diff:
            checks.append(f"{len(diff)} paper(s) whose consensus codes map to other table rows than the themes they were "
                          f"counted under: {', '.join(diff)}")
        info = []
        if aliased:
            info.append(f"{len(aliased)} paper(s) answered \u201cna\u201d, which the theme analysis recorded as \u201cnone\u201d "
                        f"or \u201cnot mentioned\u201d (counted under N/A where the table has that row): {', '.join(aliased)}")
        out.append(dict(
            key=lab.split(":")[1], number=number, label=lab, caption=caption, question_key=q,
            sources=["data/3_deep_coding/coding_decisions.csv", "data/4_thematic_analysis/code_to_theme_mapping.csv"],
            columns=[head, "Example", "%"] if has_ex else [head, "%"], extra_columns=["papers"],
            denominator={"n": den, "what": DENOMINATOR_TEXT[den_q], "question_key": den_q or ""},
            rows=rows, tex=src, checks=checks, info=info, unprinted_themes=[{"theme": t, "n": n} for t, n in unprinted],
            csv=(["row", "example", "papers", "denominator", "percent", "example_papers", "papers_counted", "themes (a.py)"], csv_rows),
            what=f"Percent of {den} {DENOMINATOR_TEXT[den_q]}; a paper can count in several rows."))
    return out, papers, cons


def table_venues(root, papers, cons):
    order = {name: i for i, name in enumerate(VENUE_SHORT)}
    counted = defaultdict(list)
    checks = []
    for p in papers:
        venues = [v for v in (norm(x) for x in items(cons.get((p, "conference_list"), ""))) if v and v != "--"]
        if not venues:
            checks.append(f"{p}: no venue in its consensus answer")
        for v in dict.fromkeys(venues):
            name = VENUE.get(v)
            if name is None:
                checks.append(f"{p}: venue code {v!r} has no name in soktable.VENUE")
                name = v
            counted[name].append(p)
    names = sorted(counted, key=lambda n: (-len(counted[n]), order.get(n, 999), n))
    body = rows_tex([[tex(n), str(len(counted[n]))] for n in names], True)
    src = "\n".join([
        "% generated by scripts/paper_tables.py from the released data -- do not edit by hand",
        r"\begin{table}[H]", r"\centering", r"\footnotesize", r"\caption{Venues associated with the final corpus of papers.}",
        r"\vspace{-10pt}", r"\label{tab:venues}", r"\begin{tabular}{>{\raggedright\arraybackslash}p{6cm} r}", r"\toprule",
        r"\textbf{Short-Name Venue} & \textbf{Count} \\", r"\midrule", *body, r"\bottomrule", r"\end{tabular}", r"\end{table}", ""])
    rows = [{"cells": [n, len(counted[n])], "n": len(counted[n]), "papers": sorted(counted[n], key=lambda p: (p[0], int(p[1:]))),
             "extra": {"short": VENUE_SHORT.get(n, "")}} for n in names]
    csv_rows = [[n, VENUE_SHORT.get(n, ""), len(counted[n]), "; ".join(r["papers"])] for n, r in zip(names, rows)]
    total = sum(len(v) for v in counted.values())
    return dict(key="venues", number="Table 9", label="tab:venues", caption="Venues associated with the final corpus of papers.",
                sources=["data/3_deep_coding/coding_decisions.csv (question conference_list)"], columns=["Venue", "Count"],
                extra_columns=["papers"], rows=rows, tex=src, checks=checks,
                csv=(["venue", "short_name", "papers", "papers_counted"], csv_rows),
                what=f"{len(papers)} papers, {len(names)} venues; the counts add up to {total}.")


def table_criteria(root):
    crit = [r for r in read(root, "data", "2_culling", "exclusionary_criteria.csv") if r["table10_row"].strip()]
    crit.sort(key=lambda r: int(r["table10_row"]))
    body = rows_tex([[tex(r["criterion"]), tex(r["include"])] for r in crit], True)
    src = "\n".join([
        "% generated by scripts/paper_tables.py from the released data -- do not edit by hand",
        r"\begin{table}[h!]", r"\centering", r"\footnotesize", r"\caption{Refined exclusions used to filter papers on our \researchObjective.}",
        r"\vspace{-10pt}", r"\label{app:exclusions}", r"\begin{tabular}{p{6cm}c}", r"\toprule",
        r"\textbf{Exclusionary Criteria} & \textbf{Include} \\", r"\midrule", *body, r"\bottomrule", r"\end{tabular}%", r"\end{table}", ""])
    def ids(s):
        return [x.strip() for x in s.split(";") if x.strip()]
    rows = [{"cells": [r["criterion"], r["include"]], "extra": {"code": r["code"], "records": int(r["records"] or 0),
             "decided": len(ids(r["decided_by_this_rule"]))}, "papers": ids(r["decided_by_this_rule"])} for r in crit]
    csv_rows = [[r["table10_row"], r["code"], r["criterion"], r["include"], r["records"], len(ids(r["decided_by_this_rule"])),
                 r["decided_by_this_rule"]] for r in crit]
    return dict(key="exclusionary_criteria", number="Table 10", label="app:exclusions",
                caption="Refined exclusions used to filter papers on our research objective.",
                sources=["data/2_culling/exclusionary_criteria.csv"], columns=["Exclusionary criteria", "Include"],
                extra_columns=["records", "decided"], rows=rows, tex=src, checks=[],
                csv=(["table10_row", "code", "criterion", "include", "records", "decided_by_this_rule", "papers_decided"], csv_rows),
                what=f"{len(crit)} criteria; records = times a coder applied the rule, decided = papers whose outcome it decided.")


def appendix_f(root):
    papers = [p for p in read(root, "data", "3_deep_coding", "coded_papers.csv") if p["coding_status"].startswith("final")]
    papers.sort(key=lambda p: int(p["appendix_F_number"]))
    checks = []
    nums = [int(p["appendix_F_number"]) for p in papers]
    if nums != list(range(1, len(papers) + 1)):
        checks.append("appendix_F_number is not 1..n")
    items_tex = []
    for p in papers:
        tag = TAG_TEX.get(p["appendix_F_tag"], "")
        if p["appendix_F_tag"] and not tag:
            checks.append(f"{p['paper_id']}: unknown tag {p['appendix_F_tag']!r}")
        items_tex.append(r"\item " + tex(p["title"]) + (" " + tag if tag else ""))
    src = "\n".join([
        "% generated by scripts/paper_tables.py from the released data -- do not edit by hand",
        r"\begin{enumerate}[nosep, leftmargin=*, before=\small, after=\normalsize]", *items_tex, r"\end{enumerate}", ""])
    rows = [{"cells": [int(p["appendix_F_number"]), p["title"], p["appendix_F_tag"]], "papers": [p["paper_id"]]} for p in papers]
    csv_rows = [[p["appendix_F_number"], p["paper_id"], p["title"], p["appendix_F_tag"]] for p in papers]
    tags = Counter(p["appendix_F_tag"] for p in papers if p["appendix_F_tag"])
    return dict(key="final_corpus", number="Appendix F", label="", caption="The final corpus.",
                sources=["data/3_deep_coding/coded_papers.csv"], columns=["#", "Title", "Tag"], extra_columns=[], rows=rows,
                tex=src, checks=checks, csv=(["number", "paper_id", "title", "tag"], csv_rows),
                what=f"{len(papers)} papers; " + ", ".join(f"{n} tagged {t}" for t, n in sorted(tags.items())) + ".")


def build(root, out_dir=None, quiet=False):
    root = str(root)
    out = Path(out_dir) if out_dir else Path(root) / "visualizer" / "figures" / "paper_tables"
    out.mkdir(parents=True, exist_ok=True)
    themed, papers, cons = themed_tables(root)
    tables = [table_targets(root), table_questions(root), *themed, table_venues(root, papers, cons), table_criteria(root),
              appendix_f(root)]
    files = []
    for t in tables:
        stem = "appendix_F_final_corpus" if t["key"] == "final_corpus" else "tab_" + t["key"]
        (out / f"{stem}.tex").write_text(t["tex"], encoding="utf-8")
        header, rows = t.pop("csv")
        write_csv(out / f"{stem}.csv", header, rows)
        t["files"] = {"tex": f"{stem}.tex", "csv": f"{stem}.csv"}
        files += [f"{stem}.tex", f"{stem}.csv"]
    doc = {"made_by": "scripts/paper_tables.py", "final_corpus": len(papers), "tables": tables}
    (out / "paper_tables.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not quiet:
        for t in tables:
            print(f"{t['number']} ({t['label'] or t['key']}): {t['what']}")
            for r in t["rows"]:
                cells = [str(c) for c in r["cells"]]
                if "n" in r and "pct" in r:
                    cells = [cells[0], f"n={r['n']}", f"{r['pct']}%"]
                print("   " + " | ".join(c if len(c) < 70 else c[:67] + "..." for c in cells))
            for c in t["checks"]:
                print("   CHECK:", c)
            for c in t.get("info", []):
                print("   note:", c)
            print()
        print(f"wrote {len(files) + 1} files to {os.path.relpath(out, root)}")
    return doc


if __name__ == "__main__":
    build(Path(__file__).resolve().parent.parent)
