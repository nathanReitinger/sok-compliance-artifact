#!/usr/bin/env python3
"""The SoK summary table of the artifact, generated from the released data.

    build(repo_root, out_dir) -> dict

reads only these released files

    repo_root/data/3_deep_coding/coded_papers.csv        the 84 final papers (non-empty appendix_F_number)
    repo_root/data/3_deep_coding/coding_decisions.csv    consensus code and themes per paper x question
    repo_root/data/3_deep_coding/question_set.csv        the Question Set (Table 2)
    repo_root/data/4_thematic_analysis/theme_counts.csv  papers per theme (Tables 3-8, Sections 4.2-4.3)

and writes

    out_dir/sok_table.tex   a standalone LaTeX page: title line, the table (one row per paper, one column per
                            thing investigated, summary rows), key and notes; compiles with pdflatex and latex
    out_dir/sok_table.svg   latex -> DVI -> dvisvgm (text stays text, fonts embedded as WOFF2; class names, font
                            names and ids carry the prefix "soktable-" so the SVG can be inlined next to others)
    out_dir/sok_table.csv   the same table as data: one row per paper in the table's order, one column per symbol
                            column ("yes", "no", or "n/a" where the column does not apply to the paper)

compiling in a temporary directory inside out_dir that is removed afterwards. The returned dict holds the
columns (with their counts), the rows, the per-paper matrix (paper_id -> column key -> "Y"/"N"/"NA"), the
table size and the checks of every count against theme_counts.csv; differences are reported there, never hidden.

The data are never changed. A few names are corrected for display only (NAME_FIX, DISPLAY below; the returned
dict lists them under display_fixes), and long column labels are shortened (HEADER; the paper's own label stays in
the column's label_in_paper and is listed in the notes). Each paper links to its landing page (LANDING below).

As a script:   python3 -I soktable.py [--repo REPO_ROOT] [--out DIR]          (DIR defaults to ./out)
builds into DIR, writes DIR/matrix.json (the returned dict) and the review previews DIR/sok_table.pdf and
DIR/sok_table.png (pdflatex + pdftoppm, 200 dpi). Without --repo the repository is searched upwards from the
current directory and from the directory of this file.

Python 3 standard library only; TeX Live (latex, pdflatex, dvisvgm), Ghostscript's library for dvisvgm (exact
bounding boxes of rotated labels) and pdftoppm (preview only). Same input -> byte-identical .tex and .svg.
"""
import csv
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

# ----------------------------------------------------------------------------------------------- inputs
CODED = ("data", "3_deep_coding", "coded_papers.csv")
DECISIONS = ("data", "3_deep_coding", "coding_decisions.csv")
QUESTIONS = ("data", "3_deep_coding", "question_set.csv")
THEME_COUNTS = ("data", "4_thematic_analysis", "theme_counts.csv")
AUTHORS = "authors (final corpus, from the paper's bibliography)"
THEME = "theme (a.py)"
NOT_CODED = "papers_main_conclusion_is"     # a quotation recorded for reference: never part of the table

# ----------------------------------------------------------------------------- mirrored from site.js
# placeholders meaning "nothing named" (site.js NONE); "--" is an empty placeholder there as well
NONE = {"na", "n/a", "none", "none listed", "nothing specific mentioned", "not mentioned"}
# the coders' venue codes -> the venue's name as printed in Table 9 of the paper (site.js VENUE)
VENUE = {
    "popets": "Proceedings on Privacy Enhancing Technologies", "wpes": "Workshop on Privacy in the Electronic Society",
    "usenix": "USENIX Conference on Security Symposium", "www": "ACM Web Conference",
    "ccs": "ACM Computer and Communications Security Conference",
    "chi": "ACM Conference on Human Factors in Computing Systems", "ares": "Availability, Reliability and Security",
    "ndss": "Network and Distributed System Security",
    "ieee symposium on security and privacy": "IEEE Symposium on Security and Privacy",
    "oakland": "IEEE Symposium on Security and Privacy",
    "acm transaction of management information systems": "ACM Transaction of Management Information Systems",
    "ubicomp-iswc": "Ubiquitous Computing", "vldb": "Very Large Data Bases", "imc": "Internet Measurement Conference",
    "soups": "Symposium on Usable Privacy and Security",
    "esorics": "European Symposium on Research in Computer Security (ESORICS)",
    "lecture notes in informatics": "Lecture Notes in Informatics",
    "conpro": "Workshop on Technology and Consumer Protection", "black hat": "Black Hat",
    "icws": "IEEE International Conference on Web Services",
    "raid": "International Symposium on Research in Attacks, Intrusions and Defenses",
    "acsac": "Annual Computer Security Applications Conference",
    "interact. mob. wearable ubiquitous technol":
        "Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies",
    "teem": "Technological Ecosystems for Enhancing Multiculturality", "i-com": "Mensch und Computer 2019",
    "icail": "International Conference on Artificial Intelligence and Law", "idpl": "International Data Privacy Law",
    "ipr": "Internet Policy Review Journal on Internet Regulation", "eurousec": "European Symposium on Usable Security",
    "clsr": "Computer Law & Security Review",
    "esec/fse": "Proceedings of the ACM Joint Meeting on European Software Engineering Conference and Symposium "
                "on the Foundations of Software Engineering",
    "stast": "Socio-Technical Aspects in Security and Trust",
    "mps": "Proceedings of the 2nd International Workshop on Multimedia Privacy and Security",
    "icegov": "International Conference Series on Theory and Practice of Electronic Governance",
    "nordchi": "Nordic Conference on Human-Computer Interaction", "websci": "Web Science",
}
# venue name (Table 9) -> the abbreviation printed in the table
VENUE_SHORT = {
    "Proceedings on Privacy Enhancing Technologies": "PoPETS",
    "Workshop on Privacy in the Electronic Society": "WPES",
    "USENIX Conference on Security Symposium": "USENIX Sec.",
    "ACM Web Conference": "WWW",
    "ACM Computer and Communications Security Conference": "CCS",
    "ACM Conference on Human Factors in Computing Systems": "CHI",
    "Availability, Reliability and Security": "ARES",
    "Network and Distributed System Security": "NDSS",
    "IEEE Symposium on Security and Privacy": "S&P",
    "ACM Transaction of Management Information Systems": "TMIS",
    "Ubiquitous Computing": "UbiComp",
    "Very Large Data Bases": "VLDB",
    "Internet Measurement Conference": "IMC",
    "Symposium on Usable Privacy and Security": "SOUPS",
    "European Symposium on Research in Computer Security (ESORICS)": "ESORICS",
    "Lecture Notes in Informatics": "LNI",
    "Workshop on Technology and Consumer Protection": "ConPro",
    "Black Hat": "Black Hat",
    "IEEE International Conference on Web Services": "ICWS",
    "International Symposium on Research in Attacks, Intrusions and Defenses": "RAID",
    "Annual Computer Security Applications Conference": "ACSAC",
    "Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies": "IMWUT",
    "Technological Ecosystems for Enhancing Multiculturality": "TEEM",
    "Mensch und Computer 2019": "MuC",
    "International Conference on Artificial Intelligence and Law": "ICAIL",
    "International Data Privacy Law": "IDPL",
    "Internet Policy Review Journal on Internet Regulation": "IPR",
    "European Symposium on Usable Security": "EuroUSEC",
    "Computer Law & Security Review": "CLSR",
    "Proceedings of the ACM Joint Meeting on European Software Engineering Conference and Symposium on the "
    "Foundations of Software Engineering": "ESEC/FSE",
    "Socio-Technical Aspects in Security and Trust": "STAST",
    "Proceedings of the 2nd International Workshop on Multimedia Privacy and Security": "MPS",
    "International Conference Series on Theory and Practice of Electronic Governance": "ICEGOV",
    "Nordic Conference on Human-Computer Interaction": "NordiCHI",
    "Web Science": "WebSci",
}

# ------------------------------------------------------------------------------------------- the design
# Rows: grouped by the consensus code of years_list; the years up to FIRST_GROUP_END form one group
# (2016 and 2017 have one paper each); inside a group by first author's surname, then reference number.
FIRST_GROUP_END = 2018
# Theme columns. At least MIN_PAPERS papers per theme column makes the tabular about 9.7 in wide at \scriptsize;
# no threshold up to the cap THRESHOLD_CAP reaches the 7 in target (at 8 it is still about 8.5 in). The threshold is
# RAISED_MIN_PAPERS for every themed question that has a theme of that many papers; this keeps the themes of 7
# papers that the paper prints in Tables 5 and 7 (Legal opinion, Ethics review unnecessary) for about 16 pt. A
# question none of whose themes reaches it keeps MIN_PAPERS (only Ethical limitations were: No consent obtained,
# 6 papers). The rarer themes of a question form its Other column.
MIN_PAPERS = 5
RAISED_MIN_PAPERS = 7
THRESHOLD_CAP = 8
assert MIN_PAPERS <= RAISED_MIN_PAPERS <= THRESHOLD_CAP
# themes without a column: a group without a filled circle says it (stated in the notes)
NO_COLUMN = ("N/A -- the authors did not specify", "Not mentioned")
# questions without an Other column: their rarer themes have no column at all (the last column of the table, dropped
# at the authors' request; the themes are in theme_counts.csv)
NO_OTHER_COLUMN = ("ethical_limitations_were",)
# Primary law (main_regulations_list): themes_counted_in_paper holds the laws as grouped in the paper
LAW_COLUMNS = (("gdpr", "GDPR", "GDPR (EU)"), ("eprivacy", "ePrivacy", "ePrivacy Directive (EU)"),
               ("ccpa-cpra", "CCPA/CPRA", "CCPA/CPRA (US)"), ("coppa", "COPPA", "COPPA (US)"))
OTHER_LAW_LABEL = "Other law or area"       # it also counts the theme "Studies an area of law, ..."
# Columns in Table 2 order: section -> groups (group id, group label in the header or None, column specs).
# Column specs: ("venue", key) | ("yesno", key, label[, "note"]) | ("pincite", key, label) | ("law", key)
#             | ("themes", key)
LAYOUT = (
    ("General", (
        ("conference_list", None, (("venue", "conference_list"),)),
        ("main_regulations_list", "Primary law", (("law", "main_regulations_list"),)),
        ("multiRegulation_paper", None, (("yesno", "multiRegulation_paper", "Multi-law paper", "note"),)),
        ("legal_expertise_noted_options", None, (("yesno", "legal_expertise_noted_options", "Legal expertise noted"),)),
        ("evidence_of_noncompliance_options", None,
         (("yesno", "evidence_of_noncompliance_options", "Evidence of non-compliance"),)),
        ("multiMethods_paperFlag", None, (("yesno", "multiMethods_paperFlag", "Partially relevant"),)),
    )),
    ("Technical", (
        ("technical_type_of_study", "Type of study", (("themes", "technical_type_of_study"),)),
        ("technical_target_resource_generation", "Targets", (("themes", "technical_target_resource_generation"),)),
        ("technical_tools_used", "Tools", (("themes", "technical_tools_used"),)),
        ("technical_limitations", "Limits", (("yesno", "technical_limitations_noted", "Limitations noted"),
                                             ("themes", "technical_limitations_were"))),
    )),
    ("Legal", (
        ("legal_pincites", None, (("pincite", "legal_pincites", "Pincite used"),)),
        ("legal_definition_of_law", "Sources", (("themes", "legal_definition_of_law"),)),
        ("legal_application_of_definition_of_law_method", "Translation",
         (("themes", "legal_application_of_definition_of_law_method"),)),
        ("legal_limitations", "Limits", (("yesno", "legal_limitations_noted", "Limitations noted"),
                                         ("themes", "legal_limitations_were"))),
    )),
    ("Ethics", (
        ("discuss_ethics", None, (("yesno", "discuss_ethics", "Discusses ethics"),)),
        ("ethics_methods_were", "Methods", (("themes", "ethics_methods_were"),)),
        ("ethical_limitations", "Limits", (("yesno", "ethical_limitations_noted", "Limitations noted"),
                                           ("themes", "ethical_limitations_were"))),
    )),
)
# the short group labels that do not repeat the Table 2 wording (explained in the notes)
GROUP_MEANING = (("Targets", "resource used to find companies to audit"),
                 ("Sources", "resources used to define law"),
                 ("Translation", "method for law-to-technical translation"),
                 ("Limits", "limitations noted and limitations were"))
# A column applies to a paper only if the paper's answer to this yes/no question is yes; otherwise its cell is
# the en dash. theme_counts.csv states the expected number of such papers as the denominator.
GATE = {"technical_limitations_were": "technical_limitations_noted",
        "legal_limitations_were": "legal_limitations_noted",
        "ethics_methods_were": "discuss_ethics",
        "ethical_limitations_noted": "discuss_ethics",
        "ethical_limitations_were": "discuss_ethics"}
# short names of the themes reported only in the text of the paper (no label_in_paper), used for the column keys
# and the notes; otherwise a trailing "(e.g., ...)" is dropped
SHORT = {
    "Manual effort noted explicitely": "Manual effort",
    "Mobile app or custom testing environment created": "Mobile app or custom testing environment",
    "Guidance or opinion by an authority or court on the regulation": "Guidance or opinion by authority or court",
}
# column headers: typical SoK headers stay at about 25 characters, so the long labels get a short form (the theme
# name of a.py -> header). Where the paper prints another label (label_in_paper), the notes give it.
HEADER = {
    "User study (qualitative or quantitative)": "User study",
    "Electronic communications with targets (e.g., email or online form submissions)": "Messages to targets",
    "Mobile app or custom testing environment created": "Custom test environment",
    "Lower bound identified, but not upper (e.g., no fewer than n targets non-compliant)": "Lower bound only",
    "Guidance or opinion by an authority or court on the regulation": "Authority/court guidance",
    "Literature or data from prior work (e.g., prior work's legal interpretation, existing dataset)": "Prior work",
    "Court or authority has not yet considered or defined terms exactly": "Terms not yet defined",
    "Unsure of how data actually processed by targeted entity": "Unknown data processing",
    "IRB, institutional guidance, or ethics committee involved": "IRB or ethics committee",
    "Targeted entities' information kept private": "Entities kept private",
    "Responsible disclosure (informing entity of non-compliance)": "Coordinated disclosure",
}
# display-only corrections of names in the notes (the data keep their wording): typos, and tools whose names the
# data write in lower case; any other name that starts in lower case gets a capital first letter
DISPLAY = {
    "Companies listed on stock markget": "Companies listed on stock market",
    "cryptograpic proofs": "Cryptographic proofs",
    "Who non-compliant entity is is unclear": "Unclear who the non-compliant entity is",
    "Website users posts or personal data": "Website users’ posts or personal data",
    "android’s ui/application exerciser monkey": "Android’s UI/Application Exerciser Monkey",
    "app x-ray": "App X-Ray",
    "apkpure": "APKPure",
    "consent-o-matic": "Consent-O-Matic",
    "flowdroid": "FlowDroid",
    "google chrome’s developer tools": "Google Chrome’s developer tools",
    "libradar": "LibRadar",
    "lumen privacy monitor app": "Lumen Privacy Monitor app",
    "mcafee smartfilter internet database (content categories)":
        "McAfee SmartFilter Internet Database (content categories)",
    "mitm proxy": "MITM proxy",
    "riskindroid": "RiskInDroid",
    "sdk configuration analysis": "SDK configuration analysis",
    "soscisurvey": "SoSci Survey",
    "vpn": "VPN",
    "webpagetest": "WebPageTest",
    "yandex search api": "Yandex Search API",
}
# display-only corrections of author names that are damaged or spelled two ways in the bibliography data
NAME_FIX = {"Karel Kubíek": "Karel Kubíček", "Sean OConnor": "Sean O'Connor",
            "Mariano di Martino": "Mariano Di Martino"}
# two-part surnames that no rule can find (no particle); all others: surname()
COMPOUND_SURNAMES = {"José González Cabañas": "González Cabañas", "Razieh Nokhbeh Zaeem": "Nokhbeh Zaeem"}
# The paper's bibliography files these four first authors under the last word of the name (its reference numbers
# follow that order), so with the full surnames above three rows are not in reference order within their year.
# True labels and sorts them as the bibliography does instead (Cabañas et al. [29], ...).
SURNAMES_AS_IN_BIBLIOGRAPHY = False
BIBLIOGRAPHY_SURNAMES = {"José González Cabañas": "Cabañas", "Razieh Nokhbeh Zaeem": "Zaeem",
                         "Rajaa El Hamdani": "Hamdani", "Tamjid Al Rahat": "Rahat"}
PARTICLES = {"al", "da", "das", "de", "del", "della", "den", "der", "di", "do", "dos", "du", "el", "la", "le",
             "ten", "ter", "van", "von"}
TEXTWIDTH_PT = 7 * 72.27            # "about 7 inches"
SVG_MARGIN_PT = 4                   # white margin around the exact bounding box of the SVG
SVG_PREFIX = "soktable-"            # for the SVG's class names, font names and ids


# ---------------------------------------------------------------------------------------------- helpers
def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def items(value):
    """A consensus code as a list of codes (site.js items(): a JSON list, or one plain value)."""
    s = (value or "").strip()
    if s.startswith("["):
        try:
            parsed = json.loads(s)
            if isinstance(parsed, list):
                return [str(x) for x in parsed]
        except ValueError:
            pass
    return [s] if s else []


def norm(code):
    return re.sub(r"\s+", " ", code.strip().lower())


def themes_of(decision):
    return [t for t in (decision.get("themes_counted_in_paper") or "").split(" | ") if t]


def percent(n, d):
    return (200 * n + d) // (2 * d) if d else None        # rounded half up, integers only


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def nfc(s):
    return " ".join(unicodedata.normalize("NFC", s).split())


def surname(name):
    """Surname of a "First [Middle] Last" name: the last word with the particles before it (Di Martino,
    Van Nortwick, El Hamdani, Al Rahat), or the two-part surname in COMPOUND_SURNAMES."""
    name = nfc(name)
    if SURNAMES_AS_IN_BIBLIOGRAPHY and name in BIBLIOGRAPHY_SURNAMES:
        return BIBLIOGRAPHY_SURNAMES[name]
    if name in COMPOUND_SURNAMES:
        return COMPOUND_SURNAMES[name]
    words = name.split(" ")
    i = len(words) - 1
    while i > 1 and words[i - 1].lower() in PARTICLES:
        i -= 1
    return " ".join(words[i:])


def short_theme(theme, label_in_paper=""):
    """The name printed in the paper (label_in_paper), else a short form of the theme name."""
    if label_in_paper:
        return label_in_paper
    if theme in SHORT:
        return SHORT[theme]
    return re.sub(r"\s*\(e\.g\.,?[^)]*\)\s*$", "", theme).strip()


def display(name, used=None):
    """A name as printed in the table and the notes: DISPLAY corrections, else a capital first letter."""
    if name in DISPLAY:
        if used is not None:
            used[name] = DISPLAY[name]
        return DISPLAY[name]
    if name[:1].islower() and not name[1:2].isupper():
        if used is not None:
            used[name] = name[:1].upper() + name[1:]
        return name[:1].upper() + name[1:]
    return name


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", strip_accents(s).lower()).strip("-")


TEX_SPECIAL = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#",
               "^": r"\textasciicircum{}", "_": r"\_", "%": r"\%", "~": r"\textasciitilde{}",
               "<": r"\textless{}", ">": r"\textgreater{}", "|": r"\textbar{}"}


def tex_url(u):
    """A URL inside a macro argument and a tabular cell: characters that would break it are percent-encoded, % and #
    escaped."""
    s = "".join("%%%02X" % ord(c) if c in ' &~{}\\^"<>|`' else c for c in (u or "").strip())
    return s.replace("%", r"\%").replace("#", r"\#")


def tex(s):
    """UTF-8 text -> LaTeX source (utf8 input, T1 fontenc): the special characters escaped; " -- " is an en dash."""
    s = unicodedata.normalize("NFC", s)
    return "".join(TEX_SPECIAL.get(c, c) for c in s)


def plain(s):
    return s.replace(" -- ", " – ")


def series(parts, conj="and"):
    """a, b and c"""
    parts = list(parts)
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + f" {conj} " + parts[-1]


# ------------------------------------------------------------------------------------------------ model
def load(repo_root):
    root = pathlib.Path(repo_root)
    coded = read_csv(root.joinpath(*CODED))
    decisions = read_csv(root.joinpath(*DECISIONS))
    questions = read_csv(root.joinpath(*QUESTIONS))
    theme_counts = read_csv(root.joinpath(*THEME_COUNTS))
    papers = [p for p in coded if (p.get("appendix_F_number") or "").strip()]
    final = {p["paper_id"] for p in papers}
    dec = {}
    for d in decisions:
        if d["paper_id"] in final:
            dec.setdefault(d["paper_id"], {})[d["question_key"]] = d
    qs = {q["question_key"]: q for q in questions}
    tc = {}
    for t in theme_counts:
        tc.setdefault(t["question_key"], []).append(t)
    return papers, dec, qs, tc


# rows are grouped by the paper's type of study (Table 3); a paper with several types is listed in the first group
# that applies, in this order (the most specific methods first)
METHOD_GROUPS = [
    ("Self-management request (e.g., access)", "Self-management request"),
    ("Mobile app analysis", "Mobile app analysis"),
    ("Website analysis", "Website analysis"),
    ("Document analysis (e.g., privacy policy text)", "Document analysis"),
    ("Tool developed (e.g., automated compliance check)", "Tool developed"),
    ("User study (qualitative or quantitative)", "Qualitative or quantitative work"),
]
OTHER_METHODS = "Other types of study"
# year marks: * a seed paper published before the 2018-2022 window; dagger: coded 2017, published 2018
# (C9222 appeared in the STAST 2017 proceedings, published by ACM in 2018: https://dl.acm.org/doi/proceedings/10.1145/3167996)
PUBLISHED_LATER = {"C9222": 2018}
# Links (all 84 checked on 2026-11-13): a paper's row links to the paper's landing page, the page of the publisher or
# venue with its abstract and PDF (and, at USENIX and NDSS, its slides and video), not to the PDF itself. That is
# https://doi.org/<doi> when the paper has a DOI, else its url (coded_papers.csv, from the paper's bibliography);
# LANDING replaces that link where it leads straight to a PDF or to a reseller. Two links stay PDFs because the venue
# has no page per paper: C5623 (NDSS 2018; its DOI leads to the PDF) and S13 (ConPro 2019). The data are not changed.
LANDING = {
    "C5483": "https://www.ndss-symposium.org/ndss-paper/from-whois-to-whowas-a-large-scale-measurement-study-of-"
             "domain-registration-privacy-under-the-gdpr/",                     # its DOI leads to the PDF
    "C6196": "https://www.usenix.org/conference/soups2021/presentation/kollnig",            # url: the PDF
    "C6493": "https://www.usenix.org/conference/usenixsecurity22/presentation/manandhar",   # url: the PDF
    "C6666": "https://www.usenix.org/conference/usenixsecurity21/presentation/nguyen",      # url: the PDF
    "S3": "https://arxiv.org/abs/1602.01804",      # cited as arXiv:1602.01804; url: a PDF download (GI Digital Library)
    "S7": "https://doi.org/10.1007/978-3-030-29962-0_18",  # ESORICS 2019 chapter; url: a reseller (springerprofessional.de)
    "S8": "https://arxiv.org/abs/1912.00731",      # cited as arXiv:1912.00731; url: the Black Hat white paper (PDF)
    "S11": "https://doi.org/10.1093/idpl/ipy001",  # International Data Privacy Law 8(1); url: the same OUP page
}


def make_rows(papers, dec, warnings, fixes):
    rows = []
    for p in papers:
        pid = p["paper_id"]
        names = [nfc(n) for n in (p.get(AUTHORS) or "").split(";") if n.strip()]
        others = any(n.lower() == "others" for n in names)        # BibTeX "and others"
        names = [n for n in names if n.lower() != "others"]
        if not names:
            warnings.append(f"{pid}: no authors listed; the row is labeled with its paper id")
            names = [pid]
        for i, n in enumerate(names[:2]):                         # the names a label can show
            if n in NAME_FIX:
                fixes[f"{pid}: {n}"] = NAME_FIX[n]
                names[i] = NAME_FIX[n]
        first = surname(names[0])
        if len(names) >= 3 or others:
            label, label_tex = f"{first} et al.", f"{tex(first)} et~al."
        elif len(names) == 2:
            second = surname(names[1])
            label, label_tex = f"{first} and {second}", f"{tex(first)} and {tex(second)}"
        else:
            label, label_tex = first, tex(first)
        ref = (p.get("reference_number_in_paper") or "").strip()
        m = re.fullmatch(r"\[(\d+)\]", ref)
        if not m:
            warnings.append(f"{pid}: reference number {ref!r} is not like [n]")
        code = dec[pid]["years_list"]["consensus_code"]
        years = [norm(x) for x in items(code)]
        year = int(years[0]) if len(years) == 1 and years[0].isdigit() else None
        if year is None:
            warnings.append(f"{pid}: year code {code!r} is not one year")
        vcode = dec[pid]["conference_list"]["consensus_code"]
        venues = [v for v in (norm(x) for x in items(vcode)) if v and v != "--"]
        full = [VENUE.get(v, v) for v in venues]
        short = [VENUE_SHORT.get(n, "") for n in full]
        if not venues or not all(short):
            warnings.append(f"{pid}: venue code {vcode!r} has no short name; printed as coded")
        sort_name = re.sub(r"[^\w ]", "", strip_accents(first)).casefold()
        types = themes_of(dec[pid]["technical_type_of_study"])
        rank = next((i for i, (t, _l) in enumerate(METHOD_GROUPS) if t in types), len(METHOD_GROUPS))
        mark = "*" if (pid.startswith("S") and year is not None and year < 2018) else ("\u2020" if pid in PUBLISHED_LATER else "")
        doi = (p.get("doi") or "").strip()
        link = LANDING.get(pid) or (f"https://doi.org/{doi}" if doi else (p.get("url") or "").strip())
        if not link:
            warnings.append(f"{pid}: no DOI or URL; the row is not linked")
        rows.append({
            "paper_id": pid, "label": f"{label} {ref}", "label_tex": f"{label_tex}~{tex(ref)}", "reference": ref,
            "link": link,
            "ref_no": int(m.group(1)) if m else 10 ** 6,
            "sort": (sort_name, int(m.group(1)) if m else 10 ** 6, pid),
            "year": year, "year_mark": mark, "method_rank": rank,
            "method": METHOD_GROUPS[rank][1] if rank < len(METHOD_GROUPS) else OTHER_METHODS,
            "venue": "/".join(s or v for s, v in zip(short, venues)), "venue_name": "; ".join(full),
            "venue_code": vcode, "appendix_F_number": p["appendix_F_number"].strip(),
        })
    for pid in sorted(set(LANDING) - {r["paper_id"] for r in rows}):
        warnings.append(f"{pid}: has a LANDING link but is not in the final corpus")
    known = sorted({r["year"] for r in rows if r["year"] is not None})
    lo = known[0] if known else None
    for r in rows:
        y = r["year"]
        if y is not None and lo is not None and y <= FIRST_GROUP_END and lo < FIRST_GROUP_END:
            r["year_group"], r["year_group_tex"], r["rank"] = f"{lo}–{FIRST_GROUP_END}", f"{lo}--{FIRST_GROUP_END}", FIRST_GROUP_END
        else:
            r["year_group"] = r["year_group_tex"] = str(y) if y is not None else "?"
            r["rank"] = y if y is not None else 10 ** 6
    size = {}
    for r in rows:
        size[r["method"]] = size.get(r["method"], 0) + 1
    rank = {r["method"]: r["method_rank"] for r in rows}
    order = {m: i for i, m in enumerate(sorted(size, key=lambda m: (m == OTHER_METHODS, -size[m], rank[m])))}
    rows.sort(key=lambda r: (order[r["method"]], r["year"] if r["year"] is not None else 10 ** 6, r["sort"]))
    return rows


def answered_yes(decision, warnings):
    vals = [v for v in (norm(x) for x in items(decision["consensus_code"])) if v and v != "--"]
    if vals == ["yes"]:
        return True
    if not all(v == "no" or v in NONE for v in vals):
        warnings.append(f"{decision['paper_id']}: {decision['question_key']} = {decision['consensus_code']!r} "
                        f"is not yes/no; read as no")
    return False


def names_a_provision(decision):
    """legal_pincites: a provision is named (not a placeholder such as none / no / na / --)."""
    return any(v and v != "--" and v != "no" and v not in NONE for v in (norm(x) for x in items(decision["consensus_code"])))


def thresholds_for(tc):
    out = {}
    for q, themes in tc.items():
        counts = [int(t["n_papers"]) for t in themes if t[THEME] not in NO_COLUMN]
        out[q] = RAISED_MIN_PAPERS if counts and max(counts) >= RAISED_MIN_PAPERS else MIN_PAPERS
    return out


def make_sections(rows, dec, qs, tc, warnings, used_display):
    pids = [r["paper_id"] for r in rows]
    gate_yes = {g: {p for p in pids if answered_yes(dec[p][g], warnings)} for g in sorted(set(GATE.values()))}

    def applies(q):
        return set(gate_yes[GATE[q]]) if q in GATE else set(pids)

    thresholds = thresholds_for(tc)
    marks = iter("abcdefghijklmnopqrstuvwxyz")
    sections = []
    for sec_name, groups in LAYOUT:
        sec = {"name": sec_name, "groups": []}
        for gid, glabel, specs in groups:
            cols = []
            for spec in specs:
                kind, q = spec[0], spec[1]
                info = qs.get(q)
                if q == NOT_CODED or info is None or not (info.get("coded") or "yes").startswith("yes"):
                    raise ValueError(f"{q} is not a coded question of question_set.csv")
                if info["section"] != sec_name:
                    warnings.append(f"{q}: section {info['section']} in question_set.csv, shown under {sec_name}")
                base = {"question": q, "question_label": info["question (Table 2)"], "section": sec_name,
                        "group": gid, "themes": [], "note": None, "label_in_paper": ""}
                if kind == "venue":
                    cols.append(dict(base, key=q, label="Venue", kind="text"))
                elif kind == "yesno":
                    cols.append(dict(base, key=q, label=spec[2], kind="yesno", applies=applies(q),
                                     has={p for p in pids if answered_yes(dec[p][q], warnings)},
                                     note=next(marks) if spec[3:] == ("note",) else None))
                elif kind == "pincite":
                    has = {p for p in pids if names_a_provision(dec[p][q])}
                    themed = {p for p in pids if themes_of(dec[p][q])}
                    if themed != has:
                        warnings.append(f"{q}: {len(has)} papers name a provision, {len(themed)} have themes")
                    cols.append(dict(base, key=q, label=spec[2], kind="yesno", applies=applies(q), has=has))
                elif kind == "law":
                    laws = {}
                    for p in pids:
                        for t in themes_of(dec[p][q]):
                            laws.setdefault(t, set()).add(p)
                    for s, label, theme in LAW_COLUMNS:
                        if theme not in laws:
                            warnings.append(f"{q}: no paper has the law {theme!r}")
                        cols.append(dict(base, key=f"{q}:{s}", label=label, kind="law", themes=[theme],
                                         applies=set(pids), has=set(laws.get(theme, ()))))
                    main = {theme for _, _, theme in LAW_COLUMNS}
                    names = {t: display(t, used_display) for t in laws if t not in main}
                    other = sorted(names, key=lambda t: (-len(laws[t]), names[t].casefold()))
                    cols.append(dict(base, key=f"{q}:other", label=OTHER_LAW_LABEL, kind="other", note=next(marks),
                                     themes=other, counts={t: len(laws[t]) for t in other}, names=names,
                                     applies=set(pids), has=set().union(*(laws[t] for t in other))))
                elif kind == "themes":
                    themes = tc.get(q)
                    if not themes:
                        raise ValueError(f"theme_counts.csv has no themes for {q}")
                    member = {}
                    for p in pids:
                        for t in themes_of(dec[p][q]):
                            member.setdefault(t, set()).add(p)
                    unknown = sorted(set(member) - {t[THEME] for t in themes})
                    if unknown:
                        warnings.append(f"{q}: themes in coding_decisions.csv missing from theme_counts.csv: {unknown}")
                    limit = thresholds[q]
                    shown = [t for t in themes if t[THEME] not in NO_COLUMN]
                    for t in (t for t in shown if int(t["n_papers"]) >= limit):
                        name = short_theme(t[THEME], t["label_in_paper"])
                        cols.append(dict(base, key=f"{q}:{slug(name)}", kind="theme",
                                         label=HEADER.get(t[THEME]) or display(name, used_display),
                                         label_in_paper=t["label_in_paper"], themes=[t[THEME]],
                                         applies=applies(q), has=set(member.get(t[THEME], ())), reference=t))
                    rare = [t for t in shown if int(t["n_papers"]) < limit]
                    if rare and q not in NO_OTHER_COLUMN:
                        names = {t[THEME]: display(short_theme(t[THEME], t["label_in_paper"]), used_display)
                                 for t in rare}
                        rare.sort(key=lambda t: (-int(t["n_papers"]), names[t[THEME]].casefold()))
                        cols.append(dict(base, key=f"{q}:other", label="Other", kind="other", note=next(marks),
                                         themes=[t[THEME] for t in rare],
                                         counts={t[THEME]: int(t["n_papers"]) for t in rare}, names=names,
                                         applies=applies(q),
                                         has=set().union(*(member.get(t[THEME], set()) for t in rare)),
                                         references=rare))
                else:
                    raise ValueError(kind)
            sec["groups"].append({"id": gid, "label": glabel, "columns": cols})
        sections.append(sec)
    return sections, thresholds, gate_yes


def all_columns(sections):
    return [c for sec in sections for g in sec["groups"] for c in g["columns"]]


def multilaw_facts(rows, dec, warnings):
    """The coders' yes/no answer to multiRegulation_paper next to the laws counted in the law columns."""
    yes = {r["paper_id"] for r in rows if answered_yes(dec[r["paper_id"]]["multiRegulation_paper"], warnings)}
    n_laws = {r["paper_id"]: len(set(themes_of(dec[r["paper_id"]]["main_regulations_list"]))) for r in rows}
    by_ref = sorted(rows, key=lambda r: (r["ref_no"], r["paper_id"]))
    return {"yes": len(yes), "more_than_one": sum(n > 1 for n in n_laws.values()),
            "yes_but_one": [r for r in by_ref if r["paper_id"] in yes and n_laws[r["paper_id"]] <= 1],
            "no_but_more": [r for r in by_ref if r["paper_id"] not in yes and n_laws[r["paper_id"]] > 1]}


def count_and_check(rows, sections, dec, tc, gate_yes):
    """Fills the matrix and the summary numbers and checks them against theme_counts.csv."""
    pids = [r["paper_id"] for r in rows]
    matrix = {p: {} for p in pids}
    columns, checks, mismatches = [], [], []
    for c in all_columns(sections):
        entry = {k: c[k] for k in ("key", "label", "question", "question_label", "section", "group", "kind")}
        entry.update(label_in_paper=c["label_in_paper"], themes=list(c["themes"]), note=c["note"], papers=None,
                     denominator=None, percent=None)
        if c["kind"] == "text":
            columns.append(entry)
            continue
        stray = sorted(c["has"] - c["applies"])
        if stray:
            mismatches.append(f"{c['key']}: {', '.join(stray)} have it although the column does not apply to "
                              f"them (gate answered no); shown as filled circles")
        for p in pids:
            matrix[p][c["key"]] = "Y" if p in c["has"] else ("N" if p in c["applies"] else "NA")
        n = sum(matrix[p][c["key"]] == "Y" for p in pids)
        den = sum(matrix[p][c["key"]] != "NA" for p in pids)
        c["n"], c["den"], c["pct"] = n, den, percent(n, den)
        entry.update(papers=n, denominator=den, percent=c["pct"])
        if c["kind"] == "other":
            entry["theme_papers"] = dict(c["counts"])
        if c["kind"] == "theme":
            t = c["reference"]
            ids = {x for x in t["papers"].split("; ") if x}
            printed, data = (t["percent_printed_in_paper"] or "").strip(), (t["percent_from_data"] or "").strip()
            target, source = (printed, "percent printed in the paper") if printed else (data, "percent_from_data")
            problems = []
            if n != int(t["n_papers"]):
                problems.append(f"{n} papers vs n_papers {t['n_papers']}")
            if c["has"] != ids:
                problems.append(f"papers differ (+{sorted(c['has'] - ids)} -{sorted(ids - c['has'])})")
            if den != int(t["denominator"]):
                problems.append(f"denominator {den} vs {t['denominator']}")
            if target and c["pct"] != int(target):
                problems.append(f"{c['pct']}% vs {source} {target}%")
            entry["theme_counts"] = {"n_papers": int(t["n_papers"]), "denominator": int(t["denominator"]),
                                     "percent_printed_in_paper": printed, "percent_from_data": data,
                                     "where_in_paper": t["where_in_paper"], "compared_with": source,
                                     "match": not problems}
            if problems:
                mismatches.append(f"{c['key']}: " + "; ".join(problems))
        elif c["kind"] == "other" and c.get("references"):
            union = set().union(*({x for x in t["papers"].split("; ") if x} for t in c["references"]))
            dens = {int(t["denominator"]) for t in c["references"]}
            entry["theme_counts"] = {"union_of_merged_themes": len(union), "denominator": sorted(dens),
                                     "match": union == c["has"] and dens == {den}}
            if union != c["has"] or dens != {den}:
                mismatches.append(f"{c['key']}: {n} papers / denominator {den}; union of the merged themes in "
                                  f"theme_counts.csv: {len(union)} papers / denominator {sorted(dens)}")
        columns.append(entry)
    # the gates: their yes answers are exactly the denominators of theme_counts.csv
    for q, gate in GATE.items():
        dens = sorted({int(t["denominator"]) for t in tc.get(q, [])})
        line = f"{q}: applies to the {len(gate_yes[gate])} papers with {gate} = yes"
        if dens and dens != [len(gate_yes[gate])]:
            mismatches.append(line + f", but theme_counts.csv says {dens}")
        else:
            checks.append(line + (f" (theme_counts.csv denominator {dens[0]})" if dens else ""))
    for q, themes in tc.items():
        if q not in GATE and {int(t["denominator"]) for t in themes} != {len(pids)}:
            mismatches.append(f"{q}: theme_counts.csv denominator is not {len(pids)}")
    # a theme group without a filled circle = the paper has only N/A / Not mentioned (or no theme) there
    for sec in sections:
        for g in sec["groups"]:
            grouped = ("theme", "other", "law")
            for q in sorted({c["question"] for c in g["columns"] if c["kind"] in grouped}):
                keys = [c["key"] for c in g["columns"] if c["question"] == q and c["kind"] in grouped]
                empty = [p for p in pids if all(matrix[p][k] == "N" for k in keys)]
                covered = set().union(*(c["themes"] for c in g["columns"] if c["question"] == q and c["kind"] in grouped))

                def has_theme(p, q=q, covered=covered):         # a theme that has a column, so a filled circle
                    t = set(themes_of(dec[p][q])) - set(NO_COLUMN)
                    return bool(t & covered) if q in NO_OTHER_COLUMN else bool(t)
                bad = [p for p in empty if has_theme(p)]
                kinds = {}
                for p in empty:
                    kinds.setdefault(" + ".join(sorted(themes_of(dec[p][q]))) or "no theme", []).append(p)
                if bad:
                    mismatches.append(f"{q}: {bad} have no filled circle but have a theme")
                checks.append(f"{q}: {len(empty)} papers without a filled circle in the group: "
                              + ", ".join(f"{len(v)} {k}" for k, v in sorted(kinds.items())) if empty else
                              f"{q}: every paper it applies to has a filled circle in the group")
    return matrix, columns, checks, mismatches


# ------------------------------------------------------------------------------------------------ LaTeX
MACROS = r"""\providecommand\sokY{\CIRCLE}% yes / the paper has this theme
\providecommand\sokN{\textcolor{black!45}{\Circle}}% no / the paper does not have it (the question applies)
\providecommand\sokNA{\textcolor{black!55}{\textendash}}% the question does not apply to the paper
\providecolor{soklink}{HTML}{1F4E8C}% the color of the linked papers
\providecommand\sokLink[2]{\href{#1}{\textcolor{soklink}{#2}}}% a paper, linked to its landing page; needs hyperref
\providecommand\sokIn{\phantom{xxx}}% indent of the paper rows under the heading of their group
\providecommand\sokZ{\rowcolor{black!5}}% light stripe on every second row of a group
\providecommand\sokNoZ{\cellcolor{white}}% keeps the year column free of stripes
\providecommand\sokGap{\cellcolor{white}}% a white gap column (not used at present)
\providecommand\sokSep{\color{black!45}\vrule width .5pt}% between two questions of a section
\providecommand\sokBrk{\cellcolor{black!22}}% the grey column between two sections (General, Technical, Legal, Ethics)
\providecommand\sokSecSep{\color{black!70}\vrule width .4pt}% between two sections without a grey column (none at present)
\providecommand\sokTop{\rule{0pt}{1.1em}}% space under a rule (the rules have no booktabs padding)
\providecommand\sokBot{\rule[-.5em]{0pt}{0pt}}% space above a rule
\providecommand\sokH[1]{\rotatebox{90}{\,#1\,}}% column label, upright (read from the bottom up)
\providecommand\sokG[3]{\rowcolor{black!11}\multicolumn{#1}{l}{\rule{0pt}{1.05em}\textbf{#2}~(\textit{n}\,=\,#3)}}% heading row of a group of papers
\providecommand\sokNote[1]{\textsuperscript{\smash{#1}}}% note mark on a column label
"""

PREAMBLE = r"""\documentclass[border=6pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{newtxtext}
\usepackage{array,booktabs,multirow,graphicx}
\usepackage{xcolor,colortbl}
\usepackage[nointegrals]{wasysym}
\usepackage[hidelinks]{hyperref}"""


# the grey column between two sections (width in pt, plus \tabcolsep on both sides); inside a section the columns are
# side by side, a thin rule (\sokSep) between two questions
GAP_PT, BREAK_PT = 6.0, 8.0
BREAK_AFTER = ("General", "Technical", "Legal")
TABCOLSEP_PT = 0.8


def slot_list(sections):
    """All tabular columns from left to right: year, paper, then the columns of the sections, with a grey column after
    each section of BREAK_AFTER."""
    out = [{"kind": "year", "group": "", "section": ""}, {"kind": "paper", "group": "", "section": ""}]
    for si, sec in enumerate(sections):
        for g in sec["groups"]:
            out += g["columns"]
        if sec["name"] in BREAK_AFTER and si + 1 < len(sections):
            out.append({"kind": "brk", "group": "", "section": ""})
    return out


def column_spec(slots):
    # no @{} at the outer edges: colortbl's stripes reach \tabcolsep beyond the outer columns anyway, so the
    # booktabs rules then end exactly where the stripes end
    spec = []
    for i, s in enumerate(slots):
        if s["kind"] in ("gap", "brk"):
            spec.append(r"p{%.1fpt}" % (GAP_PT if s["kind"] == "gap" else BREAK_PT))
            continue
        spec.append({"year": r"l<{\hspace{3pt}}", "paper": r"l<{\hspace{4pt}}",
                     "text": r"l<{\hspace{2pt}}"}.get(s["kind"], "c"))
        nxt = slots[i + 1] if i + 1 < len(slots) else None
        if s["section"] and nxt and nxt["kind"] not in ("gap", "brk"):
            if nxt["section"] != s["section"]:
                spec.append(r"!{\sokSecSep}")       # a section boundary without a grey column
            elif nxt["group"] != s["group"]:
                spec.append(r"!{\sokSep}")          # the next question of the section
    return "".join(spec) + label_room(slots)


def label_room(slots):
    """The space after the last column for labels that lean over the last columns: none, the labels are upright."""
    return ""

    def width(x):
        return {"gap": GAP_PT, "brk": BREAK_PT}.get(x["kind"], 8.6 - 2 * TABCOLSEP_PT) + 2 * TABCOLSEP_PT
    over = max([0] + [len(s.get("label", "")) * 3.4 * 0.7071 - sum(width(x) for x in slots[i + 1:])
                      for i, s in enumerate(slots) if s["kind"] not in ("year", "paper", "text", "gap", "brk")])
    return r"@{\hspace{%.0fpt}}" % (over + 4) if over > 0 else ""


def key_line(rows):
    """The symbol key under the table (it can go into the caption of the paper)."""
    marks = []
    if any(r["year_mark"] == "*" for r in rows):
        marks.append(r"*~seed paper, published before 2018")
    if any(r["year_mark"] == "\u2020" for r in rows):
        marks.append(r"\textdagger~coded 2017, published 2018")
    return (r"\sokY~yes\quad \sokN~no\quad \sokNA~does not apply" + "".join(r"\quad " + m for m in marks) + r"\par")


def render_tex(rows, sections, thresholds, tc, ml, size_note=""):
    slots = slot_list(sections)
    n_papers = len(rows)
    o = []
    w = o.append
    w("% sok_table.tex: the SoK summary table (one row per paper of the final corpus, one column per thing")
    w("% investigated). Generated by scripts/soktable.py from the released data (data/3_deep_coding, data/4_thematic_analysis);")
    w("% regenerate it rather than edit it by hand.")
    w("%")
    w("% Using it in a paper (pdflatex or latex):")
    w("%  1. Preamble: \\usepackage[T1]{fontenc}, \\usepackage{array,booktabs,multirow,graphicx,xcolor,colortbl},")
    w("%     \\usepackage[nointegrals]{wasysym} (for \\CIRCLE and \\Circle), \\usepackage{hyperref} (the papers are")
    w("%     links to their landing pages), and the lines between BEGIN MACROS and")
    w("%     END MACROS below; restyle the symbols, stripes, separators and struts there.")
    w("%  2. " + (size_note or "The tabular is taller than a text block, so it needs"))
    w("%     a float page of its own, scaled to the text height (tested with IEEEtran and acmart sigconf):")
    w("%       \\begin{table*}[p]\\centering")
    w("%       \\caption{...}\\label{...}")
    w("%       \\resizebox*{!}{\\dimexpr\\textheight-6\\baselineskip\\relax}{%")
    w("%         <the block between BEGIN TABULAR and END TABULAR>}\\par\\smallskip")
    w("%       \\footnotesize <the line between BEGIN KEY and END KEY>")
    w("%       \\end{table*}")
    w("%     Use the starred \\resizebox*: the tabular is centred on its baseline, and the unstarred form would scale")
    w("%     only its upper half to the text height. The 6\\baselineskip leave room for a one-line caption and the")
    w("%     key. If the table then is wider than \\textwidth, use \\resizebox{\\textwidth}{!}{...}; to print it")
    w("%     larger, split the rows into two tabulars on two float pages. In acmart, LaTeX reports harmless font")
    w("%     size substitutions for the wasysym fonts.")
    w("% The rest of this file only makes the stand-alone page (title line, table, key).")
    w(PREAMBLE)
    w("%% BEGIN MACROS")
    w(MACROS)
    w("%% END MACROS")
    w(r"\newsavebox\soktable")
    w(r"\begin{document}")
    w(r"\pagecolor{white}%")
    w(r"\sbox\soktable{%")
    w("%% BEGIN TABULAR")
    w(r"\scriptsize\setlength\tabcolsep{.8pt}%")
    w(r"\begin{tabular}{" + column_spec(slots) + "}")
    w(r"\toprule")
    # the header rows and the body: one cell per slot; a gap column stays empty (white); a grey column is grey from
    # the first group of papers to the bottom rule (not in the header rows)
    def runs(pred_same):
        """slots[2:] as runs of consecutive slots that belong together: [(first index, last index + 1)]"""
        out, i = [], 2
        while i < len(slots):
            j = i + 1
            if slots[i]["kind"] not in ("gap", "brk"):
                while j < len(slots) and slots[j]["kind"] not in ("gap", "brk") and pred_same(slots[i], slots[j]):
                    j += 1
            out.append((i, j))
            i = j
        return out

    def filler(_s):
        return ""
    # header 1: sections (a section's span includes its gap columns)
    cells, rules, i = ["", ""], [], 2
    while i < len(slots):
        if slots[i]["kind"] == "brk":
            cells.append("")
            i += 1
            continue
        j = i
        while j < len(slots) and slots[j]["kind"] != "brk" and slots[j]["section"] == slots[i]["section"]:
            j += 1
        cells.append(r"\multicolumn{%d}{c}{\textbf{%s}}" % (j - i, tex(slots[i]["section"])))
        rules.append(r"\cmidrule(lr){%d-%d}" % (i + 1, j))
        i = j
    w(" & ".join(cells) + r" \\" + "".join(rules))
    # header 2: questions with several columns (no separators in the header rows above the labels)
    glabel = {g["id"]: g["label"] for sec in sections for g in sec["groups"]}
    cells, rules = ["", ""], []
    for i, j in runs(lambda a, b: a["group"] == b["group"]):
        s0 = slots[i]
        if s0["kind"] in ("gap", "brk"):
            cells.append(filler(s0))
        elif glabel.get(s0["group"]) and j - i > 1:
            cells.append(r"\multicolumn{%d}{c}{%s}" % (j - i, tex(glabel[s0["group"]])))
            rules.append(r"\cmidrule(lr){%d-%d}" % (i + 1, j))
        else:
            cells += [r"\multicolumn{1}{%s}{}" % ("l" if c["kind"] == "text" else "c") for c in slots[i:j]]
    w(" & ".join(cells) + r" \\" + "".join(rules))
    # header 3: rotated column labels
    cells, tail = ["Year", "Paper"], label_room(slots)
    for k, s in enumerate(slots[2:], 2):
        if s["kind"] in ("gap", "brk"):
            cells.append(filler(s))
        elif s["kind"] == "text":
            cells.append(r"\multicolumn{1}{l}{%s}" % tex(s["label"]))             # no separator through the labels
        else:                                                                     # no separators through the labels
            cells.append(r"\multicolumn{1}{c%s}{\sokH{%s}}" % (tail if k == len(slots) - 1 else "", tex(s["label"])))
    w(" & ".join(cells) + r" \\")
    w(r"\specialrule{\lightrulewidth}{0pt}{0pt}")
    # body: groups by type of study
    sym = {"Y": r"\sokY", "N": r"\sokN", "NA": r"\sokNA"}
    brks = [k for k, s_ in enumerate(slots) if s_["kind"] == "brk"]
    bounds = [0] + [b for k in brks for b in (k, k + 1)] + [len(slots)]
    groups = []
    for r in rows:
        if not groups or groups[-1][0] != r["method"]:
            groups.append((r["method"], []))
        groups[-1][1].append(r)
    for gi, (glabel_, members) in enumerate(groups):
        w(r"\specialrule{\cmidrulewidth}{0pt}{0pt}" if gi else "%")
        # the heading row of the group: its label over the columns up to the first grey column; the grey columns go on
        parts = []
        for k in range(0, len(bounds) - 1):
            a, b = bounds[k], bounds[k + 1]
            if b - a == 1 and slots[a]["kind"] == "brk":
                parts.append(r"\sokBrk")
            elif not parts:
                parts.append(r"\sokG{%d}{%s}{%d}" % (b - a, tex(glabel_), len(members)))
            else:
                parts.append(r"\multicolumn{%d}{l}{}" % (b - a))
        w("&".join(parts) + r"\\")
        w(r"\specialrule{\cmidrulewidth}{0pt}{0pt}")
        for i, r in enumerate(members):
            striped = i % 2 == 1
            struts = (r"\sokTop{}" if i == 0 else "") + (r"\sokBot{}" if i == len(members) - 1 else "")
            year = (str(r["year"]) if r["year"] is not None else "?") + {"*": "*", "†": r"\textdagger"}.get(r["year_mark"], "")
            cells = [r"\sokIn{}" + struts + year, r"\sokLink{%s}{%s}" % (tex_url(r["link"]), r["label_tex"]) if r["link"] else r["label_tex"]]
            for s_ in slots[2:]:
                if s_["kind"] == "gap":
                    cells.append(r"\sokGap")
                elif s_["kind"] == "brk":
                    cells.append(r"\sokBrk")
                else:
                    cells.append(tex(r["venue"]) if s_["kind"] == "text" else sym[r["cells"][s_["key"]]])
            w((r"\sokZ" if striped else "") + "&".join(cells) + r"\\")
    w(r"\specialrule{\heavyrulewidth}{0pt}{0pt}")
    w(r"\end{tabular}%")
    w("%% END TABULAR")
    w("}%")
    w(r"\typeout{SOKTABLE-SIZE \the\wd\soktable\space\the\ht\soktable\space\the\dp\soktable}%")
    w(r"\begin{minipage}{\wd\soktable}")
    w(r"\raggedright\scriptsize")
    title = (f"The {n_papers} papers of the final corpus by type of study, the largest group first (a paper with several "
             f"types is listed under the most specific one): consensus codes and themes per paper")
    w(r"{\footnotesize\textbf{%s}\par}\vspace{4pt}" % tex(title))
    w(r"\usebox\soktable\par\vspace{4pt}")
    w("%% BEGIN KEY")
    w(key_line(rows))
    w("%% END KEY")
    w(r"\end{minipage}")
    w(r"\end{document}")
    return "\n".join(o) + "\n"


# -------------------------------------------------------------------------------------------- compiling
def find_tool(name):
    hit = shutil.which(name)
    if hit:
        return hit
    for d in ("/Library/TeX/texbin", "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"):
        if (pathlib.Path(d) / name).exists():
            return str(pathlib.Path(d) / name)
    raise FileNotFoundError(f"{name} is not on the PATH")


def find_libgs():
    """Ghostscript's library: dvisvgm needs it for the exact bounding box of the rotated labels."""
    if os.environ.get("LIBGS") and pathlib.Path(os.environ["LIBGS"]).exists():
        return os.environ["LIBGS"]
    gs = shutil.which("gs") or next((p for p in ("/opt/homebrew/bin/gs", "/usr/local/bin/gs") if pathlib.Path(p).exists()), None)
    if gs:
        lib = pathlib.Path(gs).resolve().parent.parent / "lib"
        for name in ("libgs.dylib", "libgs.so", "libgs.so.10", "libgs.so.9"):
            if (lib / name).exists():
                return str(lib / name)
    return None


def run(cmd, cwd, what):
    env = dict(os.environ, SOURCE_DATE_EPOCH="0", FORCE_SOURCE_DATE="1", max_print_line="10000")
    p = subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.stdout.decode("utf-8", "replace")
    if p.returncode:
        raise RuntimeError(f"{what} failed ({p.returncode}):\n{out[-4000:]}")
    return out


def tex_warnings(log, engine):
    found = []
    for line in log.splitlines():
        if re.search(r"Warning|Overfull|Underfull|Missing character|not set up for use", line):
            found.append(f"{engine}: {line.strip()}")
    return found


def namespace_svg(svg):
    """Prefixes dvisvgm's generic class names (f0, f1, ...), font names and the page id, so that the SVG can be
    inlined in a page next to other dvisvgm figures without their styles and subsetted fonts clashing."""
    for fam in sorted(set(re.findall(r"@font-face\{font-family:([^;]+);", svg)), key=len, reverse=True):
        svg = svg.replace(f"font-family:{fam};", f"font-family:{SVG_PREFIX}{fam};")
    svg = re.sub(r"\btext\.f(\d+)\b", rf"text.{SVG_PREFIX}f\1", svg)
    svg = re.sub(r"\bclass='f(\d+)'", rf"class='{SVG_PREFIX}f\1'", svg)
    svg = re.sub(r"\bid='([^']+)'", rf"id='{SVG_PREFIX}\1'", svg)
    svg = re.sub(r"(xlink:href|href)='#([^']+)'", rf"\1='#{SVG_PREFIX}\2'", svg)
    return svg


def compile_svg(source, workdir):
    """latex (dvisvgm graphics/color driver) -> DVI -> dvisvgm. Returns (svg, (wd, ht, dp) in pt, warnings)."""
    wd = pathlib.Path(workdir)
    (wd / "sok_table.tex").write_text(source, encoding="utf-8")
    run([find_tool("latex"), "-interaction=nonstopmode", "-halt-on-error", "-jobname=sok_table",
         r"\PassOptionsToPackage{dvisvgm}{graphics}\PassOptionsToPackage{dvisvgm}{xcolor}\PassOptionsToPackage{hypertex}{hyperref}\input{sok_table.tex}"],
        wd, "latex")
    log = (wd / "sok_table.log").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"SOKTABLE-SIZE ([\d.]+)pt ([\d.]+)pt ([\d.]+)pt", log)
    warnings = tex_warnings(log, "latex")
    cmd = [find_tool("dvisvgm"), "--font-format=woff2", "--cache=none", "--optimize", "--linkmark=none", "--output=sok_table.svg"]
    libgs = find_libgs()
    if libgs:
        cmd += [f"--libgs={libgs}", "--exact-bbox", f"--bbox={SVG_MARGIN_PT}pt"]
    else:
        cmd += ["--bbox=papersize"]
        warnings.append("dvisvgm: no Ghostscript library found; the SVG keeps the 6pt page border")
    out = run(cmd + ["sok_table.dvi"], wd, "dvisvgm")
    warnings += [f"dvisvgm: {x.strip()}" for x in out.splitlines() if re.search(r"(?i)warning|error", x)]
    svg = (wd / "sok_table.svg").read_text(encoding="utf-8")
    svg = re.sub(r"<!-- This file was generated by dvisvgm[^>]*-->\n?", "", svg)
    return namespace_svg(svg), tuple(float(x) for x in m.groups()) if m else None, warnings


def compile_pdf(source, workdir):
    wd = pathlib.Path(workdir)
    (wd / "sok_table.tex").write_text(source, encoding="utf-8")
    run([find_tool("pdflatex"), "-interaction=nonstopmode", "-halt-on-error", "sok_table.tex"], wd, "pdflatex")
    return wd / "sok_table.pdf", tex_warnings((wd / "sok_table.log").read_text(encoding="utf-8", errors="replace"), "pdflatex")


# ------------------------------------------------------------------------------------------------ build
def build(repo_root: pathlib.Path, out_dir: pathlib.Path) -> dict:
    repo_root, out_dir = pathlib.Path(repo_root), pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    warnings, name_fixes, display_fixes = [], {}, {}
    papers, dec, qs, tc = load(repo_root)
    if NOT_CODED in tc:
        raise ValueError("theme_counts.csv lists the conclusion quote; it is not coded and not in the table")
    rows = make_rows(papers, dec, warnings, name_fixes)
    sections, thresholds, gate_yes = make_sections(rows, dec, qs, tc, warnings, display_fixes)
    matrix, columns, checks, mismatches = count_and_check(rows, sections, dec, tc, gate_yes)
    ml = multilaw_facts(rows, dec, warnings)
    for r in rows:
        r["cells"] = matrix[r["paper_id"]]
    source = render_tex(rows, sections, thresholds, tc, ml)
    with tempfile.TemporaryDirectory(prefix=".soktable-", dir=out_dir) as tmp:
        svg, size, compile_warnings = compile_svg(source, tmp)
        if size:      # the size goes into the header comment; the comment does not change the typesetting
            height = size[1] + size[2]
            final = render_tex(rows, sections, thresholds, tc, ml, size_note=(
                f"At full size the tabular is {size[0] / 72.27:.1f} x {height / 72.27:.1f} in "
                f"({size[0]:.0f} x {height:.0f} pt), taller than a text block, so it needs"))
            svg, size, compile_warnings = compile_svg(final, tmp)
            source = final
    (out_dir / "sok_table.tex").write_text(source, encoding="utf-8")
    (out_dir / "sok_table.svg").write_text(svg, encoding="utf-8")
    write_csv(out_dir / "sok_table.csv", rows, columns, matrix)
    m = re.search(r"<svg[^>]*\bwidth='([\d.]+)pt'[^>]*\bheight='([\d.]+)pt'", svg)
    if size and size[0] > TEXTWIDTH_PT * 1.02:
        warnings.append(f"the tabular is {size[0] / 72.27:.2f} in wide at \\scriptsize, more than about 7 in; no "
                        f"theme threshold up to the cap of {THRESHOLD_CAP} reaches 7 in (used: {RAISED_MIN_PAPERS})")
    return {
        "columns": columns,
        "rows": [{k: r[k] for k in ("paper_id", "label", "reference", "year", "year_group", "venue", "venue_name",
                                    "venue_code", "appendix_F_number", "link")} for r in rows],
        "matrix": matrix,
        "size_pt": {"tabular": {"width": round(size[0], 2), "height": round(size[1] + size[2], 2)} if size else None,
                    "svg": {"width": float(m.group(1)), "height": float(m.group(2)),
                            "margin_around_exact_bbox": SVG_MARGIN_PT} if m else None},
        "thresholds": {"min_papers": MIN_PAPERS, "raised_to": RAISED_MIN_PAPERS, "cap": THRESHOLD_CAP,
                       "per_question": thresholds},
        "display_fixes": {"author_names": name_fixes, "theme_names": dict(sorted(display_fixes.items())),
                          "column_labels": {c["label_in_paper"]: c["label"] for c in columns
                                            if c["label_in_paper"] and c["label"] != c["label_in_paper"]}},
        "multi_law": {"yes": ml["yes"], "more_than_one_law": ml["more_than_one"],
                      "yes_but_one_law": [r["paper_id"] for r in ml["yes_but_one"]],
                      "no_but_more_than_one_law": [r["paper_id"] for r in ml["no_but_more"]]},
        "checks": checks,
        "mismatches": mismatches,
        "warnings": warnings + compile_warnings,
    }


def write_csv(path, rows, columns, matrix):
    """The table as data, in the table's order (rows grouped by type of study, then year)."""
    sym = [c for c in columns if c["kind"] != "text"]
    word = {"Y": "yes", "N": "no", "NA": "n/a"}
    head = ["paper_id", "appendix_F_number", "paper", "venue", "year", "year_mark", "type_of_study_group"]
    head += [f"{c['question_label']}: {c['label']}" for c in sym]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        for r in rows:
            w.writerow([r["paper_id"], r["appendix_F_number"], r["label"], r["venue"], r["year"] if r["year"] is not None else "",
                        r["year_mark"], r["method"]] + [word[matrix[r["paper_id"]][c["key"]]] for c in sym])


def find_repo(start):
    for d in (start, *start.parents):
        if d.joinpath(*CODED).exists():
            return d
    return None


def main(argv):
    repo = out = None
    args = list(argv)
    while args:
        a = args.pop(0)
        if a in ("--repo", "--out") and args:
            if a == "--repo":
                repo = pathlib.Path(args.pop(0))
            else:
                out = pathlib.Path(args.pop(0))
        else:
            sys.exit(f"usage: python3 -I {pathlib.Path(__file__).name} [--repo REPO_ROOT] [--out DIR]")
    repo = repo or find_repo(pathlib.Path.cwd().resolve()) or find_repo(pathlib.Path(__file__).resolve().parent)
    if repo is None:
        sys.exit("no repository with data/3_deep_coding/coded_papers.csv found; pass --repo")
    out = out or pathlib.Path("out")
    result = build(repo, out)
    (out / "matrix.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix=".soktable-", dir=out) as tmp:      # review previews only
        pdf, pdf_warnings = compile_pdf((out / "sok_table.tex").read_text(encoding="utf-8"), tmp)
        shutil.copyfile(pdf, out / "sok_table.pdf")
        run([find_tool("pdftoppm"), "-r", "200", "-png", "-singlefile", str(pdf), str(pathlib.Path(tmp) / "p")],
            tmp, "pdftoppm")
        shutil.copyfile(pathlib.Path(tmp) / "p.png", out / "sok_table.png")
    for x in result["warnings"] + pdf_warnings:
        print("warning:", x)
    for x in result["mismatches"]:
        print("MISMATCH:", x)
    t = result["size_pt"]["tabular"]
    print(f"{sum(c['kind'] != 'text' for c in result['columns'])} symbol columns, {len(result['rows'])} rows; "
          f"tabular {t['width']:.1f} x {t['height']:.1f} pt; {len(result['mismatches'])} mismatches; "
          f"wrote {out}/sok_table.tex, .svg, .csv, .pdf, .png and matrix.json")


if __name__ == "__main__":
    main(sys.argv[1:])
