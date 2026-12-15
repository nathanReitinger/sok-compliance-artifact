#!/usr/bin/env python3
"""
phase2_download.py -- Phase 2 (run on your laptop): a random 10% of the culling corpus, drawn from the papers both
coders voted "no, not relevant", downloaded by DOI into recall/data_phase_two/<unique_id>.pdf.

  ~/venv-docling/bin/python phase2_download.py               # finishes the open batch (batch 1 = 1,090 readable PDFs)
  ~/venv-docling/bin/python phase2_download.py --batches 2   # grab ANOTHER 10%: batch 2 = the next 1,090 readable papers
  ~/venv-docling/bin/python phase2_download.py --dry-run     # pool, seed matching, random order, batches; no downloads
  ~/venv-docling/bin/python phase2_download.py --batches 2 --dry-run    # where batch 2 would start, its first papers
  ~/venv-docling/bin/python phase2_download.py --target 10 --out-dir /some/empty/folder --log-dir /some/folder  # test
  (~/venv-docling = the Python with Docling; README_relevance.md says how to set it up. Copy only the command, not
  the "# ..." note: zsh would pass the note on as arguments.)

WHAT IT DOES
  1. Reads the culling table (the release copy: "- release/repo/data/2_culling/culling_decisions.csv"; one row per
     record in the culling tool, unique_id = cart_id) and confirms it has 10,894 records -> batch size = ceil(10%) = 1,090.
  2. Pool = papers whose round-1 votes are all "not relevant" from at least two different coders (the 80 calibration
     papers: all five voters), with final decision "not relevant (round 1 agreement)". All records of one paper are
     read together -- records joined by the culling tool's duplicate_group, or sharing a DOI or a title -- and every
     one of them must meet this, so a paper that a coder voted relevant on any of its records is left out. Also left
     out: papers sent to deep coding, and the 50 seed PDFs (seed_few_shot_examples/, seed_phase_one_test/), matched
     to their culling records by the title on their first page (a few seed files are numbered by the seed list).
  3. The random order is the one drawn on the first run (seed 2273). Corrections to the pool rules (above) do not
     reshuffle it: papers the corrected rules leave out are dropped from it, and papers they add are put in at
     random places (seed 2274). phase2_sample_order.csv lists the order.
  4. Goes down the order. For each paper it tries the sources below one at a time; a downloaded file is kept only if
     it is a PDF that passes pdf_text.py's strict readability check, including that the paper's title is on its
     first page. If no source gives such a PDF the paper is SKIPPED (counted, with the reason) and the next paper in
     the order is tried.
  5. The sample is made of BATCHES, each a further stretch of the same random order (see BATCHES below). Batch 1 =
     the first 1,090 papers of the order that gave a readable PDF; batch 2 (--batches 2) = the next 1,090, and so
     on. Stopping and starting again is safe: PDFs already in the folder are checked again and counted, and skipped
     papers are not retried unless you ask (--retry-skipped: all of them; --retry-temporary: those skipped only
     because a lookup failed for a temporary reason such as a rate limit; --retry-paper 1001,2550: these papers,
     whatever the reason). In a batch that is not complete yet, a
     retried paper that now works pushes the batch's last paper out (its PDF is moved to
     claude-misc/phase2_set_aside/, and moved back if it is needed again); in a complete batch it joins the batch.
  6. Adding a PDF by hand (e.g. a skipped IEEE paper downloaded through the library): save it as
     recall/data_phase_two/<unique_id>.pdf and run the script again. It is checked like a download (readability and
     title); if it passes and the paper is in the pool it counts (source "added by hand" in the manifest and log)
     for the batch whose stretch of the order holds it -- as in 5., it joins a complete batch and pushes out the
     last paper of a batch that is not complete. If it fails, it is moved to phase2_set_aside/.

BATCHES (phase2_batches.csv; the manifest's column "batch" says which batch each paper is in)
  A batch is complete when it has its number of readable PDFs (--target; default 10% = 1,090), every paper of its
  stretch of the order was tried, and none of them waits on a temporary failure (a rate limit, a time-out, a site
  that refused for the rest of the run): a batch closed without such papers would lack that site's venues.
  --retry-temporary tries them again once the site answers; --settle-temporary closes the batch without them (they
  stay skipped, and one that a later --retry-temporary saves joins it). (dl.acm.org refused from 2026-12-10 11:04
  UTC on, and batch 6 had been closed without its ACM papers; it was set back to open: README_relevance.md.) A run
  that stops asking a site names the papers that site refused before it stopped: their refusal may have been the
  block, not the paper, but they are recorded as ordinary skips; --retry-paper tries them again. Once a batch is
  complete its stretch is fixed (the "first order" and "last order" of phase2_batches.csv, checked against the
  order on every run) and a paper never changes batch: nothing is pushed
  out of a complete batch, and a paper that becomes available inside its stretch later joins it (the batch then
  has more papers than its size; the summary counts them). A PDF of a complete batch that fails a check later
  (e.g. a stricter readability check) leaves it and is not replaced, since the stretch is fixed. The next batch
  starts right after it. --batches N asks for N batches in all; running the same command again only finishes or
  checks them (it never adds a batch). Phase 3 can decide one batch at a time: relevance_qwen.py --phase 3 --batch 2.

SOURCES -- OFFICIAL ONLY: the publisher's or the venue's own site. Never arXiv, repositories (EconStor, university
eprints), Semantic Scholar, author pages or other copies. A PDF is kept only if it was served from the official
site (checked after redirects, against the list OFFICIAL_HOSTS), and only if it carries no mark of another copy
(arXiv's stamp, a repository's cover page: foreign_copy_marks). The same check applies to a PDF added by hand, and
a PDF set aside earlier goes back into the sample only if it is the recorded official download (same SHA-256).
Nothing behind a login, a paywall or a bot check is attempted twice.
  ACM (10.1145, 10.5555)  https://dl.acm.org/doi/pdf/<doi>   (the ACM Digital Library is open access)
  PoPETs                   https://petsymposium.org/popets/<year>/popets-<year>-<nnnn>.pdf
  USENIX / NDSS (no DOI)   the paper's page on usenix.org / ndss-symposium.org -> its PDF link on the same site
  any other DOI            the publisher page the DOI resolves to -> its citation_pdf_url / PDF link on the same
                           site (e.g. policyreview.info, vldb.org, jair.org, link.springer.com)
  IEEE: the official copy is on IEEE Xplore, which refuses automated downloads, so IEEE papers are skipped unless
  you add them by hand (6. above); the summary shows how far that leaves IEEE short of its share of the pool.

FILES
  recall/data_phase_two/<unique_id>.pdf      the PDFs (only PDFs go in this folder)
  claude-misc/phase2_manifest.csv           the saved papers: paper number, ground-truth, batch, title, doi, source
                                            ... (relevance_qwen.py --phase 3 reads the ground truth and batch here)
  claude-misc/phase2_batches.csv            one line per batch: size, stretch of the order, saved, skipped, dates
  claude-misc/phase2_download_log.csv       one line per attempt (newest last): saved / skipped / set aside, reason
  claude-misc/phase2_skips.txt              how many times it had to move on, and why; the batches; pool vs sample
  claude-misc/phase2_skipped.csv            those skipped papers (batch, venue, DOI, why), e.g. to download by hand
  claude-misc/phase2_sample_order.csv       the whole pool in its random order (documents the draw)
  claude-misc/phase2_set_aside/             PDFs that are no longer in the sample (and why: the log)
  claude-misc/text_cache/                   the text of each saved PDF (reused by relevance_qwen.py on QUEST)
"""

import sys

sys.stdout.reconfigure(line_buffering=True)

import argparse
import collections
import concurrent.futures as cf
import csv
import datetime as dt
import glob
import html
import json
import math
import random
import re
import shutil
import threading
import time
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path
from urllib.parse import urljoin, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pdf_text  # noqa: E402

RECALL_DIR = HERE.parent
PROJECT_DIR = RECALL_DIR.parent
CULLING_CSV = PROJECT_DIR / "- release" / "repo" / "data" / "2_culling" / "culling_decisions.csv"
EXPECTED_RECORDS = 10894
SEED_DIRS = ["seed_few_shot_examples/five_relevant", "seed_few_shot_examples/five_not_relevant",
             "seed_phase_one_test/yes_relevant_seed", "seed_phase_one_test/not_relevant_seed"]
NO = "no, not relevant"

USER_AGENT = "sok-recall-phase2/1.0 (academic literature review; python-requests)"
HOST_INTERVAL = {"dl.acm.org": 2.0, "doi.org": 0.5}
DEFAULT_INTERVAL = 1.0
MAX_PDF_BYTES = 80 * 1024 * 1024
MAX_REDIRECTS = 8
BLOCK_AFTER = 5            # this many refusals in a row (401/403/418/451/bot check) -> stop asking that host
SKIP_HOSTS = {"ieeexplore.ieee.org"}   # refuses automated clients (HTTP 418): never asked
NO_LANDING_PAGE = ("10.1109/",)        # DOIs that resolve to IEEE Xplore: doi.org is not asked either
# The publishers' and venues' own hosts. A PDF is kept only if it was served (after redirects) from one of these
# exact host names AND from the site of the route that found it. Together they cover every DOI prefix of the pool:
# ACM (10.1145, 10.5555; PVLDB 10.14778 lands on the ACM DL), PoPETs (10.56553 petsymposium.org; 10.2478 and
# 10.1515 Sciendo / De Gruyter), Internet Policy Review (10.14763), JAIR (10.1613), Springer (10.1007), MIT Press
# (10.1162), and the USENIX and NDSS pages of papers without a DOI. IEEE (10.1109) is never asked (see above).
OFFICIAL_HOSTS = {"dl.acm.org", "petsymposium.org", "www.petsymposium.org", "www.usenix.org", "usenix.org",
                  "files.usenix.org", "www.ndss-symposium.org", "ndss-symposium.org", "policyreview.info",
                  "www.policyreview.info", "sciendo.com", "www.sciendo.com", "www.degruyter.com", "degruyter.com",
                  "www.jair.org", "jair.org", "link.springer.com", "direct.mit.edu", "www.vldb.org", "vldb.org",
                  "content.sciendo.com"}
OFFICIAL_ROUTES = {"ACM DL", "PoPETs site", "venue page", "publisher page (DOI)"}
# DOIs minted by preprint servers and repositories are never followed (none is in the pool; this is a guard):
# arXiv, SSRN, Zenodo, ResearchGate, OSF (3), PsyArXiv, TechRxiv, Preprints.org, Research Square, Authorea,
# figshare, bioRxiv/medRxiv
PREPRINT_DOI_PREFIXES = ("10.48550/", "10.2139/", "10.5281/", "10.13140/", "10.31219/", "10.17605/", "10.31235/",
                         "10.31234/", "10.36227/", "10.20944/", "10.21203/", "10.22541/", "10.6084/", "10.1101/")
TEMP = "(temporary)"       # marks a failure that may go away (rate limit, server error, time-out)
BY_HAND = "added by hand"  # source of a readable PDF found in the folder that this script did not download

# A bot-check ("challenge") page. Checked on HTML only, never on JSON, and on a normal 200 page only through its
# <title> or Cloudflare's challenge script, so a page about CAPTCHAs is not taken for one.
_CHALLENGE_TITLE = re.compile(r"(?is)<title>\s*(?:just a moment|attention required|access denied|are you a robot|"
                              r"verify(?:ing)? you are (?:a )?human|security check|human verification)")
_CHALLENGE_ANY = re.compile(r"(?i)_cf_chl_opt|cf-chl-|captcha|are you a robot|verify you are human")


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  the pool
# ══════════════════════════════════════════════════════════════════════════════════════════════

def _votes(v):
    return re.findall(r"(Coder [A-Z]): ([a-z ,]+?)(?:;|$)", v)


def _dup_members(r):
    return {m.lstrip("C") for m in r["duplicate_group"].split("-") if m.strip()} | {r["cart_id"]}


def _norm_doi(d):
    d = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", d.strip().lower())
    return d.rstrip("/.")


def _norm_title(t):
    t = pdf_text._alnum(html.unescape(t))
    return t if len(t) >= 25 else ""          # short titles ("Keynote", "Panel ...") do not join records


def link_records(rows):
    """cart_id -> all records of the same paper (sorted ids): joined by duplicate_group, by DOI or by title."""
    parent = {r["cart_id"]: r["cart_id"] for r in rows}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb, key=int)] = min(ra, rb, key=int)

    first = {}
    for r in rows:
        for m in _dup_members(r):
            if m in parent:
                join(r["cart_id"], m)
        for key in (("doi", _norm_doi(r["doi"])), ("title", _norm_title(r["title"]))):
            if key[1]:
                if key in first:
                    join(r["cart_id"], first[key])
                else:
                    first[key] = r["cart_id"]
    groups = {}
    for i in parent:
        groups.setdefault(find(i), []).append(i)
    return {i: tuple(sorted(groups[find(i)], key=int)) for i in parent}


def _why_not(members):
    """None if this paper (all its records) belongs in the pool, else the reason it does not."""
    votes = [cv for m in members for cv in _votes(m["votes"])]
    if not all(m["round1_outcome"] == "all voters: not relevant" and
               m["final_culling_decision"] == "not relevant (round 1 agreement)" for m in members):
        return "not double 'not relevant' in round 1"
    if len({c for c, _ in votes}) < 2 or any(v != "not relevant" for _, v in votes):
        return "votes not from two different coders"
    if any(m["advanced_to_deep_coding"] for m in members):
        return "sent to deep coding"
    return None


def build_pool(rows, exclude_ids, prefer=None):
    """One entry per paper in the pool. prefer (cart_id -> rank): the record that names a paper is the best-ranked
    one, so paper numbers stay those of the first draw; else the record with a DOI. Returns (pool, counts of the
    reasons papers were left out, cart_id -> reason for every record left out)."""
    by_id = {r["cart_id"]: r for r in rows}
    group_of = link_records(rows)
    prefer = prefer or {}
    pool, seen, why_out, excluded = [], set(), {}, {}
    for r in rows:
        g = group_of[r["cart_id"]]
        if g in seen:
            continue
        seen.add(g)
        members = [by_id[m] for m in g]
        why = _why_not(members) or ("is a seed PDF (Phase 1)" if any(m in exclude_ids for m in g) else None)
        if why:
            why_out[why] = why_out.get(why, 0) + 1
            for m in g:
                others = [x for x in g if x != m]
                excluded[m] = why + (f" (same paper as record {', '.join(others)})" if others else "")
            continue
        best = min(members, key=lambda m: (m["cart_id"] not in prefer, prefer.get(m["cart_id"], 0),
                                           not m["doi"], not m["url"], int(m["cart_id"])))
        entry = dict(best, group=" ".join(g), n_coders=len({c for m in members for c, _ in _votes(m["votes"])}))
        entry["doi"] = entry["doi"] or next((m["doi"] for m in members if m["doi"]), "")
        entry["url"] = entry["url"] or next((m["url"] for m in members if m["url"]), "")
        pool.append(entry)
    return pool, why_out, excluded


def first_draw_ids(rows, seed_file_names, seed):
    """The random order of the first run (2026-12-08), rebuilt exactly. That run joined records only by
    duplicate_group and matched seed PDFs by file name; its pool, sorted by id and shuffled with the seed, is the
    base of the order, so later corrections of the pool rules do not reshuffle the draw."""
    by_id = {r["cart_id"]: r for r in rows}
    ids, seen = [], set()
    for r in rows:
        g = tuple(sorted(_dup_members(r), key=int))
        if g in seen:
            continue
        seen.add(g)
        members = [by_id[m] for m in g if m in by_id]
        if _why_not(members) is None and not any(m["cart_id"] in seed_file_names for m in members):
            ids.append(min(members, key=lambda m: (not m["doi"], not m["url"], int(m["cart_id"])))["cart_id"])
    ids.sort(key=int)
    random.Random(seed).shuffle(ids)
    return ids


def draw_order(pool, first_ids, seed):
    """The first draw's order, minus papers no longer in the pool, plus new pool papers at random places."""
    entry_of = {m: e for e in pool for m in e["group"].split()}
    order, placed, dropped = [], set(), []
    for pid in first_ids:
        e = entry_of.get(pid)
        if e is None or e["cart_id"] in placed:
            dropped.append((pid, e["cart_id"] if e else None))
            continue
        placed.add(e["cart_id"])
        order.append(e)
    added = [e for e in sorted(pool, key=lambda e: int(e["cart_id"])) if e["cart_id"] not in placed]
    rng = random.Random(seed + 1)
    for e in added:
        order.insert(rng.randint(0, len(order)), e)
    return order, dropped, added


def seed_culling_ids(rows, cache_dir):
    """Culling ids of the seed PDFs. A seed file is the record its name gives if that record's title is on the
    PDF's first page; otherwise (a few seed files are numbered by the seed list) the record whose title is."""
    title_of = {r["cart_id"]: r["title"] for r in rows}
    norm = [(r["cart_id"], _norm_title(r["title"])) for r in rows]
    ids, names, notes = set(), set(), []
    for d in SEED_DIRS:
        for p in sorted(glob.glob(str(RECALL_DIR / d / "*.pdf"))):
            stem = Path(p).stem
            names.add(stem)
            pages = pdf_text.load_or_extract(p, cache_dir)["pages"]
            first = pages[:1] + pdf_text.drop_front_matter(pages)[:2]
            if stem in title_of and pdf_text.title_match(title_of[stem], first) >= pdf_text.READABILITY["min_title_match"]:
                ids.add(stem)
                continue
            text = "".join(pdf_text._alnum(x)[:4000] for x in first)
            hits = [cid for cid, t in norm if t and t in text]          # titles of 25+ letters only
            if not hits:
                hits = [cid for cid, t in norm if t and pdf_text.title_match(title_of[cid], first) >= 0.95]
            ids.update(hits)
            notes.append(f"{d.split('/')[-1]}/{Path(p).name} is not culling record {stem} (that title is not on "
                         f"the PDF); " + (f"the PDF is record {', '.join(hits)}" if hits else
                                          "no culling record has the PDF's title (the paper is not in the culling table)"))
    return ids, names, notes


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  polite HTTP
# ══════════════════════════════════════════════════════════════════════════════════════════════

def _site(host):
    return ".".join(host.split(".")[-2:])


def _host(url):
    """The host name of a URL (lower case, no port), or ''."""
    try:
        return (urlparse(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def official_host(url) -> bool:
    return _host(url) in OFFICIAL_HOSTS


# Marks that a PDF is a copy from somewhere other than the publisher or venue. Strong marks only: arXiv's page-1
# stamp, and the cover pages / stamps that repositories add. Checked on 40 known copies (18 from arXiv, 4 from
# EconStor, 1 from QUT eprints: all caught; 17 originals from policyreview.info: none caught) and on the 1,079
# official PDFs downloaded before (none caught).
_ARXIV_STAMP = re.compile(r"arXiv:\s*(?:\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?\s*\[[^\]\n]{2,25}\]"
                          r"\s*\d{1,2}\s+[A-Z][a-z]{2}\s+\d{4}", re.I)
_COPY_MARKS = [
    ("an EconStor cover page", re.compile(r"econstor|Leibniz-Informationszentrum Wirtschaft|Standard-Nutzungsbedingungen",
                                          re.I)),
    ("a repository cover page", re.compile(r"This file was downloaded from|This version is available at", re.I)),
    ("an SSRN stamp", re.compile(r"Electronic copy available at|ssrn\.com/abstract", re.I)),
    ("a ResearchGate cover page", re.compile(r"See discussions, stats,? and author profiles|researchgate\.net/publication",
                                             re.I)),
    ("a HAL cover page", re.compile(r"HAL Id\s*:|archives-ouvertes\.fr|archive ouverte pluridisciplinaire", re.I)),
]


def foreign_copy_marks(path) -> str:
    """'' if nothing shows that this PDF is a copy from somewhere other than the publisher or venue; else what does
    (arXiv's stamp in the page-1 margin or on page 1, arXiv's PDF tools in the file's Creator/Producer, or a
    repository's cover page or stamp on the first two pages). A PDF that cannot be opened gives '' (the readability
    check has already passed it)."""
    try:
        import pypdfium2 as pdfium             # comes with Docling
        doc = pdfium.PdfDocument(str(path))
    except Exception:                          # noqa: BLE001
        return ""
    try:
        meta = doc.get_metadata_dict() or {}
        tools = f"{meta.get('Creator', '')} {meta.get('Producer', '')}".strip()
        if "arxiv" in tools.lower():
            return f"made by arXiv's PDF tools ({tools[:60]})"
        texts = []
        for i in range(min(2, len(doc))):
            page = doc[i]
            tp = page.get_textpage()
            try:
                texts.append(tp.get_text_range())
                if i == 0:
                    w, h = page.get_size()
                    mw = min(72.0, w * 0.13)
                    margin = tp.get_text_bounded(0, 0, mw, h) + " " + tp.get_text_bounded(w - mw, 0, w, h)
                    if "arxiv" in margin.lower():
                        return "arXiv's stamp in the page-1 margin"
            finally:
                tp.close()
                page.close()
        if texts and _ARXIV_STAMP.search(texts[0]):
            return "arXiv's stamp on page 1"
        both = "\n".join(texts)
        for what, rx in _COPY_MARKS:
            m = rx.search(both)
            if m:
                return f"{what} ('{both[m.start():m.end() + 40].splitlines()[0][:70]}')"
        return ""
    except Exception:                          # noqa: BLE001
        return ""
    finally:
        doc.close()


class Http:
    def __init__(self):
        import requests
        self.requests = requests
        self.local = threading.local()
        self.lock = threading.Lock()
        self.next_ok = {}
        self.refusals = {}
        self.blocked = set()

    def _session(self):
        if not hasattr(self.local, "s"):
            s = self.requests.Session()
            s.headers.update({"User-Agent": USER_AGENT, "Accept": "application/pdf,text/html,application/json;q=0.9,*/*;q=0.5"})
            self.local.s = s
        return self.local.s

    def _wait(self, host):
        gap = HOST_INTERVAL.get(host, DEFAULT_INTERVAL)
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next_ok.get(host, 0.0))
            self.next_ok[host] = t + gap
        if t > now:
            time.sleep(t - now)

    def _refused(self, host, refused):
        with self.lock:
            if refused:
                self.refusals[host] = self.refusals.get(host, 0) + 1
                if self.refusals[host] >= BLOCK_AFTER and host not in self.blocked:
                    self.blocked.add(host)
                    print(f"   [host] {host} refused {BLOCK_AFTER} requests in a row: not asking it again this run")
            else:
                self.refusals[host] = 0

    def get(self, url, want_pdf=False, timeout=(15, 60)):
        """Returns (kind, payload, final url): kind = 'pdf' (bytes), 'html'/'json' (text), or 'fail' (reason).
        Redirects are followed one hop at a time, so a host that refuses automated clients is never contacted
        and every host's pause between requests applies. '(temporary)' in a reason = worth trying another day."""
        tries, hops = 0, 0
        while True:
            host = urlparse(url).netloc.lower()
            if host in SKIP_HOSTS:
                return "fail", f"{host} refuses automated downloads (not asked)", url
            if host in self.blocked:
                return "fail", f"{host} not asked (it refused {BLOCK_AFTER} requests in a row this run) {TEMP}", url
            self._wait(host)
            try:
                r = self._session().get(url, timeout=timeout, stream=True, allow_redirects=False)
            except self.requests.RequestException as e:
                if tries < 1:                   # one more try after a pause for time-outs / dropped connections
                    tries += 1
                    time.sleep(5)
                    continue
                return "fail", f"{type(e).__name__} at {host} {TEMP}", url
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                r.close()
                hops += 1
                if hops > MAX_REDIRECTS:
                    return "fail", f"more than {MAX_REDIRECTS} redirects", url
                url = urljoin(url, r.headers["location"])
                continue
            if r.status_code in (429, 503):
                head = self._read(r, 20000)
                r.close()
                if _CHALLENGE_ANY.search(head) or _CHALLENGE_TITLE.search(head):
                    self._refused(host, True)
                    return "fail", f"bot check page (HTTP {r.status_code}) from {host}", url
                if tries < 2:
                    tries += 1
                    try:
                        pause = min(60, max(5, int(r.headers.get("retry-after", ""))))
                    except ValueError:
                        pause = 15 * tries
                    time.sleep(pause)
                    continue
                return "fail", f"HTTP {r.status_code} from {host} (rate limited) {TEMP}", url
            if r.status_code in (401, 402, 403, 418, 451):
                r.close()
                self._refused(host, True)
                return "fail", f"HTTP {r.status_code} from {host}", url
            if r.status_code >= 500:
                r.close()
                return "fail", f"HTTP {r.status_code} from {host} {TEMP}", url
            if r.status_code != 200:
                r.close()
                return "fail", f"HTTP {r.status_code} from {host}", url
            data, size = [], 0
            try:
                for chunk in r.iter_content(1 << 16):
                    data.append(chunk)
                    size += len(chunk)
                    if size > MAX_PDF_BYTES:
                        r.close()
                        return "fail", "file larger than 80 MB", url
            except self.requests.RequestException as e:
                if tries < 1:
                    tries += 1
                    time.sleep(5)
                    continue
                return "fail", f"download cut off ({type(e).__name__}) at {host} {TEMP}", url
            body = b"".join(data)
            if b"%PDF-" in body[:1024]:
                self._refused(host, False)
                return "pdf", body, url
            ctype = (r.headers.get("content-type", "").split(";")[0] or "unknown").strip()
            text = body.decode(r.encoding or "utf-8", errors="replace")
            if "json" in ctype:
                self._refused(host, False)
                return ("fail", f"not a PDF ({ctype}) from {host}", url) if want_pdf else ("json", text, url)
            if _CHALLENGE_TITLE.search(text[:5000]) or "_cf_chl_opt" in text[:30000]:
                self._refused(host, True)
                return "fail", f"bot check page from {host}", url
            self._refused(host, False)
            if want_pdf:
                return "fail", f"not a PDF ({ctype}) from {host}", url
            return "html", text, url

    @staticmethod
    def _read(r, n):
        try:
            return next(r.iter_content(n), b"").decode("utf-8", errors="replace")
        except Exception:                      # noqa: BLE001
            return ""


def pdf_links_from_html(page_html, base_url):
    """The page's citation_pdf_url meta tag first (the publisher's own pointer to the PDF), then links to .pdf
    files on the same site that look like the paper (not slides). Links to other sites (e.g. a Google Scholar
    search in a reference list) are not followed."""
    out = []
    site = _site(urlparse(base_url).netloc.lower())
    for m in re.finditer(r"<meta[^>]+>", page_html, re.I):
        tag = m.group(0)
        if re.search(r"""name\s*=\s*["']citation_pdf_url["']""", tag, re.I):
            c = re.search(r"""content\s*=\s*["']([^"']+)["']""", tag, re.I)
            if c:
                u = urljoin(base_url, html.unescape(c.group(1)))
                if _site(urlparse(u).netloc.lower()) == site:      # the publisher's own copy only
                    out.append(u)
    hrefs = [urljoin(base_url, html.unescape(h)) for h in re.findall(r"""href\s*=\s*["']([^"']+\.pdf)["']""", page_html, re.I)]
    bad = re.compile(r"(?i)slides|poster|presentation|full_proceedings|proceedings\.pdf|interior|cover|errata|_ae\b|artifact"
                     r"|suppl|downloadSupplement")
    hrefs = [h for h in hrefs if _site(urlparse(h).netloc.lower()) == site and not bad.search(h)]
    # the final paper before a prepublication copy (USENIX posts 'prepub' PDFs before the proceedings)
    hrefs.sort(key=lambda h: (1 if "prepub" in h.lower() else 0, 0 if re.search(r"(?i)paper", h) else 1, len(h)))
    for h in hrefs:
        if h not in out:
            out.append(h)
    return [u for u in out if "google." not in urlparse(u).netloc.lower()][:4]


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  sources for one paper
# ══════════════════════════════════════════════════════════════════════════════════════════════

VENUE_SITES = ("usenix.org", "ndss-symposium.org")     # papers without a DOI: their page on the venue's own site


def _popets_pdf(dl):
    """PoPETs DOIs (10.2478 / 10.1515 / 10.56553 + popets-YYYY-NNNN) -> the PDF on petsymposium.org, else ''."""
    prefix, _, rest = dl.partition("/")
    parts = rest.split("-")
    if (prefix in ("10.2478", "10.1515", "10.56553") and len(parts) == 3 and parts[0] == "popets"
            and len(parts[1]) == 4 and parts[1].isdigit() and len(parts[2]) == 4 and parts[2].isdigit()):
        return f"https://petsymposium.org/popets/{parts[1]}/popets-{parts[1]}-{parts[2]}.pdf"
    return ""


def candidate_sources(paper, http, trail):
    """Yields (route name, url, official site) one at a time; later ones are only computed if earlier ones failed.
    OFFICIAL SOURCES ONLY: the publisher's or the venue's own site (ACM DL, petsymposium.org, usenix.org,
    ndss-symposium.org, or the publisher page the DOI resolves to). Never arXiv, repositories, Semantic Scholar or
    other copies. fetch_one keeps a PDF only if it was served from the official site (checked after redirects).
    Lookups that fail or find nothing are noted in trail, so the log says why a paper was skipped."""
    doi = paper["doi"].strip()
    url = paper["url"].strip()
    dl = doi.lower()
    seen = set()
    if dl.startswith(("10.1145/", "10.5555/")):
        u = f"https://dl.acm.org/doi/pdf/{doi}"
        seen.add(u)
        yield "ACM DL", u, "acm.org"
    pp = _popets_pdf(dl)
    if pp:
        seen.add(pp)
        yield "PoPETs site", pp, "petsymposium.org"
    venue_url = bool(url) and _site(urlparse(url).netloc.lower()) in VENUE_SITES
    if url and not doi and venue_url:
        kind, page, final = http.get(url)
        site = _site(urlparse(final or url).netloc.lower())
        if kind == "html":
            links = pdf_links_from_html(page, final or url)
            if not links:
                trail.append("venue page: no link to the paper's PDF")
            for link in links:
                seen.add(link)
                yield "venue page", link, site
        elif kind == "pdf":
            yield "venue page", url, site
        else:
            trail.append(f"venue page: {page}")
    if doi:
        if dl.startswith(NO_LANDING_PAGE):
            trail.append("IEEE: the official copy is on IEEE Xplore, which refuses automated downloads (not asked)")
            return
        if dl.startswith(PREPRINT_DOI_PREFIXES):
            trail.append("the DOI is a preprint server's or repository's, not a publisher's (not asked)")
            return
        kind, page, final = http.get(f"https://doi.org/{doi}")
        site = _site(urlparse(final).netloc.lower())
        if kind == "html":
            links = [u for u in pdf_links_from_html(page, final) if u not in seen
                     and urlparse(u).netloc.lower() not in SKIP_HOSTS]
            if not links:
                trail.append(f"publisher page ({urlparse(final).netloc}): no PDF link")
            for link in links:
                seen.add(link)
                yield "publisher page (DOI)", link, site
        elif kind == "pdf":
            yield "publisher page (DOI)", f"https://doi.org/{doi}", site
        else:
            trail.append(f"publisher page (DOI): {page}")
    elif url and not venue_url:
        trail.append(f"no DOI, and the corpus URL is not on a venue's own site ({urlparse(url).netloc})")


def _check(path, cache, title):
    d = pdf_text.load_or_extract(path, cache_dir=cache, expected_title=title)
    return d["sha256"], d["report"]


def _check_args(args):
    return _check(*args)


def _saved_row(route, url, rep, sha, trail):
    return {"status": "saved", "route": route, "pdf_url": url, "reason": " | ".join(trail), "pages": rep["pages"],
            "words": rep["words"], "title_match": rep["title_match"], "sha256": sha}


def fetch_one(paper, http, out_dir: Path, cache_dir: Path, procs, aside_dir: Path, last_saved=None):
    """Try the sources for one paper until one gives a readable PDF. Returns a log row. Raises BrokenProcessPool
    if the PDF-parsing processes died, or pdf_text.OCRUnavailable if the OCR of the hidden-text check does not work
    in this Python (the run must stop: it is not the PDF's fault). last_saved = the newest
    'saved' log row of this paper (for a PDF set aside by an earlier run)."""
    pid = paper["cart_id"]
    final = out_dir / f"{pid}.pdf"
    tmp = out_dir / f".{pid}.part"
    trail = []
    old = aside_dir / f"{pid}.pdf"             # set aside by an earlier run: use it again if it still passes
    if old.exists():
        prev = last_saved or {}
        if (prev.get("sha256") and prev["sha256"] == pdf_text.sha256_file(old)
                and prev.get("route") in OFFICIAL_ROUTES and official_host(prev.get("pdf_url", ""))):
            sha, rep = procs.submit(_check, str(old), str(cache_dir), paper["title"]).result(timeout=600)
            if rep["readable"] and not foreign_copy_marks(old):
                shutil.move(str(old), str(final))
                trail.append(f"restored from phase2_set_aside (downloaded {prev.get('time', '')} UTC from the "
                             f"official site)")
                return _saved_row(prev["route"], prev["pdf_url"], rep, sha, trail)
        else:
            trail.append("phase2_set_aside holds a PDF of this paper that is not a recorded official download "
                         "(not used)")
    for route, url, site in candidate_sources(paper, http, trail):
        kind, payload, got = http.get(url, want_pdf=True)
        if kind != "pdf":
            trail.append(f"{route}: {payload}")
            continue
        served = _site(_host(got or url))
        if served != site or not official_host(got or url):
            trail.append(f"{route}: the PDF came from {_host(got or url) or '?'}, not an official site "
                         f"(the publisher's or venue's own host)")
            continue
        tmp.write_bytes(payload)
        try:
            sha, rep = procs.submit(_check, str(tmp), str(cache_dir), paper["title"]).result(timeout=600)
        except (BrokenProcessPool, pdf_text.OCRUnavailable, pdf_text.DoclingMissing):
            tmp.unlink(missing_ok=True)
            raise
        except cf.TimeoutError:
            tmp.unlink(missing_ok=True)
            trail.append(f"{route}: the PDF took over 10 minutes to parse (not readable)")
            continue
        except Exception as e:                  # noqa: BLE001 -- a PDF the parser chokes on is unreadable
            tmp.unlink(missing_ok=True)
            trail.append(f"{route}: could not be parsed ({type(e).__name__})")
            continue
        if not rep["readable"]:
            tmp.unlink(missing_ok=True)
            trail.append(f"{route}: not readable ({rep['reasons']})")
            continue
        mark = foreign_copy_marks(tmp)
        if mark:
            tmp.unlink(missing_ok=True)
            trail.append(f"{route}: not the publisher's or venue's copy ({mark})")
            continue
        tmp.replace(final)
        return _saved_row(route, got or url, rep, sha, trail)
    if not trail:
        trail.append("no source to try (no DOI and no venue page)")
    return {"status": "skipped", "route": "", "pdf_url": "", "reason": " | ".join(trail)}


def skip_category(reason: str) -> str:
    r = reason.lower()
    if "not readable" in r or "could not be parsed" in r:
        return "downloaded, but the PDF failed the readability check"
    if TEMP in r:
        return "a lookup or download failed for a temporary reason (rate limit, server error, time-out)"
    if "no source to try" in r:
        return "no DOI and no venue page to download from"
    if "not a pdf" in r:
        return "no open PDF found (links gave web pages, not PDFs)"
    if "http 4" in r or "bot check" in r or "refused" in r:
        return "no open PDF found (publisher refused / not found)"
    if "ieee xplore" in r:
        return "IEEE: the official copy is only on IEEE Xplore (refuses automated downloads; not asked)"
    if "not the official site" in r or "not on a venue's own site" in r:
        return "no official copy (only copies on other sites)"
    if "no open copy listed" in r or "no pdf link" in r or "no link to the paper's pdf" in r:
        return "no official open PDF found (the publisher or venue page links no PDF)"
    return "no official open PDF found (other)"


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  batches (phase2_batches.csv)
# ══════════════════════════════════════════════════════════════════════════════════════════════

BATCH_COLUMNS = ["batch", "size", "status", "first order", "last order", "first paper", "last paper", "saved",
                 "joined later", "skipped", "opened (UTC)", "complete (UTC)", "note"]
COMPLETE, OPEN = "complete", "open"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def read_batches(path: Path, order):
    """The batches of phase2_batches.csv ([] if there is no such file yet), checked: numbered 1, 2, 3 ...; the
    complete ones first, each starting right after the one before; and the first and last paper of each complete
    batch still at the places of the order it recorded, so the random order has not changed under it."""
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    batches, next_first = [], 1
    for i, r in enumerate(rows, 1):
        where = f"{path.name}, batch {r.get('batch', '?')}"
        if (r.get("batch") or "").strip() != str(i):
            sys.exit(f"[FATAL] {where}: the batches must be numbered 1, 2, 3 ... in order")
        b = {"batch": i, "size": int(r["size"]), "status": (r.get("status") or "").strip(),
             "opened": r.get("opened (UTC)", ""), "complete": r.get("complete (UTC)", ""), "note": r.get("note", "")}
        if b["status"] == COMPLETE:
            if batches and batches[-1]["status"] != COMPLETE:
                sys.exit(f"[FATAL] {where}: complete, but batch {i - 1} before it is not")
            b["first"], b["last"] = int(r["first order"]), int(r["last order"])
            if b["first"] != next_first or not b["first"] <= b["last"] <= len(order):
                sys.exit(f"[FATAL] {where}: orders {b['first']:,}-{b['last']:,} do not start right after the batch "
                         f"before it (order {next_first:,}) or run past the end of the order ({len(order):,})")
            for key, place in (("first paper", b["first"]), ("last paper", b["last"])):
                if order[place - 1]["cart_id"] != (r.get(key) or "").strip():
                    sys.exit(f"[FATAL] {where}: place {place:,} of the random order is now paper "
                             f"{order[place - 1]['cart_id']}, but the batch recorded paper {r.get(key)} there. The "
                             f"order changed (the pool rules or the culling table?), so the batches no longer hold.")
            next_first = b["last"] + 1
        elif b["status"] != OPEN:
            sys.exit(f"[FATAL] {where}: status must be '{COMPLETE}' or '{OPEN}', not {b['status']!r}")
        batches.append(b)
    return batches


def batch_spans(batches, order, status):
    """Walk the order batch by batch. A complete batch covers its fixed stretch: its papers not tried yet (only
    papers being retried) are to be tried, and whatever they give joins it. An open batch starts right after the
    batch before it and takes the first <size> papers that are saved or not tried yet, skipping the skipped ones.
    Returns (papers to try next, {batch: (first, last place (0-based), size reached)}, every batch reached its
    size). The stretch of an open batch that has not reached its size runs to the end of the order."""
    need, spans, start = [], {}, 0
    for b in batches:
        if b["status"] == COMPLETE:
            lo, hi = b["first"] - 1, b["last"] - 1
            need += [order[i] for i in range(lo, hi + 1) if status.get(order[i]["cart_id"]) is None]
            spans[b["batch"]] = (lo, hi, True)
            start = hi + 1
            continue
        count, hi = 0, None
        for i in range(start, len(order)):
            s = status.get(order[i]["cart_id"])
            if s == "skipped":
                continue
            count += 1
            if s is None:
                need.append(order[i])
            if count >= b["size"]:
                hi = i
                break
        if hi is None:
            spans[b["batch"]] = (start, len(order) - 1, False)
            for later in batches[b["batch"]:]:
                spans[later["batch"]] = (len(order), len(order) - 1, False)    # nothing left for later batches
            return need, spans, False
        spans[b["batch"]] = (start, hi, True)
        start = hi + 1
    return need, spans, True


def temporary(row) -> bool:
    """A skip that may go away (rate limit, server error, time-out, a site not asked after it refused for the rest
    of the run): --retry-temporary tries the paper again."""
    return TEMP in (row or {}).get("reason", "")


def refused_by(reason: str, host: str) -> bool:
    """One of the sources in this skip reason was refused by host (HTTP 401/402/403/418/451 or a bot check page):
    the answers that, BLOCK_AFTER times in a row, make a run stop asking the host."""
    for part in reason.split(" | "):
        if part.endswith(f" from {host}") and ("bot check page" in part or
                                               any(f"HTTP {c} from {host}" in part for c in (401, 402, 403, 418, 451))):
            return True
    return False


def temporary_skips(batches, spans, order, skipped):
    """{open batch: papers of its stretch skipped for a temporary reason}, for the open batches that have any."""
    out = {}
    for b in batches:
        if b["status"] == COMPLETE:
            continue
        lo, hi, _ = spans.get(b["batch"], (len(order), len(order) - 1, False))
        k = sum(1 for i in range(lo, hi + 1) if temporary(skipped.get(order[i]["cart_id"])))
        if k:
            out[b["batch"]] = k
    return out


def close_batches(batches, spans, order, status, saved, skipped, settle=False):
    """Open batches become complete, in order, once their stretch of the order is settled: their size is reached,
    every paper of the stretch was saved or skipped (none untried or still running), and none was skipped for a
    temporary reason (unless settle: --settle-temporary). Returns those closed."""
    closed = []
    for b in batches:
        if b["status"] == COMPLETE:
            continue
        lo, hi, reached = spans.get(b["batch"], (0, -1, False))
        ids = [order[i]["cart_id"] for i in range(lo, hi + 1)]
        if not reached or any(status.get(p) not in ("saved", "skipped") for p in ids):
            break
        if not settle and any(status.get(p) == "skipped" and temporary(skipped.get(p)) for p in ids):
            break       # a site refused or timed out: the batch waits until these papers are tried again
        times = [saved[p].get("time", "") for p in ids if p in saved]
        b.update(status=COMPLETE, first=lo + 1, last=hi + 1, complete=max([t for t in times if t] or [utc_now()]))
        closed.append(b)
    return closed


def batch_of_place(spans):
    """place in the order (0-based) -> the batch whose stretch holds it ('' past the last batch)."""
    stretches = sorted((lo, hi, bn) for bn, (lo, hi, _) in spans.items())

    def find(i):
        for lo, hi, bn in stretches:
            if lo <= i <= hi:
                return bn
        return ""
    return find


def batch_rows(batches, spans, order, saved, skipped):
    """The lines of phase2_batches.csv (and of the batch table in phase2_skips.txt)."""
    pos = {e["cart_id"]: i for i, e in enumerate(order)}
    rows = []
    for b in batches:
        lo, hi, _ = spans.get(b["batch"], (len(order), len(order) - 1, False))
        sv = [r for p, r in list(saved.items()) if lo <= pos.get(p, -1) <= hi]
        late = sum(1 for r in sv if b["status"] == COMPLETE and b["complete"] and r.get("time", "") > b["complete"])
        row = {"batch": b["batch"], "size": b["size"], "status": b["status"], "saved": len(sv), "joined later": late,
               "skipped": sum(1 for p in list(skipped) if lo <= pos.get(p, -1) <= hi),
               "opened (UTC)": b["opened"], "complete (UTC)": b["complete"], "note": b["note"]}
        if b["status"] == COMPLETE:
            row.update({"first order": b["first"], "last order": b["last"],
                        "first paper": order[b["first"] - 1]["cart_id"], "last paper": order[b["last"] - 1]["cart_id"]})
        elif lo < len(order):
            row["first order"] = lo + 1          # an open batch: where it starts now (its end is not known yet)
        rows.append(row)
    return rows


def write_batches(path: Path, rows):
    tmp = path.with_suffix(".csv.part")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=BATCH_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  main
# ══════════════════════════════════════════════════════════════════════════════════════════════

LOG_COLUMNS = ["order", "paper number", "status", "route", "pdf_url", "reason", "pages", "words", "title_match",
               "sha256", "title", "doi", "url", "venue", "year", "time"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--culling-csv", default=str(CULLING_CSV))
    ap.add_argument("--out-dir", default=str(RECALL_DIR / "data_phase_two"))
    ap.add_argument("--log-dir", default=str(HERE), help="where the manifest, log and skips files go")
    ap.add_argument("--batches", type=int, default=0,
                    help="how many batches the sample should have in all; each new batch is the next --target "
                         "readable papers of the same random order (--batches 2 = grab another 10%%). Without it: "
                         "finish the open batch, or check the sample. Running it again never adds a batch.")
    ap.add_argument("--target", type=int, default=0,
                    help="readable PDFs per NEW batch (default: ceil(10%% of the records) = 1,090; batches that "
                         "exist keep their size)")
    ap.add_argument("--seed", type=int, default=2273, help="random order of the pool")
    ap.add_argument("--workers", type=int, default=4, help="papers handled at the same time")
    ap.add_argument("--retry-skipped", action="store_true", help="try again every paper an earlier run skipped")
    ap.add_argument("--retry-temporary", action="store_true",
                    help="try again papers skipped only for a temporary reason (rate limit, server error, time-out)")
    ap.add_argument("--retry-paper", default="", metavar="N,N",
                    help="try again these skipped papers (paper numbers, comma-separated), whatever the reason")
    ap.add_argument("--settle-temporary", action="store_true",
                    help="close a batch even though papers of its stretch were skipped for a temporary reason (they "
                         "stay skipped; one a later --retry-temporary saves joins the batch). Without it such a "
                         "batch stays open until they are tried again")
    ap.add_argument("--max-tries", type=int, default=0, help="stop after trying this many papers (tests)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    try:                                        # Docling must import here: else every new PDF would count as unreadable
        pdf_text._converter(False)
        __import__("pypdfium2")                 # counts the pages (comes with Docling)
    except (pdf_text.DoclingMissing, ImportError) as ex:
        sys.exit(f"[FATAL] {ex}\n        Run this script with the Python that has Docling: ~/venv-docling/bin/python "
                 f"phase2_download.py (README_relevance.md: the Phase 2 setup).")

    out_dir, log_dir = Path(a.out_dir).resolve(), Path(a.log_dir).resolve()
    cache_dir = HERE / "text_cache"
    aside_dir = log_dir / "phase2_set_aside"
    with open(a.culling_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    n = len(rows)
    print(f"[CORPUS] {a.culling_csv}\n[CORPUS] {n:,} records in the culling corpus "
          f"({'matches' if n == EXPECTED_RECORDS else 'DOES NOT match'} the expected {EXPECTED_RECORDS:,})")
    new_size = a.target or math.ceil(0.10 * n)
    print(f"[BATCH SIZE] 10% of {n:,} = {0.1 * n:,.1f} -> {new_size:,} papers per batch" if not a.target
          else f"[BATCH SIZE] {new_size} papers per new batch (--target)")

    try:
        seed_ids, seed_names, seed_notes = seed_culling_ids(rows, cache_dir)
    except pdf_text.OCRUnavailable as ex:
        print(f"[FATAL] stopped before downloading: {ex}. No record was changed. Fix this Python's Docling / RapidOCR "
              f"install first (README_relevance.md: the Phase 2 setup and its pinned versions).")
        sys.exit(2)
    print(f"[SEEDS] {len(seed_names)} seed PDFs = culling records {len(seed_ids)}")
    for s in seed_notes:
        print(f"   {s}")
    first_ids = first_draw_ids(rows, seed_names, a.seed)
    rank = {pid: i for i, pid in enumerate(first_ids)}
    pool, why_out, excluded = build_pool(rows, seed_ids, prefer=rank)
    print(f"[POOL] {len(pool):,} papers double-voted 'no, not relevant' by two coders, after leaving out: "
          + "; ".join(f"{k}: {v:,}" for k, v in why_out.items()))
    order, dropped, added = draw_order(pool, first_ids, a.seed)
    pos = {e["cart_id"]: i for i, e in enumerate(order)}
    changes = []
    for pid, same in dropped:
        changes.append(f"dropped {pid:>6} (place {rank[pid] + 1:,} of the first draw): "
                       + (f"same paper as {same}, earlier in the order" if same else excluded.get(pid, "?")))
    for e in added:
        changes.append(f"added   {e['cart_id']:>6} at place {pos[e['cart_id']] + 1:,}: in the pool under the corrected rules")
    print(f"[ORDER] the first draw's order ({len(first_ids):,} papers) with {len(dropped)} dropped and {len(added)} added:")
    for c in changes:
        print(f"   {c}")
    log_dir.mkdir(parents=True, exist_ok=True)
    with open(log_dir / "phase2_sample_order.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order", "paper number", "title", "doi", "url", "venue", "year", "duplicate records"])
        for i, r in enumerate(order, 1):
            w.writerow([i, r["cart_id"], r["title"], r["doi"], r["url"], r["venue"], r["year"], r["group"]])
    batches_path = log_dir / "phase2_batches.csv"
    batches = read_batches(batches_path, order)
    for b in batches:
        print(f"[BATCH {b['batch']}] {b['status']}, {b['size']:,} papers"
              + (f", orders {b['first']:,}-{b['last']:,} of the random order (complete {b['complete']} UTC)"
                 if b["status"] == COMPLETE else f" (opened {b['opened']} UTC)"))
    if a.batches and a.batches < len(batches):
        print(f"[NOTE] --batches {a.batches}: the sample already has {len(batches)} batches (batches are never removed)")
    if a.dry_run:
        start = 0
        if not batches:
            print(f"[DRY RUN] no {batches_path.name} yet: the next run makes batch 1 = the first {new_size:,} "
                  f"readable papers of the order (the PDFs already in the folder count)")
            if a.batches > 1:
                print(f"[DRY RUN] --batches {a.batches}: batches 2-{a.batches} would follow it")
        elif a.batches > len(batches):
            if batches[-1]["status"] == COMPLETE:
                start = batches[-1]["last"]
                print(f"[DRY RUN] --batches {a.batches}: batch {len(batches) + 1} would start at order {start + 1:,} "
                      f"({len(order) - start:,} papers of the order are left); its first papers:")
            else:
                print(f"[DRY RUN] --batches {a.batches}: batch {len(batches) + 1} would start where the open batch "
                      f"{batches[-1]['batch']} ends")
        for i, r in enumerate(order[start:start + 15], start + 1):
            print(f"  {i:>5}. {r['cart_id']:>6}  {r['venue'][:10]:10} {r['doi'] or r['url'][:45]:45}  {r['title'][:60]}")
        print(f"[DRY RUN] wrote {log_dir / 'phase2_sample_order.csv'}; nothing downloaded or moved")
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "phase2_download_log.csv"
    previous, last_saved, nonofficial_sha, first_time = {}, {}, set(), ""
    if log_path.exists():
        with open(log_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                previous[r["paper number"]] = r          # the newest line per paper wins
                first_time = min(first_time or r.get("time", ""), r.get("time", "") or first_time)
                if r.get("status") == "saved":
                    last_saved[r["paper number"]] = r    # the newest download of each paper
                    if (r.get("route") not in OFFICIAL_ROUTES and r.get("route") != BY_HAND and r.get("sha256")
                            and not official_host(r.get("pdf_url", ""))):
                        nonofficial_sha.add(r["sha256"])  # e.g. the arXiv / repository copies removed earlier

    # ---- the batches: batch 1 is made on the first run (of the PDFs already downloaded, if any); --batches N
    # opens the batches still missing. They are written to phase2_batches.csv once the folder has been checked.
    now = utc_now()
    if not batches:
        batches = [{"batch": 1, "size": new_size, "status": OPEN, "opened": first_time or now, "complete": "",
                    "note": "made of the PDFs downloaded before batches existed" if last_saved else ""}]
        print(f"[BATCH 1] made: the first {new_size:,} readable papers of the order"
              + (" (the PDFs downloaded so far)" if last_saved else ""))
    while len(batches) < a.batches:
        batches.append({"batch": len(batches) + 1, "size": new_size, "status": OPEN, "opened": now, "complete": "",
                        "note": ""})
        print(f"[BATCH {len(batches)}] opened: the next {new_size:,} readable papers of the order "
              f"(another {new_size / n:.0%} of the {n:,} records)")
    target = sum(b["size"] for b in batches)

    lock = threading.Lock()
    status, saved, skipped = {}, {}, {}
    started = time.time()
    by_id = {e["cart_id"]: e for e in order}
    culled = {r["cart_id"]: r for r in rows}

    def record(e, res):
        row = {"order": pos[e["cart_id"]] + 1 if e["cart_id"] in pos else "", "paper number": e["cart_id"],
               "title": e.get("title", ""), "doi": e.get("doi", ""), "url": e.get("url", ""),
               "venue": e.get("venue", ""), "year": e.get("year", ""),
               "time": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")}
        row.update(res)
        with lock:
            if res["status"] == "saved":
                saved[e["cart_id"]] = row
                skipped.pop(e["cart_id"], None)
            elif res["status"] == "skipped":
                skipped[e["cart_id"]] = row
            exists = log_path.exists() and log_path.stat().st_size > 0
            with open(log_path, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=LOG_COLUMNS, extrasaction="ignore")
                if not exists:
                    w.writeheader()
                w.writerow(row)

    def set_aside(pdf: Path, pid: str, why: str):
        aside_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(pdf), str(aside_dir / pdf.name))
        e = by_id.get(pid) or dict(culled.get(pid, {}), cart_id=pid)
        record(e, {"status": "set aside", "route": "", "pdf_url": "", "reason": why})
        saved.pop(pid, None)
        status.pop(pid, None)
        print(f"[SET ASIDE] {pdf.name}: {why}")

    for p in out_dir.glob(".*.part"):           # an interrupted download
        p.unlink()
    for p in out_dir.glob(".*.unreadable"):     # left by an older version of this script
        aside_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(aside_dir / (p.name.lstrip(".").replace(".unreadable", "") + ".unreadable.pdf")))

    http = Http()
    aborted = ""
    with cf.ProcessPoolExecutor(max_workers=max(1, a.workers)) as procs:
        # PDFs already in the folder (from an earlier run) count if the paper is in the pool and still passes
        existing = sorted(out_dir.glob("*.pdf"), key=lambda p: p.name)
        try:
            checks = list(procs.map(_check_args, [(str(p), str(cache_dir), by_id[p.stem]["title"] if p.stem in by_id
                                                   else "") for p in existing], chunksize=8))
        except BrokenProcessPool:
            print(f"[FATAL] stopped before downloading: a PDF-parsing process died while re-checking the PDFs already "
                  f"in {out_dir.name}/ (BrokenProcessPool). No record was changed. Run the script again (with fewer "
                  f"--workers if memory is short).")
            sys.exit(2)
        except (pdf_text.OCRUnavailable, pdf_text.DoclingMissing) as ex:
            print(f"[FATAL] stopped before downloading: {ex}. No record was changed. Fix this Python's Docling / "
                  f"RapidOCR install first (README_relevance.md: the Phase 2 setup and its pinned versions).")
            sys.exit(2)
        for p, (sha, rep) in zip(existing, checks):
            pid = p.stem
            if pid not in by_id:
                set_aside(p, pid, "no longer in the pool: " + excluded.get(pid, "not in the culling table's pool"))
            elif not rep["readable"]:
                set_aside(p, pid, f"fails the readability check now: {rep['reasons']}")
            else:
                prev = previous.get(pid, {})
                e = by_id[pid]
                same_file = prev.get("status") == "saved" and prev.get("sha256") == sha
                official = same_file and prev.get("route") in OFFICIAL_ROUTES and official_host(prev.get("pdf_url", ""))
                if not official:
                    # not a recorded official download of exactly this file: put in the folder (or replaced) by hand
                    mark = ("the same file as a copy removed earlier as not official" if sha in nonofficial_sha
                            else foreign_copy_marks(p))
                    if mark:
                        set_aside(p, pid, f"added by hand, but not the publisher's or venue's copy: {mark}")
                        continue
                if not official and not (same_file and prev.get("route") == BY_HAND):
                    record(e, {"status": "saved", "route": BY_HAND, "pdf_url": "", "reason": "",
                               "pages": rep["pages"], "words": rep["words"], "title_match": rep["title_match"],
                               "sha256": sha})
                    print(f"[BY HAND] {p.name}: readable, counted (source: {BY_HAND})")
                else:
                    saved[pid] = dict(prev, **{"order": pos[pid] + 1, "paper number": pid, "status": "saved",
                                               "title": e["title"], "doi": e["doi"], "url": e["url"],
                                               "venue": e["venue"], "year": e["year"], "pages": rep["pages"],
                                               "words": rep["words"], "title_match": rep["title_match"],
                                               "sha256": sha})
                status[pid] = "saved"
        if saved:
            print(f"[RESUME] {len(saved)} PDFs already in {out_dir} and readable")
        again = {x.strip() for x in a.retry_paper.split(",") if x.strip()}
        for pid in sorted(again, key=lambda p: (len(p), p)):
            why = ("is not in the pool" if pid not in by_id else "has a readable PDF in the folder" if pid in status
                   else "was not skipped by an earlier run" if previous.get(pid, {}).get("status") != "skipped" else "")
            if why:
                print(f"[NOTE] --retry-paper {pid}: nothing to try again, it {why}")
        n_retry = 0
        for pid, prev in previous.items():
            if pid in status or pid not in by_id or prev.get("status") != "skipped":
                continue
            if a.retry_skipped or (a.retry_temporary and TEMP in prev.get("reason", "")) or pid in again:
                n_retry += 1
                continue
            status[pid] = "skipped"
            skipped[pid] = prev
        if skipped or n_retry:
            print(f"[RESUME] skipped by an earlier run: {len(skipped)} not retried, {n_retry} may be tried again")

        def plan():
            """batch_spans() for the current state: (papers to try next, the batches' stretches, all reached)."""
            return batch_spans(batches, order, status)

        def checkpoint(final=False):
            """Close the batches that are complete now, then write phase2_batches.csv and the summaries."""
            _, spans, reached = plan()
            for b in close_batches(batches, spans, order, status, saved, skipped, a.settle_temporary):
                print(f"[BATCH {b['batch']}] complete: orders {b['first']:,}-{b['last']:,} of the random order, "
                      f"{b['size']:,} readable PDFs")
            write_batches(batches_path, batch_rows(batches, spans, order, saved, skipped))
            cut = spans[batches[-1]["batch"]][1] if final and reached else None
            write_summaries(log_dir, out_dir, n, batches, spans, order, cut, saved, skipped, http, started,
                            why_out, changes, seed_notes)
            return spans

        need, spans, _ = plan()
        more = 0
        for b in batches:
            if b["status"] == OPEN:
                lo, hi, _ = spans[b["batch"]]
                more += max(0, b["size"] - sum(1 for i in range(lo, hi + 1)
                                               if status.get(order[i]["cart_id"]) == "saved"))
        print(f"[RUN] {len(batches)} batch(es), {target:,} papers in all: {more:,} more PDFs needed; trying "
              f"{len(need)} papers of the order first; {a.workers} at a time")
        tries, n_done, run_skipped = 0, 0, set()
        with cf.ThreadPoolExecutor(max_workers=max(1, a.workers)) as threads:
            running = {}
            while True:
                if not aborted:
                    need, _, _ = plan()
                    for e in need:
                        if len(running) >= a.workers or (a.max_tries and tries >= a.max_tries):
                            break
                        status[e["cart_id"]] = "running"
                        tries += 1
                        running[threads.submit(fetch_one, e, http, out_dir, cache_dir, procs, aside_dir,
                                               last_saved.get(e["cart_id"]))] = e
                if not running:
                    break
                done_set, _ = cf.wait(list(running), return_when=cf.FIRST_COMPLETED)
                for fut in done_set:
                    e = running.pop(fut)
                    try:
                        res = fut.result()
                    except BrokenProcessPool:
                        aborted = "a PDF-parsing process died (BrokenProcessPool)"
                        status.pop(e["cart_id"], None)
                        continue
                    except (pdf_text.OCRUnavailable, pdf_text.DoclingMissing) as ex:
                        aborted = (f"{ex}. Nothing was decided with it. Fix this Python's Docling / RapidOCR install "
                                   f"first (README_relevance.md: the Phase 2 setup and its pinned versions)")
                        status.pop(e["cart_id"], None)
                        continue
                    except Exception as ex:      # noqa: BLE001
                        res = {"status": "skipped", "route": "", "pdf_url": "",
                               "reason": f"error: {type(ex).__name__}: {ex} {TEMP}"}
                    status[e["cart_id"]] = "saved" if res["status"] == "saved" else "skipped"
                    record(e, res)
                    if res["status"] != "saved":
                        run_skipped.add(e["cart_id"])
                    n_done += 1
                    el = time.time() - started
                    mark = "SAVED " if res["status"] == "saved" else "skip  "
                    print(f"{mark}{e['cart_id']:>6}  [{len(saved)}/{target} saved, {len(skipped)} skipped, "
                          f"{el / 60:.0f} min]  {res.get('route') or res['reason'][:110]}")
                    if n_done % 25 == 0:
                        checkpoint()

        need, spans, reached = plan()
        complete = reached and not need and not aborted
        cut = spans[batches[-1]["batch"]][1]
        if complete:
            # papers past the end of the last batch (an earlier paper of the order became available): set aside
            for pid in sorted((p for p in list(saved) if pos[p] > cut), key=lambda p: pos[p]):
                set_aside(out_dir / f"{pid}.pdf", pid, f"past the end of batch {batches[-1]['batch']} (its "
                                                        f"{batches[-1]['size']:,}th readable paper of the order; "
                                                        f"an earlier paper became available)")
    spans = checkpoint(final=complete)
    in_sample = sum(1 for p in skipped if pos.get(p, len(order)) <= cut)
    print(f"\n[DONE] {len(saved)} PDFs in {out_dir} ({len(batches)} batch(es): "
          + ", ".join(f"batch {b['batch']} {b['status']}" for b in batches)
          + f"); moved on {in_sample} times. See {log_dir / 'phase2_skips.txt'} and {batches_path.name}")
    for bn, k in temporary_skips(batches, spans, order, skipped).items():
        lo, hi, full = spans[bn]
        waits = full and all(status.get(order[i]["cart_id"]) in ("saved", "skipped") for i in range(lo, hi + 1))
        print(f"[NOTE] batch {bn}: {k:,} paper(s) of its stretch were skipped for a temporary reason (a rate limit, a "
              f"time-out, a site that refused for the rest of the run); --retry-temporary tries them again once the "
              f"site answers" + (". The batch stays open until then (--settle-temporary closes it without them)"
                                 if waits else ""))
    refused = sorted((p for p in run_skipped if not temporary(skipped.get(p)) and any(
        refused_by((skipped.get(p) or {}).get("reason", ""), h) for h in http.blocked)), key=lambda p: pos.get(p, 0))
    if refused:
        print(f"[NOTE] {len(refused)} paper(s) were refused by {', '.join(sorted(http.blocked))} before this run "
              f"stopped asking it: the refusal may have been the block, not the paper. They count as skipped (not "
              f"temporary); to try them again: --retry-paper {','.join(refused)}")
    if aborted:
        print(f"[FATAL] stopped early: {aborted}. Run the script again to continue.")
        sys.exit(2)
    if not complete:
        short = [b["batch"] for b in batches if not spans[b["batch"]][2]]
        print("[NOTE] not every batch is complete" + (" (--max-tries); run again to go on" if a.max_tries else
                                                      f" -- the pool ran out under batch {short[0]}" if short else ""))


def write_summaries(log_dir, out_dir, n, batches, spans, order, cut, saved, skipped, http, started, why_out,
                    changes, seed_notes):
    pos = {e["cart_id"]: i for i, e in enumerate(order)}
    batch_at = batch_of_place(spans)
    end = cut if cut is not None else max([pos[p] for p in list(saved) + list(skipped) if p in pos] or [0])
    man = sorted(saved.values(), key=lambda r: pos[r["paper number"]])
    tmp = log_dir / "phase2_manifest.csv.part"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["paper number", "ground-truth", "batch", "order", "title", "doi", "url", "venue", "year",
                    "source", "pdf_url", "pages", "words", "title_match", "sha256", "saved (UTC)"])
        for r in man:
            i = pos[r["paper number"]]
            w.writerow([r["paper number"], NO, batch_at(i), i + 1, r["title"], r["doi"], r["url"], r["venue"],
                        r["year"], r.get("route", ""), r.get("pdf_url", ""), r.get("pages", ""), r.get("words", ""),
                        r.get("title_match", ""), r.get("sha256", ""), r.get("time", "")])
    tmp.replace(log_dir / "phase2_manifest.csv")
    brows = batch_rows(batches, spans, order, saved, skipped)
    batch_lines = [f"  {'batch':>5} {'size':>6}  {'status':<9} {'orders':<15} {'saved':>6} {'joined later':>12} "
                   f"{'skipped':>7}   {'opened (UTC)':<19}  {'complete (UTC)':<19}"]
    for r in brows:
        stretch = (f"{r['first order']:,}-{r['last order']:,}" if r["status"] == COMPLETE
                   else f"{r['first order']:,}-..." if r.get("first order") else "-")
        batch_lines.append(f"  {r['batch']:>5} {r['size']:>6,}  {r['status']:<9} {stretch:<15} {r['saved']:>6,} "
                           f"{r['joined later']:>12,} {r['skipped']:>7,}   {r['opened (UTC)']:<19}  "
                           f"{r['complete (UTC)']:<19}" + (f"  {r['note']}" if r["note"] else ""))
    sizes = sorted({b["size"] for b in batches})
    sk_in = {p: r for p, r in list(skipped.items()) if p in pos and pos[p] <= end}
    sk_out = len(skipped) - len(sk_in)
    cats = collections.Counter(skip_category(r.get("reason", "")) for r in sk_in.values())
    routes = collections.Counter(r.get("route") or "earlier run" for r in list(saved.values()))
    pool_v = collections.Counter(e["venue"] for e in order)
    saved_v = collections.Counter(r["venue"] for r in list(saved.values()))
    skip_v = collections.Counter(r.get("venue", "") for r in sk_in.values())
    n_pool, n_saved = max(1, len(order)), max(1, len(saved))
    venue_lines = [f"  {'venue':<28} {'pool':>6} {'share':>6}   {'sample':>6} {'share':>6}   {'skipped':>7}"]
    for v, c in sorted(pool_v.items(), key=lambda kv: -kv[1]):
        venue_lines.append(f"  {v[:28]:<28} {c:>6,} {c / n_pool:>6.1%}   {saved_v.get(v, 0):>6,} "
                           f"{saved_v.get(v, 0) / n_saved:>6.1%}   {skip_v.get(v, 0):>7,}")
    temp = sum(1 for r in sk_in.values() if TEMP in r.get("reason", ""))
    held = temporary_skips(batches, spans, order, skipped)
    lines = [
        f"Phase 2 download summary ({dt.datetime.now().strftime('%Y-%m-%d %H:%M')})"
        + ("" if cut is not None else "   [run not finished: numbers so far]"),
        "",
        f"culling corpus records             : {n:,}",
        f"{'batch size (10% = ' + format(math.ceil(0.10 * n), ',') + ')':<35}: " + ", ".join(f"{s:,}" for s in sizes),
        f"pool (double 'no, not relevant')   : {len(order):,}   left out: "
        + "; ".join(f"{k}: {v:,}" for k, v in why_out.items()),
        f"batches                            : {len(batches)} ({sum(1 for b in batches if b['status'] == COMPLETE)} "
        f"complete), {sum(b['size'] for b in batches):,} papers in all",
        f"papers tried, in order             : {len(saved) + len(sk_in):,}   (the first {end + 1:,} of the random order)",
        f"PDFs saved (readable)              : {len(saved):,}   in {out_dir}",
        f"TIMES WE HAD TO MOVE ON (skipped)  : {len(sk_in):,}" + (f"   ({temp} of them for a temporary reason: "
                                                                  f"--retry-temporary tries them again)" if temp else ""),
    ] + (["open batches holding them          : " + ", ".join(f"batch {bn}: {k:,}" for bn, k in held.items())
          + "   (a batch is not complete while they wait; --settle-temporary closes it without them)"]
         if held else []) + [
        "",
        "the batches (each the next stretch of the same random order; a paper never changes batch; 'joined later' ="
        " retried or added by hand after the batch was complete):",
    ] + batch_lines + [
        "",
        "why papers were skipped:",
    ] + [f"  {v:>6}  {k}" for k, v in cats.most_common()] + [
        "",
        "where the saved PDFs came from:",
    ] + [f"  {v:>6}  {k}" for k, v in routes.most_common()] + [
        "",
        "pool vs sample by venue (skipped = papers of the tried part of the order that gave no readable PDF):",
    ] + venue_lines + [
        "",
        "changes to the first draw's order (corrected pool rules; see phase2_download.py):",
    ] + ([f"  {c}" for c in changes] or ["  none"]) + [
        "",
        "seed PDFs not named by their culling id:",
    ] + ([f"  {s}" for s in seed_notes] or ["  none"]) + [
        "",
        f"skipped papers further down the order (tried by an earlier run, past the sample now): {sk_out}",
        f"hosts never asked (they refuse automated downloads): {', '.join(sorted(SKIP_HOSTS))}",
        f"hosts this run stopped asking after {BLOCK_AFTER} refusals in a row: {', '.join(sorted(http.blocked)) or 'none'}",
        f"elapsed this run: {(time.time() - started) / 60:.0f} min",
        "One line per attempt, with every source tried and why it failed: phase2_download_log.csv",
        "The skipped papers of the sample's part of the order, to get by hand if you want: phase2_skipped.csv",
    ]
    (log_dir / "phase2_skips.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(log_dir / "phase2_skipped.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["batch", "order", "paper number", "venue", "year", "title", "doi", "url", "why skipped",
                    "save as"])
        for p, r in sorted(sk_in.items(), key=lambda kv: pos[kv[0]]):
            w.writerow([batch_at(pos[p]), pos[p] + 1, p, r.get("venue", ""), r.get("year", ""), r.get("title", ""),
                        r.get("doi", ""), r.get("url", ""), skip_category(r.get("reason", "")),
                        f"recall/data_phase_two/{p}.pdf"])


if __name__ == "__main__":
    main()
