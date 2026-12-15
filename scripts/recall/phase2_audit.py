#!/usr/bin/env python3
"""
phase2_audit.py -- a read-only audit of the Phase 2 papers downloaded so far (plain Python 3.6+, standard library).

  python3 -I -B phase2_audit.py                        # on the laptop: a short summary, then where the report is
  python3 -I -B phase2_audit.py --allow-seed-special   # the same, but a seed_special paper in the sample is a NOTE

It changes nothing. It reads recall/data_phase_two/, claude-misc/text_cache/, the Phase 2 ledgers (phase2_manifest.csv,
phase2_batches.csv, phase2_skipped.csv, phase2_download_log.csv, phase2_sample_order.csv), the file names in
phase2_set_aside/, the seed folders, phase2_docling_env.txt and the culling table ("- release/repo/data/2_culling/
culling_decisions.csv"), and writes only its own report, into claude-misc/phase2_audit/ (sync_check.py uploads the
files straight in claude-misc/ and text_cache/, not this folder):
  audit_<YYYY-MM-DD_HHMMSS>.txt          the full report (the time in the name is UTC, like the ledgers)
  audit_<YYYY-MM-DD_HHMMSS>_papers.csv   one line per downloaded paper: what was checked and what was found
It can run while phase2_download.py is downloading: it takes the ledgers when they stand still (the download rewrites
them every 25 papers), tolerates a half-written last line of the log, and reports what the running download has not
written down yet (the open batch) apart, as IN PROGRESS, not as a discrepancy.

WHAT IS CHECKED, for every PDF in data_phase_two/ and every row of phase2_manifest.csv
  (1) files <-> manifest: <unique_id>.pdf has a manifest row with that unique_id ("paper number" = the culling
      table's cart_id: paper_id "C3598" -> "3598"), and every manifest row of a complete batch has its file. The
      download's hidden .<id>.part files are downloads in progress.
  (2) the file: its SHA-256 is the manifest's and the download log's (its newest 'saved' line, with the manifest's
      source and URL); it is a PDF (%PDF- in its first 1,024 bytes). The manifest records no byte size: the size is
      in the per-paper CSV, and the cached text of the file must have the manifest's pages and words.
  (3) the culling table: the unique_id is a record; the paper is in the double "not relevant" pool, re-derived here
      (not taken from the download script): every record of the paper -- joined by duplicate_group, DOI or title --
      has round 1 "all voters: not relevant", final decision "not relevant (round 1 agreement)", votes from two or
      more coders that are all "not relevant", and was not sent to deep coding; it stands at its manifest place of
      phase2_sample_order.csv; the manifest's title, DOI, venue and year are the record's (compared without case,
      spaces and punctuation; the DOI may be another record's of the same paper, as in the download script).
  (4) the text: text_cache/<sha256>.json exists, is the text of this file, was read by Docling (extractor_version
      docling-1), meets the readability minimums (2+ pages, 1,500+ words, no hidden-text page), and plausibly is the
      paper: score 1.0 = the whole title as one phrase on one of the first 3 pages (doubled letters may be read as
      one: a lost ligature); otherwise score = the share of the title's words on its best first page, a WEAK match
      (listed, not a discrepancy) if that share is 0.75 or more or the DOI is printed on the first pages, else a
      discrepancy. The download script's own title_match (manifest) must be 0.90 or more.
  (5) no paper of the sample is a seed paper -- the PDFs in recall/seed_few_shot_examples/, seed_phase_one_test/ and
      seed_special/: the same file (SHA-256), or the same paper (the culling record a seed is: the record of its file
      name if that record's title is on its first pages, a record whose title is the seed's own title line, or whose
      DOI is printed on its first page with its title; records of one paper count together) -- and no paper is in
      the sample twice (unique_id, file, records of one paper, DOI or title). A seed paper still in the pool order
      but not downloaded yet is a NOTE (seed_special) or a discrepancy (the other seeds are left out of the pool).
  (6) sources: every PDF came from the publisher's or the venue's own site (OFFICIAL_HOSTS, by the route that found
      it), never arXiv; no file is one of the non-official copies the log recorded earlier (the OpenAlex copies
      removed on 2026-12-08); page 1 of the text carries no arXiv stamp.
  (7) the batches (phase2_batches.csv): each complete batch starts right after the one before and begins and ends
      with the papers it recorded; every place of its stretch of the order is saved (manifest) or skipped
      (phase2_skipped.csv), never both and never neither; saved + skipped = the places covered; the counts are those
      of phase2_batches.csv; saved = the batch size (+ papers that joined later). The open batch is shown as it stands.
  (8) code provenance: the SHA-256 of phase2_download.py, pdf_text.py and phase2_docling_env.txt now, against the files
      the newest download run was started with (EXPECTED_CODE: the retry of 2026-12-10 16:56 UTC; the run before it
      is in FIRST_RUN_CODE), and their modification times against the time that run started (or the newest batches
      were opened, if later); the Docling versions recorded with each text against those phase2_docling_env.txt
      pins.

Exit code: 0 = no discrepancy, 1 = at least one DISCREPANCY, 2 = the audit could not run (a file it reads is missing).
No regular expressions and no packages outside the standard library; valid Python 3.6.
"""

import argparse
import csv
import datetime
import hashlib
import html
import io
import itertools
import json
import os
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent              # recall/claude-misc
RECALL = HERE.parent                                # recall/
PROJECT = RECALL.parent
CULLING_CSV = PROJECT / "- release" / "repo" / "data" / "2_culling" / "culling_decisions.csv"
PDF_DIR = RECALL / "data_phase_two"
CACHE_DIR = HERE / "text_cache"
MANIFEST = HERE / "phase2_manifest.csv"
BATCHES = HERE / "phase2_batches.csv"
SKIPPED = HERE / "phase2_skipped.csv"
LOG = HERE / "phase2_download_log.csv"
ORDER = HERE / "phase2_sample_order.csv"
SET_ASIDE = HERE / "phase2_set_aside"
ENV_FILE = HERE / "phase2_docling_env.txt"
OUT_DIR = HERE / "phase2_audit"
SEED_ROOTS = ["seed_few_shot_examples", "seed_phase_one_test", "seed_special"]   # every PDF under these
SPECIAL = "seed_special"

# The files the running download (phase2_download.py --batches 9, started 2026-12-10 04:45 UTC) was started with: their
# full SHA-256, read on 2026-12-10 from the files, which were last modified on 2026-12-09 (05:14 UTC or earlier), before
# that start. The start values first quoted for them were abbreviated: 6b3eca2c...b42829, a1dadf3f...6aa6e7 and
# d8734465...d274d1. The files agree with them in all digits shown but the 6th from the end of the last two (4aa6e7,
# b274d1): a changed file could not keep the other 13, so those two quoted digits are taken as typos.
FIRST_RUN_CODE = [("phase2_download.py", "6b3eca2c5479122f593630814f9f253c1a7ee00c8ed0362232a614b254b42829"),
                  ("pdf_text.py", "a1dadf3fcfdbc9ff6cf83243430385ea481178a102e239f8d6f5ef07744aa6e7"),
                  ("phase2_docling_env.txt", "d873446505a17d8a13e83424c083c43184cc2f873cecbde4a4f911f31db274d1")]
# The download runs since then all ran phase2_download.py as changed on the afternoon of 2026-12-10 (last modified
# 16:37:59 UTC: a batch is not complete while papers of it wait on a temporary failure; --retry-paper;
# --settle-temporary), with pdf_text.py and phase2_docling_env.txt the files above, unchanged: the retry after batch 6
# was set back to open (--retry-temporary --retry-paper 1001,2550; log lines 16:56:24-17:27:44, stopped by hand
# before the audit of 17:38:08), then on the evening of 2026-12-10 --max-tries 320 (launched 19:56:12 UTC, log
# lines 19:59:37-20:00:50: the 22 papers set aside, downloaded again; its last output 20:00:51) and the newest,
# --retry-temporary --max-tries 300
# (launched 20:01:43 UTC, log lines 20:05:25-20:19:47: batch 6's ACM papers until dl.acm.org refused again; its last
# output 20:19:54). The launch times are when each run's output file was created. NEWEST_RUN is the newest run's
# launch, to the minute.
NEWEST_RUN = "2026-12-10 20:01:00"
EXPECTED_CODE = [("phase2_download.py", "bebd542f92a6c2620a9bc836cf0d291b37a246df8010397256c19d5a4e019dd3"),
                 ("pdf_text.py", "a1dadf3fcfdbc9ff6cf83243430385ea481178a102e239f8d6f5ef07744aa6e7"),
                 ("phase2_docling_env.txt", "d873446505a17d8a13e83424c083c43184cc2f873cecbde4a4f911f31db274d1")]
DOCLING_PACKAGES = ["docling", "docling-core", "docling-parse", "docling-ibm-models"]

NO = "no, not relevant"                              # the manifest's ground truth
ROUND1_NO = "all voters: not relevant"
FINAL_NO = "not relevant (round 1 agreement)"
VOTE_NO = "not relevant"
COMPLETE = "complete"
BY_HAND = "added by hand"
EXTRACTOR_VERSION = "docling-1"

# The publishers' and venues' own hosts (the policy of phase2_download.py: official sources only) and the routes of the
# download script that may serve a PDF from them. Anything else -- arXiv, repositories, other copies -- is reported.
OFFICIAL_HOSTS = {
    "dl.acm.org": "ACM Digital Library",
    "petsymposium.org": "PoPETs", "www.petsymposium.org": "PoPETs",
    "www.usenix.org": "USENIX", "usenix.org": "USENIX", "files.usenix.org": "USENIX",
    "www.ndss-symposium.org": "NDSS", "ndss-symposium.org": "NDSS",
    "policyreview.info": "Internet Policy Review", "www.policyreview.info": "Internet Policy Review",
    "sciendo.com": "Sciendo", "www.sciendo.com": "Sciendo", "content.sciendo.com": "Sciendo",
    "www.degruyter.com": "De Gruyter", "degruyter.com": "De Gruyter",
    "www.jair.org": "JAIR", "jair.org": "JAIR",
    "link.springer.com": "Springer",
    "direct.mit.edu": "MIT Press",
    "www.vldb.org": "VLDB", "vldb.org": "VLDB",
}
ROUTE_HOSTS = {
    "ACM DL": {"dl.acm.org"},
    "PoPETs site": {"petsymposium.org", "www.petsymposium.org"},
    "venue page": {"www.usenix.org", "usenix.org", "files.usenix.org", "www.ndss-symposium.org", "ndss-symposium.org"},
    "publisher page (DOI)": set(OFFICIAL_HOSTS),
}

READ_MIN_PAGES, READ_MIN_WORDS = 2, 1500             # the readability minimums of pdf_text.py
DOWNLOAD_MIN_TITLE_MATCH = 0.90                      # pdf_text.py's min_title_match
TITLE_PAGES = 3                                      # "near the start": the title is on one of the first 3 pages
LATE_TITLE_PAGES = 5                                 # found only on page 4 or 5 (after front matter): WEAK
MIN_WORD_SHARE = 0.75                                # a WEAK match needs this share of the title's words
SEED_TOP = 1000                                      # "the top of a page" for finding which record a seed PDF is
STOPWORDS = frozenset("""a about after all also an and any are as at be been being between both but by can could did
do does for from had has have how if in into is it its may might more most must no nor not of on or our over own same
should so some such than that the their them then there these they this those through to too under until up upon us
very via was we were what when where whether which while who whom why will with within without would yet you your
""".split())
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")

DISC, PROG, WEAK, NOTE = "DISCREPANCY", "IN PROGRESS", "WEAK MATCH", "NOTE"
CHECKS = [("1", "files <-> manifest"),
          ("2", "file sha256 / size = manifest and log"),
          ("3", "culling record, pool, title / DOI"),
          ("4", "cached text: exists, readable, is the paper"),
          ("5", "seed papers and duplicates"),
          ("6", "sources: official hosts only, never arXiv"),
          ("7", "batches"),
          ("8", "code provenance")]
CSV_COLUMNS = ["paper number", "batch", "order", "status", "findings", "title", "doi", "in data_phase_two",
               "in manifest", "file bytes", "file sha256", "sha256 = manifest", "sha256 = download log", "is a PDF",
               "culling record", "pool rule", "records of the paper", "title = culling", "doi = culling",
               "venue/year = culling", "at its place in the order", "text cache", "pages (text / manifest)",
               "words (text / manifest)", "extractor", "title check", "title score", "title phrase page",
               "title word share", "doi in text", "download title_match", "source", "pdf host", "official host",
               "seed overlap", "duplicate"]


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  small helpers (plain string methods, no regular expressions)
# ══════════════════════════════════════════════════════════════════════════════════════════════

_SEP = dict((i, " ") for i in range(128) if not chr(i).isalnum())    # ASCII punctuation and spaces -> one space


def ascii_fold(s):
    """NFKD, then only ASCII kept, lower case: accents removed, 'ﬁ' -> 'fi', other scripts dropped."""
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii").lower()


def words_of(s):
    """The ASCII words (letters and digits) of a text, lower case: "Privacy-Preserving Ad" -> privacy preserving ad."""
    return ascii_fold(s).translate(_SEP).split()


def alnum(s):
    return "".join(words_of(s))


def collapse(s):
    """Runs of one character made one: a lost ligature ('Diferences' for 'Differences') still matches."""
    return "".join(k for k, _ in itertools.groupby(s))


def norm_text(s):
    """For comparing two copies of a field: case, spaces and punctuation ignored (letters of any script kept)."""
    s = unicodedata.normalize("NFKC", html.unescape(s or "")).casefold()
    return "".join(ch for ch in s if ch.isalnum())


def norm_doi(d):
    """A DOI without 'https://doi.org/', 'doi:' and a trailing '/' or '.', lower case."""
    d = (d or "").strip().lower()
    for p in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/"):
        if d.startswith(p):
            d = d[len(p):]
            break
    else:
        if d.startswith("doi:"):
            d = d[4:].lstrip()
    return d.rstrip("/.")


def link_title(t):
    """A title that joins records of one paper: letters and digits only, 25 or more of them (as phase2_download.py)."""
    t = alnum(html.unescape(t or ""))
    return t if len(t) >= 25 else ""


def to_int(s):
    try:
        return int(str(s).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def to_float(s):
    try:
        return float(str(s).strip())
    except (TypeError, ValueError):
        return None


def id_key(p):
    return (0, int(p), "") if p.isdigit() else (1, 0, p)


def fmt(n):
    return format(n, ",")


def short(sha):
    return (sha[:8] + "..." + sha[-6:]) if len(sha) > 14 else sha


def host_of(url):
    try:
        return (urlsplit((url or "").strip()).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)


def utc_of_mtime(path):
    try:
        t = os.stat(str(path)).st_mtime
    except OSError:
        return "?"
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def sha256_file(path):
    """(sha256, bytes, is a PDF: '%PDF-' in the first 1,024 bytes)."""
    h = hashlib.sha256()
    size, head = 0, None
    with open(str(path), "rb") as f:
        while True:
            block = f.read(1 << 20)
            if not block:
                break
            if head is None:
                head = block[:1024]
            h.update(block)
            size += len(block)
    return h.hexdigest(), size, b"%PDF-" in (head or b"")


def read_csv(path):
    with open(str(path), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_growing_csv(path):
    """A CSV that another program appends to: only up to its last complete line (a half-written last line is left
    out), and rows that lack their last column are dropped. Returns (rows, bytes left out)."""
    with open(str(path), "rb") as f:
        data = f.read()
    cut = data.rfind(b"\n")
    left = len(data) - (cut + 1)
    text = data[:cut + 1].decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    last = reader.fieldnames[-1] if reader.fieldnames else None
    rows = [r for r in reader if last is None or r.get(last) is not None]
    return rows, left


def count_words(pages):
    """Words as pdf_text.py counts them for the manifest: whitespace-separated tokens (after NFKC) that hold a letter
    or a digit."""
    text = unicodedata.normalize("NFKC", "\n".join(pages))
    return sum(1 for tok in text.split() if tok.isalnum() or any(ch.isalnum() for ch in tok))


def first_heading(pages):
    """The first line of page 1 (Docling writes the title as a '## ' heading), for the list of weak matches."""
    for line in (pages[0] if pages else "").split("\n"):
        line = line.strip().lstrip("#").strip()
        if line:
            return line[:110]
    return ""


def title_check(title, pages, doi):
    """How plausibly these pages are the paper with this title. verdict: 'match' (the whole title as one phrase on one
    of the first TITLE_PAGES pages: score 1.0), 'weak' (not so, but the share of its words on its best first page is
    MIN_WORD_SHARE or more, or the DOI is on the first pages, or the phrase is on page 4-5; score = that share) or
    'mismatch'. Also: the page and place (in letters and digits) where the phrase starts, and the DOI found or not."""
    res = {"verdict": "", "score": 0.0, "phrase_page": 0, "how": "", "offset": -1, "share": 0.0, "doi_found": False}
    head = "".join(ascii_fold("\n".join(pages[:TITLE_PAGES])).split())
    d = norm_doi(doi)
    res["doi_found"] = bool(d) and d in head
    tw = words_of(html.unescape(title or ""))
    t = "".join(tw)
    if len(t) < 8:
        res.update(verdict="weak", how="title too short to check")
        return res
    content = sorted(set(w for w in tw if w not in STOPWORDS)) or sorted(set(tw))
    tc = collapse(t)
    for i, page in enumerate(pages[:LATE_TITLE_PAGES]):
        pw = words_of(page)
        s = "".join(pw)
        if not res["phrase_page"]:
            k, how = s.find(t), "exact"
            if k < 0:
                k, how = collapse(s).find(tc), "doubled letters read as one"
            if k >= 0:
                res.update(phrase_page=i + 1, how=how, offset=k)
        if i < TITLE_PAGES:
            have = set(pw)
            have.update(collapse(w) for w in pw)
            share = sum(1 for w in content if w in have or collapse(w) in have) / float(len(content))
            res["share"] = max(res["share"], round(share, 3))
    if res["phrase_page"] and res["phrase_page"] <= TITLE_PAGES:
        res.update(verdict="match", score=1.0)
    else:
        res["score"] = res["share"]
        weak = res["share"] >= MIN_WORD_SHARE or res["doi_found"] or res["phrase_page"]
        res["verdict"] = "weak" if weak else "mismatch"
    return res


def page_dois(text):
    """The DOIs printed in a text ('https://doi.org/10.1145/3460120.3484792' -> '10.1145/3460120.3484792'), lower
    case, without trailing punctuation."""
    out, low = set(), text.lower()
    i = low.find("10.")
    while i != -1:
        j = i + 3
        while j < len(low) and low[j].isdigit():
            j += 1
        if (i == 0 or not low[i - 1].isalnum()) and 4 <= j - i - 3 <= 9 and j < len(low) and low[j] == "/":
            k = j + 1
            while k < len(low) and not low[k].isspace() and low[k] not in "\"'<>()[]{}|":
                k += 1
            doi = low[i:k].rstrip(".,;:")
            if len(doi) > j + 1 - i:
                out.add(doi)
        i = low.find("10.", i + 1)
    return out


def _arxiv_id(s):
    """'1802.02744v2', '2106.04974' (arXiv ids since 2007) or 'cs/0112017v1', 'math.co/0112017' (older ids)."""
    base = s
    k = s.rfind("v")
    if k > 0 and s[k + 1:].isdigit():
        base = s[:k]
    if "/" in base:
        arch, _, num = base.partition("/")
        return len(num) == 7 and num.isdigit() and bool(arch) and all(ch.isalpha() or ch in "-." for ch in arch)
    yymm, dot, num = base.partition(".")
    return dot == "." and len(yymm) == 4 and yymm.isdigit() and len(num) in (4, 5) and num.isdigit()


def arxiv_stamp(text):
    """The stamp arXiv prints on page 1 ('arXiv:1802.02744v2 [cs.CR] 7 Feb 2018'), or ''. A mention of arXiv (a
    citation, 'the full version is on arXiv') is not a stamp."""
    low = text.lower()
    i = low.find("arxiv:")
    while i != -1:
        k = i + 6
        while k < len(low) and low[k] == " ":
            k += 1
        m = k
        while m < len(low) and (low[m].isalnum() or low[m] in "./-"):
            m += 1
        rest = low[m:m + 60].split()
        if _arxiv_id(low[k:m]) and rest and rest[0].startswith("["):
            j = 0
            while j < len(rest) and "]" not in rest[j]:
                j += 1
            tail = rest[j + 1:j + 4]
            if len(tail) == 3 and tail[0].isdigit() and tail[1][:3] in MONTHS and tail[2][:4].isdigit():
                return " ".join(text[i:m + 60].split())[:70]
        i = low.find("arxiv:", i + 1)
    return ""


def parse_extractor(s):
    """'docling 2.157.0, docling-core 2.110.0, ...' -> {'docling': '2.157.0', 'docling-core': '2.110.0', ...}."""
    out = {}
    for part in (s or "").split(","):
        name, _, ver = part.strip().partition(" ")
        if name and ver.strip():
            out[name.strip().lower()] = ver.strip()
    return out


def env_pins(path):
    """name -> version of the 'name==version' lines of a pip freeze file."""
    pins = {}
    with open(str(path), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            name, sep, ver = line.partition("==")
            if sep:
                pins[name.strip().lower()] = ver.strip()
    return pins


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  the culling table: records of one paper, the pool rule
# ══════════════════════════════════════════════════════════════════════════════════════════════

def link_records(rows):
    """cart_id -> all records of the same paper (a tuple of ids, sorted): joined by the culling tool's duplicate_group,
    by DOI or by title (25+ letters and digits). Written here again, not imported, so the audit does not trust the
    code it audits."""
    parent = dict((r["cart_id"], r["cart_id"]) for r in rows)

    def find(x):
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    def join(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            if int(ra) < int(rb):
                parent[rb] = ra
            else:
                parent[ra] = rb

    first = {}
    for r in rows:
        cid = r["cart_id"]
        for m in (r.get("duplicate_group") or "").split("-"):
            m = m.strip()
            if m.startswith("C"):
                m = m[1:]
            if m and m in parent:
                join(cid, m)
        for key in (("doi", norm_doi(r.get("doi"))), ("title", link_title(r.get("title")))):
            if key[1]:
                if key in first:
                    join(cid, first[key])
                else:
                    first[key] = cid
    groups = {}
    for cid in parent:
        groups.setdefault(find(cid), []).append(cid)
    out = {}
    for members in groups.values():
        t = tuple(sorted(members, key=int))
        for cid in members:
            out[cid] = t
    return out


def parse_votes(v):
    """'Coder A: not relevant; Coder B: not relevant' -> [('Coder A', 'not relevant'), ...]. A part that is not
    'Coder <x>: <verdict>' gives ('?', '')."""
    out = []
    for part in (v or "").split(";"):
        part = part.strip()
        if not part:
            continue
        coder, sep, verdict = part.partition(":")
        coder = coder.strip()
        if not sep or not coder.startswith("Coder ") or len(coder) < 7:
            out.append(("?", ""))
        else:
            out.append((coder, verdict.strip()))
    return out


def pool_problems(members):
    """[] if every record of the paper meets the pool rule, else what fails (counts and categories only: no vote
    text and no note of the culling table is copied)."""
    probs = []
    for m in members:
        cid = m["cart_id"]
        if (m.get("round1_outcome") or "").strip() != ROUND1_NO:
            probs.append("record %s: round 1 is '%s', not '%s'" % (cid, (m.get("round1_outcome") or "").strip(),
                                                                   ROUND1_NO))
        if (m.get("final_culling_decision") or "").strip() != FINAL_NO:
            probs.append("record %s: final decision is '%s', not '%s'"
                         % (cid, (m.get("final_culling_decision") or "").strip(), FINAL_NO))
        if (m.get("advanced_to_deep_coding") or "").strip():
            probs.append("record %s: sent to deep coding" % cid)
    votes = [cv for m in members for cv in parse_votes(m.get("votes"))]
    if any(c == "?" for c, _ in votes):
        probs.append("a vote that cannot be read")
    coders = set(c for c, _ in votes if c != "?")
    if len(coders) < 2:
        probs.append("votes from %d coder(s), not from two or more" % len(coders))
    other = sum(1 for c, v in votes if c != "?" and v != VOTE_NO)
    if other:
        probs.append("%d vote(s) other than '%s'" % (other, VOTE_NO))
    return probs


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  the ledgers
# ══════════════════════════════════════════════════════════════════════════════════════════════

def file_state(paths):
    out = []
    for p in paths:
        try:
            st = os.stat(str(p))
            out.append((st.st_size, st.st_mtime_ns))
        except OSError:
            out.append(None)
    return out


def parse_batches(rows):
    out = []
    for r in rows:
        out.append({"batch": (r.get("batch") or "").strip(), "size": to_int(r.get("size")),
                    "status": (r.get("status") or "").strip(), "first": to_int(r.get("first order")),
                    "last": to_int(r.get("last order")), "first paper": (r.get("first paper") or "").strip(),
                    "last paper": (r.get("last paper") or "").strip(), "saved": to_int(r.get("saved")),
                    "joined": to_int(r.get("joined later")) or 0, "skipped": to_int(r.get("skipped")),
                    "opened": (r.get("opened (UTC)") or "").strip(),
                    "complete": (r.get("complete (UTC)") or "").strip()})
    return out


def complete_counts_agree(batch_rows, manifest, skipped):
    """The saved and skipped counts of the complete batches in phase2_batches.csv are those of the manifest and of
    phase2_skipped.csv (an open batch may differ by a paper or two: the download writes the files one after another
    while it goes on)."""
    saved, skip = {}, {}
    for r in manifest:
        b = (r.get("batch") or "").strip()
        saved[b] = saved.get(b, 0) + 1
    for r in skipped:
        b = (r.get("batch") or "").strip()
        skip[b] = skip.get(b, 0) + 1
    for b in parse_batches(batch_rows):
        if b["status"] == COMPLETE and (b["saved"] != saved.get(b["batch"], 0) or
                                        b["skipped"] != skip.get(b["batch"], 0)):
            return False
    return True


def snapshot_ledgers(tries=12, pause=5.0):
    """phase2_batches.csv, phase2_manifest.csv and phase2_skipped.csv as one snapshot: read while none of them
    changes (the download rewrites them every 25 papers; phase2_skipped.csv in place, last) and only if the counts
    of the complete batches agree. Returns (batch rows, manifest rows, skipped rows, tries, steady?)."""
    paths = [BATCHES, MANIFEST, SKIPPED]
    last = None
    for attempt in range(1, tries + 1):
        before = file_state(paths)
        try:
            got = (read_csv(BATCHES), read_csv(MANIFEST), read_csv(SKIPPED))
        except (OSError, csv.Error, UnicodeDecodeError, ValueError):
            got = None
        after = file_state(paths)
        if got is not None:
            last = got
            if before == after and complete_counts_agree(*got):
                return got + (attempt, True)
        if attempt < tries:
            time.sleep(pause)
    if last is None:
        return None
    return last + (tries, False)


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  the audit
# ══════════════════════════════════════════════════════════════════════════════════════════════

class Audit(object):
    def __init__(self):
        self.items = []                    # (level, check, paper, text)
        self.papers = {}                   # unique_id -> its line of the per-paper CSV
        self.facts = {}                    # check -> what was found (for the report)

    def add(self, level, check, pid, text):
        self.items.append((level, check, pid or "", text))
        if pid and pid in self.papers:
            self.papers[pid]["findings"].append("%s (%s): %s" % (level, check, text))

    def fact(self, check, text):
        self.facts.setdefault(check, []).append(text)

    def count(self, level, check=None):
        return sum(1 for lv, ck, _, _ in self.items if lv == level and (check is None or ck == check))

    def of(self, level, check):
        return [(pid, text) for lv, ck, pid, text in self.items if lv == level and ck == check]


def new_row(pid):
    row = dict((c, "") for c in CSV_COLUMNS)
    row["paper number"] = pid
    row["findings"] = []
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--allow-seed-special", action="store_true",
                    help="a paper of the sample that is a seed_special paper is a NOTE, not a discrepancy "
                         "(README_relevance.md: the 2 seed_special papers stay in the Phase 2 pool on purpose)")
    ap.add_argument("--out-dir", default=str(OUT_DIR), help="where the report and the CSV go (default: %(default)s)")
    a = ap.parse_args()
    started = utc_now()
    missing = [str(p) for p in (CULLING_CSV, MANIFEST, BATCHES, SKIPPED, LOG, ORDER) if not p.is_file()]
    missing += [str(d) for d in (PDF_DIR, CACHE_DIR) if not d.is_dir()]
    if missing:
        print("[AUDIT] cannot run (on the laptop only): missing %s" % "; ".join(missing))
        return 2
    au = Audit()
    print("[AUDIT] Phase 2 audit, %s UTC (read-only) ..." % started.strftime("%Y-%m-%d %H:%M:%S"), flush=True)

    # ---- (8) code provenance first: the files as they are now (their modification times are judged below, against
    # the time the newest batches were opened)
    code = []
    for name, expected in EXPECTED_CODE:
        p = HERE / name
        if not p.is_file():
            au.add(DISC, "8", "", "%s is missing" % name)
            code.append((name, "", "", False))
            continue
        sha = sha256_file(p)[0]
        same = sha == expected
        code.append((name, sha, utc_of_mtime(p), same))
        first = dict(FIRST_RUN_CODE).get(name)
        if same:
            au.fact("8", "%s sha256 %s = the file the newest download run (%s UTC) was started with%s; modified %s UTC"
                    % (name, sha, NEWEST_RUN[:16], "" if first == sha else
                       " (the run of 2026-12-10 04:45 UTC, which downloaded until 12:27 UTC, ran %s)" % first,
                       utc_of_mtime(p)))
        else:
            au.add(DISC, "8", "", "%s has changed since the newest download run started (%s UTC): sha256 %s, not %s "
                                  "(modified %s UTC)" % (name, NEWEST_RUN[:16], sha, expected, utc_of_mtime(p)))

    # ---- the ledgers (one steady snapshot), the order, the culling table
    snap = snapshot_ledgers()
    if snap is None:
        print("[AUDIT] cannot run: the Phase 2 ledgers cannot be read")
        return 2
    batch_rows, man_rows, skip_rows, snap_tries, steady = snap
    snap_time = utc_of_mtime(MANIFEST)
    batches = parse_batches(batch_rows)
    newest_open = max([b["opened"] for b in batches if b["opened"]] + [NEWEST_RUN])
    for name, sha, mt, same in code:
        if sha and mt > newest_open:
            au.add(DISC, "8", "", "%s was modified %s UTC, after the newest download run started or the newest "
                                  "batches were opened (%s UTC): the file on disk may not be the code the download "
                                  "ran" % (name, mt, newest_open))
    if all(mt <= newest_open for _, sha, mt, _ in code if sha):
        au.fact("8", "all three were last modified before the newest download run started or the newest batches "
                     "were opened (%s UTC)" % newest_open)
    if not steady:
        au.add(NOTE, "7", "", "the ledgers did not stand still (or the complete batches' counts disagreed) in %d "
                              "reads 5 s apart: the last read is audited" % snap_tries)
    order_rows = read_csv(ORDER)
    order_ids = [(r.get("paper number") or "").strip() for r in order_rows]
    place_of = {}
    for i, pid in enumerate(order_ids, 1):
        if pid in place_of:
            au.add(DISC, "5", pid, "is twice in phase2_sample_order.csv (places %s and %s)" % (fmt(place_of[pid]),
                                                                                                fmt(i)))
        else:
            place_of[pid] = i
    culling_rows = read_csv(CULLING_CSV)
    culling = dict((r["cart_id"].strip(), r) for r in culling_rows)
    group_of = link_records(culling_rows)
    complete_nums = [b["batch"] for b in batches if b["status"] == COMPLETE]
    open_batches = [b for b in batches if b["status"] != COMPLETE]
    open_nums = set(b["batch"] for b in open_batches)
    first_open = min([b["first"] for b in open_batches if b["first"]] or [len(order_ids) + 1])

    def batch_of_place(place):
        """The batch whose stretch holds this place of the order ('' if none); an open batch's stretch is where it
        stands now (from its first place to the next open batch's)."""
        best = ""
        if not place:
            return best
        for b in batches:
            if b["status"] == COMPLETE and b["first"] and b["last"] and b["first"] <= place <= b["last"]:
                return b["batch"]
            if b["status"] != COMPLETE and b["first"] and b["first"] <= place:
                best = b["batch"]
        return best

    # ---- the seed PDFs: their files, and the culling records whose title is on their first pages
    seeds = []
    for root in SEED_ROOTS:
        base = RECALL / root
        if not base.is_dir():
            au.add(DISC, "5", "", "the seed folder recall/%s/ is missing" % root)
            continue
        for dirpath, dirnames, filenames in os.walk(str(base)):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
            for fn in sorted(filenames):
                if fn.startswith(".") or not fn.lower().endswith(".pdf"):
                    continue
                p = Path(dirpath) / fn
                sha = sha256_file(p)[0]
                rel = str(p.relative_to(RECALL)).replace(os.sep, "/")
                pages = []
                cp = CACHE_DIR / (sha + ".json")
                if cp.is_file():
                    try:
                        with open(str(cp), encoding="utf-8") as f:
                            pages = json.load(f).get("pages") or []
                    except (OSError, ValueError):
                        pages = []
                seeds.append({"rel": rel, "stem": p.stem, "sha": sha, "special": rel.startswith(SPECIAL + "/"),
                              "pages": pages, "ids": {}})
    # Which culling record(s) each seed PDF is. Not every record whose title occurs somewhere on a seed's first page:
    # a short generic title ("Secure Multi-Party Computation") also occurs in other papers' abstracts. A seed is
    #   (a) the record its file name gives, if that record's title is on its first pages (as a paper of the sample);
    #   (b) any record whose title is the seed's own title (the first line of its text);
    #   (c) any record whose DOI is printed on the seed's first page, if that record's title is on its first pages;
    #   (d) only if (a)-(c) found none: a record whose title (25+ letters and digits) stands at the top of one of
    #       its first pages (within the first SEED_TOP letters and digits), as phase2_download.py's fallback does.
    title_index = [(cid, link_title(r.get("title"))) for cid, r in culling.items()]
    title_index = [(cid, t, collapse(t)) for cid, t in title_index if t]
    title_eq, doi_index = {}, {}
    for cid, r in culling.items():
        t = link_title(r.get("title"))         # 25+ letters and digits: a first line 'ABSTRACT' matches nothing
        if t:
            title_eq.setdefault(t, []).append(cid)
        dn = norm_doi(r.get("doi"))
        if dn:
            doi_index.setdefault(dn, []).append(cid)

    def is_on(cid, pages):
        tc = title_check(culling[cid]["title"], pages, culling[cid].get("doi"))
        return tc["verdict"] == "match" or tc["share"] >= MIN_WORD_SHARE

    for s in seeds:
        pages = s["pages"]
        if not pages:
            au.add(NOTE, "5", "", "%s has no cached text: matched by its file name and SHA-256 only" % s["rel"])
            if s["stem"] in culling:
                s["ids"][s["stem"]] = "its file name only (no cached text to confirm it)"
            continue
        if s["stem"] in culling and is_on(s["stem"], pages):
            s["ids"][s["stem"]] = "its file name, and that record's title on its first pages"
        for cid in title_eq.get(link_title(first_heading(pages)) or "-", []):
            s["ids"].setdefault(cid, "its title (the first line of its text) is the record's title")
        for dn in page_dois(pages[0]):
            for cid in doi_index.get(dn, []):
                if cid not in s["ids"] and is_on(cid, pages):
                    s["ids"][cid] = "the record's DOI printed on its first page, and its title on its first pages"
        if not s["ids"]:
            heads = [alnum(pg)[:SEED_TOP] for pg in pages[:TITLE_PAGES]]
            cheads = [collapse(h) for h in heads]
            for cid, t, ct in title_index:
                if any(t in h for h in heads) or any(ct in h for h in cheads):
                    s["ids"][cid] = "the record's title at the top of one of its first pages"
        if s["stem"] not in s["ids"]:
            au.fact("5", "%s is not culling record %s (that title is not on its first pages); by title it is %s"
                    % (s["rel"], s["stem"], ", ".join(sorted(s["ids"], key=int)) or "no culling record"))
    seed_by_sha = dict((s["sha"], s) for s in seeds)
    seed_of_record = {}                    # culling id (and every record of that paper) -> [(seed, how)]
    for s in seeds:
        for cid, how in s["ids"].items():
            for m in group_of.get(cid, (cid,)):
                seed_of_record.setdefault(m, []).append((s, how if m == cid else how + " (record %s of the same "
                                                                                    "paper)" % cid))
    seed_by_stem = {}
    for s in seeds:
        seed_by_stem.setdefault(s["stem"], []).append(s)

    # ---- the folder (names), then every PDF read once: hash, text, checks
    names = []
    with os.scandir(str(PDF_DIR)) as it:
        for e in it:
            names.append(e.name)
    names.sort()
    files, parts, others = {}, [], []
    lower_seen = {}
    for n in names:
        if n.startswith("."):
            if n.endswith(".part"):
                parts.append(n[1:-5])
            else:
                others.append(n)
            continue
        stem, dot, ext = n.rpartition(".")
        if not dot or ext.lower() != "pdf":
            au.add(DISC, "1", "", "data_phase_two/%s is not a PDF file name (only <unique_id>.pdf go there)" % n)
            continue
        if ext != "pdf" or not stem.isdigit():
            au.add(DISC, "1", stem, "data_phase_two/%s: the name is not <unique_id>.pdf" % n)
        if stem.lower() in lower_seen:
            au.add(DISC, "5", stem, "two files for one paper: %s and %s" % (lower_seen[stem.lower()], n))
        lower_seen[stem.lower()] = n
        files[stem] = {"name": n}
    for n in others:
        au.add(NOTE, "1", "", "hidden file data_phase_two/%s (not a PDF of the sample)" % n)
    aside = set()
    if SET_ASIDE.is_dir():
        with os.scandir(str(SET_ASIDE)) as it:
            for e in it:
                if e.name.lower().endswith(".pdf") and not e.name.startswith("."):
                    aside.add(e.name[:-4])

    man_by_id = {}
    for r in man_rows:
        pid = (r.get("paper number") or "").strip()
        if pid in man_by_id:
            au.add(DISC, "5", pid, "is twice in phase2_manifest.csv")
            continue
        man_by_id[pid] = r
    skip_by_id = {}
    for r in skip_rows:
        pid = (r.get("paper number") or "").strip()
        if pid in skip_by_id:
            au.add(DISC, "7", pid, "is twice in phase2_skipped.csv")
        skip_by_id[pid] = r

    all_ids = sorted(set(files) | set(man_by_id), key=id_key)
    print("[AUDIT] %s PDFs in data_phase_two/ (%d downloads running), %s manifest rows (ledgers of %s UTC); "
          "reading every PDF and its text ..." % (fmt(len(files)), len(parts), fmt(len(man_by_id)), snap_time),
          flush=True)
    extractors, hosts, routes = {}, {}, {}
    pins = env_pins(ENV_FILE) if ENV_FILE.is_file() else {}
    texts = {}                             # unique_id -> (title verdict, score)
    weak_list, arxiv_mentions, allowed_special = [], [], []
    t0 = time.time()
    for n_done, pid in enumerate(all_ids, 1):
        if n_done % 500 == 0:
            print("[AUDIT]   %s / %s papers (%.0f s)" % (fmt(n_done), fmt(len(all_ids)), time.time() - t0),
                  flush=True)
        row = new_row(pid)
        au.papers[pid] = row
        m = man_by_id.get(pid)
        f = files.get(pid)
        place = to_int(m.get("order")) if m else place_of.get(pid)
        batch = (m.get("batch") or "").strip() if m else batch_of_place(place)
        row.update({"batch": batch, "order": place or "", "in data_phase_two": "yes" if f else "no",
                    "in manifest": "yes" if m else "no"})
        # the open batch: what the running download has not written down yet is IN PROGRESS
        opened = (batch in open_nums) or (not m and bool(place) and place >= first_open)
        late = PROG if opened else DISC
        rec = culling.get(pid)
        orow = order_rows[place_of[pid] - 1] if pid in place_of else None
        row["title"] = (m or orow or rec or {}).get("title", "")
        row["doi"] = (m or orow or rec or {}).get("doi", "")

        # (1) files <-> manifest
        if m and not f:
            au.add(late, "1", pid, "in the manifest (batch %s), but data_phase_two/%s.pdf is not there%s"
                   % (batch, pid, " (moved by the running download?)" if opened else ""))
        if f and not m:
            if pid not in place_of:
                au.add(DISC, "1", pid, "data_phase_two/%s has no manifest row and the paper is not in the pool "
                                       "order (phase2_sample_order.csv)" % f["name"])
            elif opened:
                au.add(PROG, "1", pid, "data_phase_two/%s: saved after the ledgers were written (place %s, batch %s, "
                                       "open)" % (f["name"], fmt(place), batch or "?"))
            else:
                au.add(DISC, "1", pid, "data_phase_two/%s has no manifest row, but its place %s is in batch %s, "
                                       "which is complete" % (f["name"], fmt(place), batch or "?"))

        # (2) the file
        sha = ""
        if f:
            try:
                sha, size, is_pdf = sha256_file(PDF_DIR / f["name"])
            except OSError as e:
                au.add(late, "2", pid, "data_phase_two/%s cannot be read now (%s)%s" % (
                    f["name"], type(e).__name__, ": moved by the running download?" if opened else ""))
                f = None
            else:
                f.update(sha=sha, size=size)
                row.update({"file bytes": size, "file sha256": sha, "is a PDF": "yes" if is_pdf else "no"})
                if not is_pdf:
                    au.add(DISC, "2", pid, "data_phase_two/%s does not start like a PDF (no %%PDF- in its first "
                                           "1,024 bytes)" % f["name"])
                if size == 0:
                    au.add(DISC, "2", pid, "data_phase_two/%s is empty" % f["name"])
                elif size > 80 * 1024 * 1024:
                    au.add(NOTE, "2", pid, "data_phase_two/%s is larger than 80 MB (the download keeps none that "
                                           "large: added by hand?)" % f["name"])
        msha = (m.get("sha256") or "").strip() if m else ""
        if f and m:
            row["sha256 = manifest"] = "yes" if sha == msha else "no"     # judged with the log, below
        text_sha = sha or msha               # the text of the file (else of the manifest's file)

        # (3) the culling record, the pool, title / DOI / venue / year
        if rec is None:
            row["culling record"] = "no"
            au.add(DISC, "3", pid, "no culling record with cart_id %s" % pid)
        else:
            row["culling record"] = "C%s" % pid if (rec.get("paper_id") or "") == "C" + pid else "?"
            if (rec.get("paper_id") or "") != "C" + pid:
                au.add(DISC, "3", pid, "culling record %s has paper_id %s, not C%s" % (pid, rec.get("paper_id"), pid))
            members = [culling[c] for c in group_of.get(pid, (pid,))]
            row["records of the paper"] = " ".join(group_of.get(pid, (pid,)))
            probs = pool_problems(members)
            row["pool rule"] = "yes" if not probs else "no"
            if probs:
                au.add(DISC, "3", pid, "not in the double 'not relevant' pool: " + "; ".join(probs))
            if orow is not None:
                theirs = set((orow.get("duplicate records") or pid).split())
                ours = set(group_of.get(pid, (pid,)))
                if theirs != ours:
                    au.add(NOTE, "3", pid, "the download script joined records %s into this paper, this audit "
                                           "joins %s" % (" ".join(sorted(theirs, key=id_key)),
                                                         " ".join(sorted(ours, key=id_key))))
            if m:
                ok_t = norm_text(m.get("title")) == norm_text(rec.get("title"))
                row["title = culling"] = "yes" if ok_t else "no"
                if not ok_t:
                    au.add(DISC, "3", pid, "manifest title differs from the culling record's")
                md, rd = norm_doi(m.get("doi")), norm_doi(rec.get("doi"))
                if md == rd:
                    row["doi = culling"] = "yes"
                elif not rd and md and md in set(norm_doi(x.get("doi")) for x in members if x.get("doi")):
                    row["doi = culling"] = "yes (another record of the paper)"
                elif md and rd and alnum(md) == alnum(rd):
                    row["doi = culling"] = "yes (but for punctuation)"
                    au.add(NOTE, "3", pid, "manifest DOI %s = culling DOI %s but for punctuation" % (md, rd))
                else:
                    row["doi = culling"] = "no"
                    au.add(DISC, "3", pid, "manifest DOI '%s', culling record's '%s'" % (md, rd))
                vy = ((m.get("venue") or "").strip() == (rec.get("venue") or "").strip() and
                      (m.get("year") or "").strip() == (rec.get("year") or "").strip())
                row["venue/year = culling"] = "yes" if vy else "no"
                if not vy:
                    au.add(DISC, "3", pid, "manifest venue/year '%s %s', culling record's '%s %s'"
                           % (m.get("venue"), m.get("year"), rec.get("venue"), rec.get("year")))
                if (m.get("ground-truth") or "").strip() != NO:
                    au.add(DISC, "3", pid, "manifest ground-truth is '%s', not '%s'" % (m.get("ground-truth"), NO))
        if m:
            mplace = to_int(m.get("order"))
            at = bool(mplace) and 1 <= mplace <= len(order_ids) and order_ids[mplace - 1] == pid
            row["at its place in the order"] = "yes" if at else "no"
            if not at:
                au.add(DISC, "3", pid, "manifest place %s of the order, but phase2_sample_order.csv has it at %s"
                       % (m.get("order"), fmt(place_of[pid]) if pid in place_of else "no place (not in the pool)"))
            elif (norm_text(orow.get("title")) != norm_text(m.get("title")) or
                  norm_doi(orow.get("doi")) != norm_doi(m.get("doi"))):
                au.add(DISC, "3", pid, "title/DOI of phase2_sample_order.csv differ from the manifest's")

        # (4) the cached text
        if text_sha:
            cp = CACHE_DIR / (text_sha + ".json")
            d, why = None, ""
            if not cp.is_file():
                why = "no cached text (text_cache/%s.json)" % short(text_sha)
            else:
                try:
                    with open(str(cp), encoding="utf-8") as fh:
                        d = json.load(fh)
                except (OSError, ValueError) as e:
                    why = "text_cache/%s.json cannot be read (%s)" % (short(text_sha), type(e).__name__)
            if d is None:
                row["text cache"] = "no"
                au.add(DISC if m else PROG, "4", pid, why)
            else:
                row["text cache"] = "yes"
                pages = d.get("pages") or []
                ext = d.get("extractor") or ""
                row["extractor"] = ext
                extractors[ext] = extractors.get(ext, 0) + 1
                if (d.get("sha256") or "") != text_sha:
                    au.add(DISC, "4", pid, "text_cache/%s.json says it is the text of %s" % (short(text_sha),
                                                                                         short(d.get("sha256") or "?")))
                if d.get("extractor_version") != EXTRACTOR_VERSION:
                    au.add(DISC, "4", pid, "text extractor_version %s, not %s" % (d.get("extractor_version"),
                                                                                  EXTRACTOR_VERSION))
                if d.get("error"):
                    au.add(DISC, "4", pid, "the text has an extraction error")
                nw = count_words(pages)
                row["pages (text / manifest)"] = "%d / %s" % (len(pages), (m or {}).get("pages", ""))
                row["words (text / manifest)"] = "%d / %s" % (nw, (m or {}).get("words", ""))
                if m and (to_int(m.get("pages")) != len(pages) or to_int(m.get("words")) != nw):
                    au.add(DISC, "2", pid, "the text of the file has %d pages and %s words, the manifest %s and %s"
                           % (len(pages), fmt(nw), m.get("pages"), m.get("words")))
                if (d.get("page_count") not in (None, len(pages))):
                    au.add(DISC, "4", pid, "the PDF has %s pages, its text %d" % (d.get("page_count"), len(pages)))
                hidden = d.get("hidden_text_pages") or []
                unchecked = d.get("unchecked_pages") or []
                if len(pages) < READ_MIN_PAGES or nw < READ_MIN_WORDS or hidden or unchecked:
                    au.add(DISC, "4", pid, "below the readability minimums: %d pages, %s words%s%s"
                           % (len(pages), fmt(nw), ", hidden text on page(s) %s" % hidden if hidden else "",
                              ", unchecked page(s) %s" % unchecked if unchecked else ""))
                title = (m or orow or rec or {}).get("title", "")
                doi = (m or orow or rec or {}).get("doi", "")
                tc = title_check(title, pages, doi)
                texts[pid] = (tc["verdict"], tc["score"])
                row.update({"title check": tc["verdict"], "title score": tc["score"],
                            "title phrase page": tc["phrase_page"] or "", "title word share": tc["share"],
                            "doi in text": "yes" if tc["doi_found"] else ("no" if doi else "")})
                if tc["verdict"] == "mismatch":
                    au.add(DISC, "4", pid, "the text does not look like this paper: title not on pages 1-%d as a "
                                           "phrase, %d%% of its words on the best of them, DOI %s"
                           % (TITLE_PAGES, round(100 * tc["share"]), "found" if tc["doi_found"] else "not found"))
                elif tc["verdict"] == "weak":
                    why = (tc["how"] if tc["how"] == "title too short to check" else
                           "title only on page %d" % tc["phrase_page"] if tc["phrase_page"] else
                           "title not as one phrase; %d%% of its words on page 1-%d" % (round(100 * tc["share"]),
                                                                                       TITLE_PAGES))
                    why += "; DOI %s on the first pages" % ("printed" if tc["doi_found"] else "not") if doi else ""
                    weak_list.append((pid, batch, tc["score"], why, (m or {}).get("title_match", ""), title,
                                      first_heading(pages)))
                    au.add(WEAK, "4", pid, why)
                astamp = arxiv_stamp(pages[0]) if pages else ""
                if astamp:
                    au.add(DISC, "6", pid, "page 1 of the text carries an arXiv stamp: '%s'" % astamp)
                elif pages and "arxiv" in pages[0].lower():
                    k = pages[0].lower().find("arxiv")
                    arxiv_mentions.append((pid, (m or {}).get("source", ""),
                                           " ".join(pages[0][max(0, k - 50):k + 50].split())))
        if m:
            tm = to_float(m.get("title_match"))
            row["download title_match"] = m.get("title_match", "")
            if tm is None or tm < DOWNLOAD_MIN_TITLE_MATCH:
                au.add(DISC, "4", pid, "the download's title_match is %s, under %.2f" % (m.get("title_match"),
                                                                                        DOWNLOAD_MIN_TITLE_MATCH))

        # (6) the source
        if m:
            route = (m.get("source") or "").strip()
            url = (m.get("pdf_url") or "").strip()
            h = host_of(url)
            row.update({"source": route, "pdf host": h})
            routes[route] = routes.get(route, 0) + 1
            if route == BY_HAND:
                row["official host"] = "added by hand (no URL)"
                au.add(NOTE, "6", pid, "added by hand: no source URL to check (the download checked the file for "
                                       "marks of another copy)")
            else:
                hosts[h] = hosts.get(h, 0) + 1
                official = h in OFFICIAL_HOSTS
                row["official host"] = OFFICIAL_HOSTS.get(h, "NO")
                if "arxiv" in url.lower():
                    au.add(DISC, "6", pid, "the PDF came from arXiv: %s" % url)
                elif not official:
                    au.add(DISC, "6", pid, "the PDF came from %s, not a publisher's or venue's own host" % (h or "?"))
                if route not in ROUTE_HOSTS:
                    au.add(DISC, "6", pid, "unknown source route '%s'" % route)
                elif official and h not in ROUTE_HOSTS[route]:
                    au.add(DISC, "6", pid, "route '%s' but the PDF came from %s" % (route, h))
                if url and not url.lower().startswith("https://"):
                    au.add(NOTE, "6", pid, "the PDF URL is not https: %s" % url)
            if "arxiv" in (m.get("url") or "").lower():
                au.add(NOTE, "6", pid, "the culling record's URL is on arXiv (not where the PDF came from)")

        # (5) seeds (the duplicates within the sample follow below)
        hits = []
        if text_sha and text_sha in seed_by_sha:
            hits.append((seed_by_sha[text_sha], "the same file (SHA-256)"))
        for s, how in seed_of_record.get(pid, []):
            hits.append((s, "the same culling record: " + how))
        if hits:
            special = all(s["special"] for s, _ in hits)
            seen_rel, parts_txt = set(), []
            for s, how in hits:
                parts_txt.append("%s (%s)" % (s["rel"], how))
                seen_rel.add(s["rel"])
            row["seed overlap"] = "; ".join(sorted(seen_rel))
            level = NOTE if (special and a.allow_seed_special) else DISC
            if level == NOTE:
                allowed_special.append(pid)
            au.add(level, "5", pid, "is a seed paper: " + "; ".join(parts_txt)
                   + (" -- README_relevance.md keeps the seed_special papers in the pool on purpose" if special
                      else ""))
        elif pid in seed_by_stem:
            for s in seed_by_stem[pid]:
                au.add(NOTE, "5", pid, "%s has this number, but is another paper (this record's title is not on its "
                                       "first pages, the files differ)" % s["rel"])
        if pid in aside:
            au.add(NOTE, "5", pid, "phase2_set_aside/ also holds a PDF of this paper (an older copy, not in the "
                                   "sample)")
        if pid in skip_by_id:
            au.add(late, "7", pid, "is in the sample and also in phase2_skipped.csv (batch %s)"
                   % skip_by_id[pid].get("batch", "?"))
    print("[AUDIT]   %s papers read in %.0f s; now the log, the batches and the duplicates" % (
        fmt(len(all_ids)), time.time() - t0), flush=True)

    # ---- the download log, read now (after the files): the newest line of each paper; earlier non-official copies
    log_rows, log_left = read_growing_csv(LOG)
    if log_left:
        au.add(NOTE, "2", "", "the download log's last line was being written (%d bytes left out)" % log_left)
    newest, newest_saved, nonofficial = {}, {}, {}
    for r in log_rows:
        pid = (r.get("paper number") or "").strip()
        newest[pid] = r
        if (r.get("status") or "") == "saved":
            newest_saved[pid] = r
            h = host_of(r.get("pdf_url"))
            if r.get("sha256") and (r.get("route") or "") != BY_HAND and h not in OFFICIAL_HOSTS:
                nonofficial[r["sha256"]] = (pid, r.get("route") or "", h, r.get("time") or "")
    for pid in all_ids:
        row, m, f = au.papers[pid], man_by_id.get(pid), files.get(pid)
        batch = row["batch"]
        opened = (batch in open_nums) or (not m and bool(row["order"]) and row["order"] >= first_open)
        late = PROG if opened else DISC
        sv, nw = newest_saved.get(pid), newest.get(pid)
        fsha = (f or {}).get("sha", "")
        lsha = (sv or {}).get("sha256") or ""
        if m:
            msha = (m.get("sha256") or "").strip()
            if fsha and fsha != msha:
                if opened and lsha == fsha:
                    au.add(PROG, "2", pid, "the file changed after the ledgers were written: sha256 %s = the log's "
                                           "newest 'saved' line (manifest %s)" % (short(fsha), short(msha)))
                else:
                    au.add(DISC, "2", pid, "file sha256 %s, manifest %s, the log's newest 'saved' line %s"
                           % (short(fsha), short(msha), short(lsha) or "-"))
            if sv is None:
                row["sha256 = download log"] = "no line"
                au.add(DISC, "2", pid, "no 'saved' line in the download log")
            else:
                row["sha256 = download log"] = "yes" if lsha == (fsha or msha) else "no"
                if lsha != msha:
                    au.add(late, "2", pid, "the manifest has sha256 %s, the log's newest 'saved' line %s"
                           % (short(msha), short(lsha)))
                if ((sv.get("route") or "") != (m.get("source") or "") or
                        (sv.get("pdf_url") or "") != (m.get("pdf_url") or "")):
                    au.add(DISC, "2", pid, "the log's newest 'saved' line has another source or URL than the "
                                           "manifest")
            if nw is not None and (nw.get("status") or "") != "saved":
                au.add(late, "2", pid, "the log's newest line for it is '%s' (%s UTC)" % (nw.get("status"),
                                                                                       nw.get("time")))
        elif f:
            if sv is not None and fsha and (sv.get("sha256") or "") == fsha:
                row["sha256 = download log"] = "yes"
            elif sv is not None:
                row["sha256 = download log"] = "no"
                au.add(late, "2", pid, "the log's newest 'saved' line has sha256 %s, the file %s"
                       % (short(sv.get("sha256") or ""), short(fsha)))
            else:
                row["sha256 = download log"] = "no line yet"
                au.add(late, "2", pid, "no line in the download log yet (just saved, or put in the folder by hand)")
            if sv is not None:
                h = host_of(sv.get("pdf_url"))
                row.update({"source": sv.get("route") or "", "pdf host": h,
                            "official host": OFFICIAL_HOSTS.get(h, "NO")})
                if h not in OFFICIAL_HOSTS or "arxiv" in (sv.get("pdf_url") or "").lower():
                    au.add(DISC, "6", pid, "the log says the PDF came from %s, not an official host" % (h or "?"))
        if fsha and fsha in nonofficial:
            o = nonofficial[fsha]
            au.add(DISC, "6", pid, "the file is the non-official copy the log recorded for paper %s (%s, %s, %s UTC)"
                   % o)

    # ---- (5) no paper twice
    def dupes(key_of, what):
        seen = {}
        for pid in all_ids:
            k = key_of(pid)
            if k:
                seen.setdefault(k, []).append(pid)
        for k, ids in seen.items():
            if len(ids) > 1:
                text = "papers %s: the same %s" % (", ".join(ids), what)
                au.add(DISC, "5", ids[0], text)                 # one discrepancy, marked on every paper of it
                for pid in ids:
                    au.papers[pid]["duplicate"] = ("same %s as " % what) + " ".join(x for x in ids if x != pid)
                    if pid != ids[0]:
                        au.papers[pid]["findings"].append("%s (5): %s" % (DISC, text))
    dupes(lambda p: (files.get(p) or {}).get("sha", "") or (man_by_id.get(p) or {}).get("sha256", ""), "file (SHA-256)")
    dupes(lambda p: group_of.get(p, (p,))[0] if len(group_of.get(p, (p,))) > 1 else "", "paper (records joined)")
    dupes(lambda p: norm_doi((man_by_id.get(p) or au.papers[p]).get("doi")), "DOI")
    dupes(lambda p: link_title((man_by_id.get(p) or au.papers[p]).get("title")), "title")
    seed_records = 0
    for s in seeds:
        seed_records += len(s["ids"])
        for cid in sorted(s["ids"], key=int):
            for mbr in group_of.get(cid, (cid,)):
                if mbr in place_of and mbr not in au.papers:
                    pl = place_of[mbr]
                    if s["special"]:
                        au.add(NOTE, "5", "", "%s (record %s) is at place %s of the order (batch %s): not in the "
                                              "sample yet; the running download may reach it%s"
                               % (s["rel"], mbr, fmt(pl), batch_of_place(pl) or "none yet",
                                  "" if a.allow_seed_special else " (it would then be a discrepancy here)"))
                    else:
                        au.add(DISC, "5", "", "%s (record %s) is in the pool order at place %s (seed papers are left "
                                              "out of the pool)" % (s["rel"], mbr, fmt(pl)))
    au.fact("5", "%d seed PDFs (%d in seed_special/) = %d culling records by name/title; %s papers in the sample"
            % (len(seeds), sum(1 for s in seeds if s["special"]), seed_records, fmt(len(all_ids))))

    # ---- (3) the whole pool, re-derived from the culling table: the same papers as phase2_sample_order.csv? (The
    # seeds of seed_few_shot_examples/ and seed_phase_one_test/ are left out of it; the seed_special papers stay.)
    seed_recs = set()
    for s in seeds:
        if not s["special"]:
            for cid in s["ids"]:
                seed_recs.update(group_of.get(cid, (cid,)))
    pool_groups, seen_g = set(), set()
    for cid in culling:
        g = group_of[cid]
        if g in seen_g:
            continue
        seen_g.add(g)
        if not pool_problems([culling[c] for c in g]) and not any(c in seed_recs for c in g):
            pool_groups.add(g)
    order_groups = {}
    for pid in order_ids:
        order_groups.setdefault(group_of.get(pid, (pid,)), []).append(pid)
    only_order = [g for g in order_groups if g not in pool_groups]
    only_pool = sorted((g for g in pool_groups if g not in order_groups), key=lambda g: int(g[0]))
    for g in only_order:
        why = ("not in the culling table" if any(c not in culling for c in g) else
               "; ".join(pool_problems([culling[c] for c in g])) or "a seed paper")
        au.add(DISC, "3", "", "phase2_sample_order.csv has paper %s (records %s), which the pool rule leaves out: %s"
               % (order_groups[g][0], " ".join(g), why))
    for g in only_pool:
        au.add(NOTE, "3", "", "the pool rule keeps paper %s (records %s), which phase2_sample_order.csv does not have"
               % (g[0], " ".join(g)))
    for ids in order_groups.values():
        if len(ids) > 1:
            au.add(DISC, "3", "", "phase2_sample_order.csv has one paper under several numbers: %s" % ", ".join(ids))
    au.fact("3", "the pool re-derived here from the culling table: %s papers; phase2_sample_order.csv: %s; the same "
                 "papers: %s" % (fmt(len(pool_groups)), fmt(len(order_ids)),
                                 "yes" if not only_order and not only_pool else
                                 "no (%d only in the order, %d only here)" % (len(only_order), len(only_pool))))

    # ---- (7) the batches
    man_in, skip_in = {}, {}
    for pid, r in man_by_id.items():
        man_in.setdefault((r.get("batch") or "").strip(), []).append(pid)
    for pid, r in skip_by_id.items():
        skip_in.setdefault((r.get("batch") or "").strip(), []).append(pid)
    known = set(b["batch"] for b in batches)
    for bn in sorted(set(man_in) - known):
        au.add(DISC, "7", "", "%d manifest row(s) with batch '%s', which phase2_batches.csv does not have"
               % (len(man_in[bn]), bn))
    for bn in sorted(set(skip_in) - known):
        au.add(DISC, "7", "", "%d phase2_skipped.csv row(s) with batch '%s', which phase2_batches.csv does not have"
               % (len(skip_in[bn]), bn))
    for i, b in enumerate(batches, 1):
        if b["batch"] != str(i):
            au.add(DISC, "7", "", "phase2_batches.csv line %d is batch '%s' (the batches must be 1, 2, 3 ...)"
                   % (i, b["batch"]))
    batch_lines, next_first, prev_complete = [], 1, True
    for b in batches:
        bn = b["batch"]
        saved_ids, skipped_ids = man_in.get(bn, []), skip_in.get(bn, [])
        if b["status"] == COMPLETE:
            lo, hi = b["first"], b["last"]
            if not prev_complete:
                au.add(DISC, "7", "", "batch %s is complete, but a batch before it is not" % bn)
            if not lo or not hi or lo > hi or hi > len(order_ids):
                au.add(DISC, "7", "", "batch %s: its stretch %s-%s is not inside the order (1-%s)"
                       % (bn, b["first"], b["last"], fmt(len(order_ids))))
                continue
            if lo != next_first:
                au.add(DISC, "7", "", "batch %s starts at place %s, not right after the batch before it (%s)"
                       % (bn, fmt(lo), fmt(next_first)))
            for key, pl in (("first paper", lo), ("last paper", hi)):
                if order_ids[pl - 1] != b[key]:
                    au.add(DISC, "7", "", "batch %s: its %s is %s, but place %s of the order is %s"
                           % (bn, key, b[key], fmt(pl), order_ids[pl - 1]))
            s_set, k_set = set(saved_ids), set(skipped_ids)
            for pid in saved_ids:
                pl = place_of.get(pid)
                if not pl or not lo <= pl <= hi:
                    au.add(DISC, "7", pid, "manifest batch %s, but its place %s is outside the batch (%s-%s)"
                           % (bn, fmt(pl) if pl else "-", fmt(lo), fmt(hi)))
            for pid in skipped_ids:
                pl = place_of.get(pid)
                if not pl or not lo <= pl <= hi:
                    au.add(DISC, "7", pid, "skipped in batch %s, but its place %s is outside the batch (%s-%s)"
                           % (bn, fmt(pl) if pl else "-", fmt(lo), fmt(hi)))
            neither, both = [], []
            for pl in range(lo, hi + 1):
                pid = order_ids[pl - 1]
                if pid in s_set and pid in k_set:
                    both.append(pid)
                elif pid not in s_set and pid not in k_set:
                    neither.append(pid)
            if both:
                au.add(DISC, "7", "", "batch %s: %d place(s) both saved and skipped: %s"
                       % (bn, len(both), ", ".join(both[:20])))
            if neither:
                au.add(DISC, "7", "", "batch %s: %d place(s) neither saved nor skipped: %s"
                       % (bn, len(neither), ", ".join(neither[:20])))
            places = hi - lo + 1
            ok_sum = len(saved_ids) + len(skipped_ids) == places
            if not ok_sum:
                au.add(DISC, "7", "", "batch %s: saved %d + skipped %d = %d, but it covers %d places"
                       % (bn, len(saved_ids), len(skipped_ids), len(saved_ids) + len(skipped_ids), places))
            if b["saved"] != len(saved_ids) or b["skipped"] != len(skipped_ids):
                au.add(DISC, "7", "", "batch %s: phase2_batches.csv says %s saved, %s skipped; the manifest has %d, "
                                      "phase2_skipped.csv %d" % (bn, b["saved"], b["skipped"], len(saved_ids),
                                                                 len(skipped_ids)))
            if b["size"] is None or len(saved_ids) - b["joined"] != b["size"]:
                au.add(DISC, "7", "", "batch %s: %d saved - %d joined later is not its size %s"
                       % (bn, len(saved_ids), b["joined"], b["size"]))
            if not b["complete"]:
                au.add(DISC, "7", "", "batch %s is complete but has no completion time" % bn)
            missing_files = sum(1 for pid in saved_ids if pid not in files)
            batch_lines.append("  %5s  %-8s  %5s  %13s  %6d + %4d = %6d   %s  (%s UTC -> %s UTC)%s"
                               % (bn, b["status"], b["size"], "%s-%s" % (fmt(lo), fmt(hi)), len(saved_ids),
                                  len(skipped_ids), len(saved_ids) + len(skipped_ids),
                                  "= its %s places" % fmt(places) if ok_sum else "!= its %s places" % fmt(places),
                                  b["opened"], b["complete"],
                                  "; %d file(s) missing" % missing_files if missing_files else ""))
            next_first = hi + 1
        else:
            prev_complete = False
            tried = [place_of[p] for p in saved_ids + skipped_ids if p in place_of]
            hi = max(tried) if tried else None
            lo = b["first"]
            log_sv = sum(1 for pid, r in newest.items() if r.get("status") == "saved" and pid in place_of
                         and lo and place_of[pid] >= lo and batch_of_place(place_of[pid]) == bn)
            log_sk = sum(1 for pid, r in newest.items() if r.get("status") == "skipped" and pid in place_of
                         and lo and place_of[pid] >= lo and batch_of_place(place_of[pid]) == bn)
            if bn == open_batches[0]["batch"] and lo and lo != next_first:
                au.add(DISC, "7", "", "open batch %s starts at place %s, not right after the last complete batch (%s)"
                       % (bn, fmt(lo), fmt(next_first)))
            if saved_ids or skipped_ids:
                gap = 0
                s_set, k_set = set(saved_ids), set(skipped_ids)
                if lo and hi:
                    gap = sum(1 for pl in range(lo, hi + 1) if order_ids[pl - 1] not in s_set and
                              order_ids[pl - 1] not in k_set)
                au.add(PROG, "7", "", "batch %s (open, being downloaded): %d saved + %d skipped in the ledgers, places "
                                      "%s-%s so far (%d place(s) in between still running or written since); the "
                                      "log has %d saved + %d skipped (newest line per paper); phase2_batches.csv says "
                                      "%s saved, %s skipped"
                       % (bn, len(saved_ids), len(skipped_ids), fmt(lo) if lo else "?", fmt(hi) if hi else "?", gap,
                          log_sv, log_sk, b["saved"], b["skipped"]))
            batch_lines.append("  %5s  %-8s  %5s  %13s  %6d + %4d so far%s"
                               % (bn, b["status"], b["size"], ("%s-..." % fmt(lo)) if lo else "-", len(saved_ids),
                                  len(skipped_ids), "" if saved_ids or skipped_ids else " (not started)"))
    if parts:
        au.add(PROG, "1", "", "%d download(s) running (hidden .part files): %s" % (len(parts), ", ".join(parts)))

    # ---- (8) the Docling versions of the texts against the pinned ones
    if not pins:
        au.add(DISC, "8", "", "phase2_docling_env.txt has no 'name==version' lines")
    for ext, n in sorted(extractors.items(), key=lambda kv: -kv[1]):
        got = parse_extractor(ext)
        diff = ["%s %s (pinned %s)" % (p, got.get(p, "?"), pins.get(p, "?")) for p in DOCLING_PACKAGES
                if got.get(p) != pins.get(p)]
        if diff:
            au.add(DISC, "8", "", "%s text(s) read by other Docling versions than phase2_docling_env.txt pins: %s"
                   % (fmt(n), "; ".join(diff)))
        else:
            au.fact("8", "%s texts read by %s = the versions phase2_docling_env.txt pins" % (fmt(n), ext))

    # ---- statuses, summary, report, CSV
    for pid, row in au.papers.items():
        levels = [x.split(" (", 1)[0] for x in row["findings"]]
        row["status"] = (DISC if DISC in levels else PROG if PROG in levels else WEAK if WEAK in levels else
                         "OK (notes)" if levels else "OK")
    n_disc = au.count(DISC)
    n_files = len(files)
    in_complete = [p for p in all_ids if au.papers[p]["batch"] in complete_nums]
    summary = []

    def line(check, ok_text):
        n = au.count(DISC, check)
        title = dict(CHECKS)[check]
        if n:
            ex = au.of(DISC, check)
            shown = "; ".join(("%s: %s" % (p, t)) if p else t for p, t in ex[:2])
            summary.append("DISCREPANCY  (%s) %s: %d -- %s%s" % (check, title, n, shown[:400],
                                                                 " ... (see the report)" if n > 2 else ""))
        else:
            summary.append("OK           (%s) %s: %s" % (check, title, ok_text))

    n_open = sum(1 for p in all_ids if au.papers[p]["batch"] in open_nums)
    line("1", "%s PDFs, %s manifest rows; in batches %s (complete) every PDF has its row and every row its file "
              "(%s); the open batch: IN PROGRESS below"
         % (fmt(n_files), fmt(len(man_by_id)), ", ".join(complete_nums) or "-", fmt(len(in_complete))))
    line("2", "%s files read (%s with a manifest row): sha256 = manifest = the download log's newest 'saved' line "
              "(with its source and URL); all PDFs; their text has the manifest's pages and words"
         % (fmt(sum(1 for p in all_ids if au.papers[p]["file sha256"])),
            fmt(sum(1 for p in all_ids if au.papers[p]["file sha256"] and p in man_by_id))))
    line("3", "%s papers: culling records of the double 'not relevant' pool, at their place of the order; title, "
              "DOI, venue, year = manifest" % fmt(sum(1 for p in all_ids if au.papers[p]["pool rule"] == "yes")))
    n_match = sum(1 for v, _ in texts.values() if v == "match")
    line("4", "%s texts (docling-1, readability minimums met); title as a phrase on pages 1-%d: %s; WEAK (listed "
              "in the report): %d; none unlike its paper" % (fmt(len(texts)), TITLE_PAGES, fmt(n_match),
                                                             len(weak_list)))
    line("5", ("no seed paper in the sample" if not allowed_special else
               "no seed paper in the sample but the seed_special paper(s) %s (allowed: --allow-seed-special)"
               % ", ".join(allowed_special)) + " (%d seed PDFs checked); no paper twice" % len(seeds))
    line("6", "all from official hosts (%s); none from arXiv; no earlier non-official copy; no arXiv stamp"
         % ", ".join("%s %s" % (h, fmt(n)) for h, n in sorted(hosts.items(), key=lambda kv: -kv[1])))
    line("7", "complete batches %s: saved + skipped = their places; counts = phase2_batches.csv"
         % (", ".join(complete_nums) or "none"))
    line("8", "phase2_download.py, pdf_text.py, phase2_docling_env.txt = the files the download started with; "
              "every text read by the pinned Docling")
    for pid, text in au.of(PROG, "7") + au.of(PROG, "1"):
        if not pid:                          # the open batch, the downloads running (not one paper)
            summary.append("IN PROGRESS  " + text)
    n_prog_papers = sum(1 for p in all_ids if au.papers[p]["status"] == PROG)
    if n_prog_papers:
        summary.append("IN PROGRESS  %d paper(s) of the open batch not (yet) in the ledgers or changed since; listed "
                       "in the report" % n_prog_papers)
    shown_notes = 0
    for pid, text in au.of(NOTE, "5"):
        if not pid and "the running download may reach it" in text:
            summary.append("NOTE         " + text)
            shown_notes += 1
    n_notes = au.count(NOTE)
    if n_notes > shown_notes:
        summary.append("NOTE         %d more note(s) (see the report)" % (n_notes - shown_notes))

    stamp = started.strftime("%Y-%m-%d_%H%M%S")
    out_dir = Path(a.out_dir)
    out_dir.mkdir(exist_ok=True)
    report_path = out_dir / ("audit_%s.txt" % stamp)
    csv_path = out_dir / ("audit_%s_papers.csv" % stamp)
    with open(str(csv_path), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for pid in all_ids:
            row = dict(au.papers[pid])
            row["findings"] = " | ".join(row["findings"])
            w.writerow(row)

    rep = ["Phase 2 audit (phase2_audit.py, read-only), %s UTC" % started.strftime("%Y-%m-%d %H:%M:%S"),
           "",
           "data_phase_two/            : %s PDFs (%d downloads running), %s in batches marked complete, %d in open "
           "batches" % (fmt(n_files), len(parts), fmt(len(in_complete)), n_open),
           "ledgers (one snapshot)     : phase2_manifest.csv %s rows, phase2_skipped.csv %s rows, phase2_batches.csv "
           "%d batches (written %s UTC; %d read(s)%s)" % (fmt(len(man_by_id)), fmt(len(skip_by_id)), len(batches),
                                                          snap_time, snap_tries, "" if steady else ", NOT steady"),
           "download log               : %s lines (read after the files)" % fmt(len(log_rows)),
           "pool order                 : %s papers (phase2_sample_order.csv, written %s UTC)" % (
               fmt(len(order_ids)), utc_of_mtime(ORDER)),
           "culling table              : %s records (%s)" % (fmt(len(culling)), CULLING_CSV),
           "seed PDFs                  : %d (%s)" % (len(seeds), ", ".join(SEED_ROOTS)),
           "",
           "SUMMARY"] + ["  " + s for s in summary] + [
           "",
           "RESULT: %s -> exit code %d" % ("%d discrepancy(ies)" % n_disc if n_disc else "no discrepancy",
                                          1 if n_disc else 0),
           ""]

    def section(check):
        title = dict(CHECKS)[check]
        out = ["", "(%s) %s" % (check, title.upper()), "-" * 100]
        for t in au.facts.get(check, []):
            out.append("  " + t)
        for level in (DISC, PROG, NOTE):
            items = au.of(level, check)
            if items:
                out.append("  %s (%d):" % (level, len(items)))
                for pid, t in items:
                    b = au.papers[pid]["batch"] if pid in au.papers else ""
                    out.append("    %s%s" % (("%s (batch %s): " % (pid, b or "-")) if pid else "", t))
        if len(out) == 3:
            out.append("  nothing to report")
        return out

    for check, _ in CHECKS:
        rep += section(check)
        if check == "4":
            rep += ["", "  WEAK title matches (%d): the title is not on pages 1-%d as one phrase; listed for a look, "
                        "not discrepancies" % (len(weak_list), TITLE_PAGES),
                    "    paper  batch  score  download title_match  why",
                    "           culling title  |  first line of the PDF's text"]
            for pid, b, score, why, tm, title, head in weak_list:
                rep.append("    %5s  %5s  %5.3f  %20s  %s" % (pid, b, score, tm, why))
                rep.append("           %s  |  %s" % (title[:100], head))
        if check == "6":
            rep += ["", "  where the PDFs came from (manifest): " + ", ".join(
                "%s %s" % (r, fmt(n)) for r, n in sorted(routes.items(), key=lambda kv: -kv[1]))]
            rep += ["  non-official copies the log recorded earlier (none may be in the sample): %d" % len(nonofficial)]
            rep += ["  page 1 mentions arXiv without a stamp (a citation or 'full version on arXiv'): %d"
                    % len(arxiv_mentions)]
            for pid, src, ctx in arxiv_mentions:
                rep.append("    %s (%s): ...%s..." % (pid, src, ctx))
        if check == "7":
            rep += ["", "  batch  status     size        places   saved + skipped"] + batch_lines
        if check == "8":
            rep += ["", "  sha256 now:"]
            for name, sha, mt, same in code:
                rep.append("    %-24s %s  %s  (modified %s UTC)" % (name, sha or "-", "= start" if same else
                                                                    "CHANGED", mt))
    rep += ["", "Per-paper findings: %s" % csv_path, ""]
    with open(str(report_path), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rep))

    print("")
    for s in summary:
        print(s)
    print("")
    print("[AUDIT] %s. Report: %s" % ("%d discrepancy(ies)" % n_disc if n_disc else "no discrepancy", report_path))
    print("[AUDIT] per paper: %s" % csv_path)
    return 1 if n_disc else 0


if __name__ == "__main__":
    sys.exit(main())
