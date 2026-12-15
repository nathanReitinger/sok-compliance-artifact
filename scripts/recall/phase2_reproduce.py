#!/usr/bin/env python3
"""
phase2_reproduce.py -- does a second download of the Phase 2 sample give the same PDFs? It downloads papers of
phase2_manifest.csv again, into a NEW folder and with the downloader's own code, and compares each new PDF with the
sample's (recall/data_phase_two/<paper>.pdf). It only reads phase2_manifest.csv, recall/data_phase_two/ and
text_cache/, and it writes only in its own new folder: the sample, the batches and the logs do not change.

QUICK START (laptop, Terminal)
  1. cd into recall/claude-misc
  2. HF_HOME=$HOME/venv-docling/hf-home ~/venv-docling/bin/python -B phase2_reproduce.py --batch 1 --limit 3
  3. It ends with a [SUMMARY] block: how many papers are IDENTICAL / SAME TEXT / DIFFERENT / NOT DOWNLOADED, and
     its folder, claude-misc/phase2_reproduce/<YYYY-MM-DD_HHMMSS>/. Each paper takes a few seconds (the
     downloader's pause between two requests to one host), plus a minute or two of Docling if the new file is not
     byte-identical.
  4. Send back the [SUMMARY] block (or reproduce_report.csv from that folder).

MORE (... = HF_HOME=$HOME/venv-docling/hf-home ~/venv-docling/bin/python -B phase2_reproduce.py)
  ... --batch 2                        every paper of batch 2 (~1,090 downloads: hours)
  ... --papers 3598,1607 --no-text     these papers; by sha256 only (a file that differs is not compared by its text)
  ... --batch 1 --limit 3 --dry-run    the papers it would take; it sends no request and writes nothing
  (Copy only the command, not the note after it: zsh would pass the note on as arguments. -B: no __pycache__ in
  claude-misc. The Python with Docling is needed even with --no-text: the downloader's own check of a downloaded PDF
  reads it with Docling.)

WHAT IT DOES
  1. Takes the papers asked for from phase2_manifest.csv: --batch N (its papers, in the manifest's order), --papers
     id,id,... (in the order given; with --batch they must be in that batch), then the first --limit of them. One of
     --batch and --papers is needed. A line of the manifest that is cut off (the downloader rewrites the file while
     it runs) is left out and counted.
  2. Downloads each paper with phase2_download.fetch_one: the downloader's own function for one paper, imported and
     called unchanged (this script never runs the downloader's main()). So: the same official sources in the same
     order (candidate_sources); the same requests (Http: its user agent, its pause between two requests to one
     host, redirects one hop at a time, bot-check pages and refusals); and the same checks before a PDF is kept
     (served from an official host of the route's own site, pdf_text.py's strict readability check with the
     paper's title, no mark of another copy). One paper at a time.
  3. Compares the new PDF with the sample's:
       IDENTICAL       the sha256 the manifest records: byte for byte the same file
       SAME TEXT       another file, but the text the model reads (pdf_text.py's clean_text, as relevance_qwen.py
                       reads it) is the same as the sample's text in text_cache/
       DIFFERENT       another file with other text: the report says which pages differ, how similar the words are
                       (0-1) and where the two texts first part
       BYTES DIFFER    another file; text not compared (--no-text)
       NO CACHED TEXT  another file, and text_cache/ has no text of the sample's PDF to compare it with
       NOT DOWNLOADED  this time the downloader's code got no PDF that passes its checks (the report says why)
     Exit code: 0 = every paper IDENTICAL or SAME TEXT, 1 = not every one, 2 = the run could not start or
     had to stop.

FILES (all in the new folder claude-misc/phase2_reproduce/<YYYY-MM-DD_HHMMSS>/)
  reproduce_report.csv       one line per paper (rewritten after each paper: a stopped run keeps its lines)
  summary.txt                the summary printed at the end
  pdfs/<paper>.pdf           the new downloads that passed the downloader's checks
  text_cache/<sha256>.json   their text, in pdf_text.py's cache format. The sample's own text of each chosen paper
                             is copied in first, as the downloader finds it in claude-misc/text_cache/: so a
                             byte-identical download is not read again with Docling.
"""

import os
import sys

sys.dont_write_bytecode = True                  # no __pycache__ in claude-misc (this process and the parsing one)
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

import argparse  # noqa: E402
import collections  # noqa: E402
import concurrent.futures as cf  # noqa: E402
import csv  # noqa: E402
import datetime as dt  # noqa: E402
import difflib  # noqa: E402
import shutil  # noqa: E402
import time  # noqa: E402
from concurrent.futures.process import BrokenProcessPool  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pdf_text  # noqa: E402
import phase2_download as dl  # noqa: E402  (the downloader, as a module: its main() never runs here)

MANIFEST = HERE / "phase2_manifest.csv"           # read only
SAMPLE_DIR = dl.RECALL_DIR / "data_phase_two"     # the sample's PDFs (the downloader's --out-dir), read only
SAMPLE_CACHE = pdf_text.TEXT_CACHE                # their text (claude-misc/text_cache/), read only
RUNS_ROOT = HERE / "phase2_reproduce"             # one new folder per run in here; nothing is written elsewhere
NEEDED_COLUMNS = ("paper number", "batch", "order", "title", "doi", "url", "source", "pdf_url", "sha256")

IDENTICAL, SAME_TEXT, DIFFERENT = "IDENTICAL", "SAME TEXT", "DIFFERENT"
BYTES_DIFFER, NO_CACHED_TEXT, NOT_DOWNLOADED = "BYTES DIFFER", "NO CACHED TEXT", "NOT DOWNLOADED"
MEANING = {
    IDENTICAL: "byte for byte the sample's file (same sha256)",
    SAME_TEXT: "another file, but the same text for the model",
    DIFFERENT: "another file with other text",
    BYTES_DIFFER: "another file (text not compared: --no-text)",
    NO_CACHED_TEXT: "another file; text_cache/ has no text of the sample's PDF to compare with",
    NOT_DOWNLOADED: "no PDF that passes the downloader's checks this time",
}
REPRODUCED = (IDENTICAL, SAME_TEXT)

REPORT_COLUMNS = ["paper number", "batch", "order", "result", "detail", "title", "doi",
                  "sample source", "sample pdf_url", "sample sha256", "sample bytes", "sample pages", "sample words",
                  "new source", "new pdf_url", "new sha256", "new bytes", "new pages", "new words", "new title_match",
                  "same pdf_url", "pages that differ", "word similarity", "first difference", "downloader's notes",
                  "seconds", "time (UTC)"]


def fatal(msg):
    """A run that cannot start (wrong --batch / --papers, no manifest columns, no Docling): exit code 2."""
    print(msg, file=sys.stderr)
    sys.exit(2)


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  the papers
# ══════════════════════════════════════════════════════════════════════════════════════════════

def read_manifest(path):
    """The complete lines of phase2_manifest.csv, and how many were left out. The downloader rewrites the file while
    it runs, so a line that is cut off (fields missing, or no full sha256) is left out, not guessed."""
    rows, cut = [], 0
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in NEEDED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            fatal(f"[FATAL] {path.name} has no column(s) {', '.join(missing)}: not a Phase 2 manifest?")
        try:
            for r in reader:
                sha = (r.get("sha256") or "").strip().lower()
                if (None in r or any(v is None for v in r.values()) or not (r.get("paper number") or "").strip()
                        or len(sha) != 64 or any(ch not in "0123456789abcdef" for ch in sha)):
                    cut += 1
                    continue
                rows.append(r)
        except csv.Error:                           # a quoted field cut off at the end of the file
            cut += 1
    return rows, cut


def parse_ids(text):
    out = []
    for x in text.replace(",", " ").split():
        if x not in out:
            out.append(x)
    return out


def choose(rows, batch, ids, limit):
    """The papers asked for: --batch (manifest order), then --papers (in the order given), then --limit."""
    pick = rows
    if batch is not None:
        pick = [r for r in rows if (r.get("batch") or "").strip() == str(batch)]
        if not pick:
            have = sorted({(r.get("batch") or "").strip() for r in rows} - {""}, key=lambda b: (len(b), b))
            fatal(f"[FATAL] --batch {batch}: {MANIFEST.name} has no paper in batch {batch} "
                     f"(its batches: {', '.join(have) or 'none'})")
    if ids:
        by_id = {r["paper number"].strip(): r for r in pick}
        unknown = [p for p in ids if p not in by_id]
        if unknown:
            fatal(f"[FATAL] --papers: {', '.join(unknown[:20])} not in {MANIFEST.name}"
                     + (f" batch {batch}" if batch is not None else "")
                     + " (only papers of the sample can be downloaded again)")
        pick = [by_id[p] for p in ids]
    return pick[:limit] if limit else pick


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  comparing a new PDF with the sample's
# ══════════════════════════════════════════════════════════════════════════════════════════════

def _span(i1, i2):
    return f"p{i1 + 1}" if i2 - i1 == 1 else f"p{i1 + 1}-{i2}"


def _snip(s, k, before=30, after=40):
    return " ".join(s[max(0, k - before):k + after].split())


def compare_text(old_pages, new_pages):
    """Compare the text the model reads (pdf_text.clean_text of all pages) of the sample's PDF and of the new one.
    Returns (same, info). If the texts differ, info says which pages differ (pages are matched in order, so a page
    added in front shows as one added page, not as every page changed), how similar the words are (0-1) and where
    the two texts first part."""
    old = pdf_text.clean_text(old_pages) if old_pages else ""
    new = pdf_text.clean_text(new_pages) if new_pages else ""
    if old == new:
        return True, {}
    a = [pdf_text.clean_text([p]) for p in old_pages]
    b = [pdf_text.clean_text([p]) for p in new_pages]
    parts = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "replace":
            parts.append(f"sample {_span(i1, i2)} -> new {_span(j1, j2)} changed")
        elif op == "delete":
            parts.append(f"sample {_span(i1, i2)} not in the new PDF")
        elif op == "insert":
            parts.append(f"new {_span(j1, j2)} not in the sample's")
    k = len(os.path.commonprefix([old, new]))
    return False, {"pages that differ": "; ".join(parts) or "no single page differs (only how they are joined)",
                   "word similarity": round(difflib.SequenceMatcher(None, old.split(), new.split()).ratio(), 4),
                   "first difference": f"character {k + 1:,}: sample '{_snip(old, k)}' / new '{_snip(new, k)}'"}


def reproduce_one(r, http, pdf_dir, cache_dir, aside_dir, procs, no_text):
    """Download one paper of the manifest again with phase2_download.fetch_one and compare the result with the
    sample's PDF. Returns its line of the report. Raises what fetch_one raises when a run must stop
    (BrokenProcessPool, pdf_text.OCRUnavailable, pdf_text.DoclingMissing)."""
    pid = r["paper number"].strip()
    sha0 = r["sha256"].strip().lower()
    sample_pdf = SAMPLE_DIR / f"{pid}.pdf"
    row = {"paper number": pid, "batch": r.get("batch", ""), "order": r.get("order", ""), "title": r["title"],
           "doi": r["doi"], "sample source": r.get("source", ""), "sample pdf_url": r.get("pdf_url", ""),
           "sample sha256": sha0, "sample pages": r.get("pages", ""), "sample words": r.get("words", "")}
    notes = []
    if sample_pdf.exists():
        row["sample bytes"] = sample_pdf.stat().st_size
        if pdf_text.sha256_file(sample_pdf) != sha0:
            notes.append(f"data_phase_two/{pid}.pdf is not the file the manifest records")
    else:
        notes.append(f"data_phase_two/{pid}.pdf is missing")
    known = SAMPLE_CACHE / f"{sha0}.json"         # the sample's text, where the downloader would find it
    if known.exists() and not (cache_dir / known.name).exists():
        shutil.copyfile(known, cache_dir / known.name)
    paper = {"cart_id": pid, "title": r["title"], "doi": r["doi"], "url": r["url"], "venue": r.get("venue", ""),
             "year": r.get("year", "")}
    t0 = time.time()
    try:
        res = dl.fetch_one(paper, http, pdf_dir, cache_dir, procs, aside_dir)
    except (BrokenProcessPool, pdf_text.OCRUnavailable, pdf_text.DoclingMissing):
        raise
    except Exception as ex:                          # noqa: BLE001 -- as phase2_download.main() records it
        res = {"status": "skipped", "route": "", "pdf_url": "",
               "reason": f"error: {type(ex).__name__}: {ex} {dl.TEMP}"}
    row.update({"downloader's notes": res.get("reason", ""), "seconds": round(time.time() - t0, 1),
                "time (UTC)": dl.utc_now()})
    if res["status"] != "saved":
        row.update(result=NOT_DOWNLOADED, detail="; ".join([dl.skip_category(res.get("reason", ""))] + notes))
        return row
    new_pdf = pdf_dir / f"{pid}.pdf"
    sha1 = pdf_text.sha256_file(new_pdf)
    row.update({"new source": res.get("route", ""), "new pdf_url": res.get("pdf_url", ""), "new sha256": sha1,
                "new bytes": new_pdf.stat().st_size, "new pages": res.get("pages", ""),
                "new words": res.get("words", ""), "new title_match": res.get("title_match", ""),
                "same pdf_url": "yes" if res.get("pdf_url", "") == r.get("pdf_url", "") else "no"})
    if sha1 == sha0:
        result, detail = IDENTICAL, "the same file (sha256)"
    elif no_text:
        size0 = f"{row['sample bytes']:,}" if "sample bytes" in row else "?"
        result, detail = BYTES_DIFFER, (f"another file ({row['new bytes']:,} bytes; the sample's {size0} bytes); "
                                        f"text not compared (--no-text)")
    else:
        old = pdf_text.cached(sample_pdf, SAMPLE_CACHE, digest=sha0)
        if old is None:
            result, detail = NO_CACHED_TEXT, f"another file, and text_cache/ has no {sha0}.json to compare with"
        else:
            new = (pdf_text.cached(new_pdf, cache_dir, digest=sha1)
                   or pdf_text.load_or_extract(new_pdf, cache_dir=cache_dir, expected_title=r["title"]))
            same, info = compare_text(old.get("pages") or [], new.get("pages") or [])
            row.update(info)
            if same:
                result, detail = SAME_TEXT, "another file, the same text"
            else:
                result, detail = DIFFERENT, (f"{info['pages that differ']}; word similarity "
                                             f"{info['word similarity']}")
    if row["same pdf_url"] == "no":
        notes.append(f"downloaded from another URL than the sample's ({row['new source']})")
    row.update(result=result, detail="; ".join([detail] + notes))
    return row


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  the run
# ══════════════════════════════════════════════════════════════════════════════════════════════

def new_run_dir():
    """claude-misc/phase2_reproduce/<YYYY-MM-DD_HHMMSS>/, made new (a second later if that name is taken)."""
    while True:
        d = RUNS_ROOT / dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        try:
            d.mkdir(parents=True)
            return d
        except FileExistsError:
            time.sleep(1)


def write_report(path, rows):
    tmp = path.with_name(f".{path.name}.part")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REPORT_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def summary_lines(rows, chosen, run_dir, no_text, stopped, elapsed):
    c = collections.Counter(r["result"] for r in rows)
    lines = [f"[SUMMARY] {len(rows)} of {len(chosen)} paper(s) downloaded again with the downloader's own code "
             f"(phase2_download.fetch_one) and compared with the sample's PDF"
             + (", by sha256 only (--no-text)" if no_text else "") + ":"]
    lines += [f"   {k:<15} {c[k]:>5}   {MEANING[k]}" for k in MEANING if c[k]]
    odd = [r for r in rows if r["result"] not in REPRODUCED]
    if odd:
        lines.append("[SUMMARY] not IDENTICAL or SAME TEXT:")
        lines += [f"   {r['paper number']:>6}  {r['result']}: {r['detail'][:160]}" for r in odd[:40]]
        if len(odd) > 40:
            lines.append(f"   ... and {len(odd) - 40} more (reproduce_report.csv)")
    if stopped:
        lines.append(f"[FATAL] stopped early: {stopped}. {len(chosen) - len(rows)} paper(s) not tried.")
    lines += [f"[SUMMARY] folder:  {run_dir}",
              f"[SUMMARY] report:  {run_dir / 'reproduce_report.csv'}",
              f"[SUMMARY] elapsed: {elapsed / 60:.1f} min",
              f"[SUMMARY] code:    phase2_download.py sha256 {pdf_text.sha256_file(dl.__file__)[:16]}..., "
              f"pdf_text.py sha256 {pdf_text.sha256_file(pdf_text.__file__)[:16]}...; {pdf_text.docling_versions()}"]
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch", type=int, help="the papers of this Phase 2 batch (phase2_manifest.csv, column batch)")
    ap.add_argument("--papers", default="", help="these paper numbers, e.g. 3598,1607 (with --batch: of that batch)")
    ap.add_argument("--limit", type=int, default=0, help="only the first N of the papers chosen (default: all)")
    ap.add_argument("--no-text", action="store_true",
                    help="compare by sha256 only: a new file that differs is not compared by its text")
    ap.add_argument("--dry-run", action="store_true",
                    help="list the papers it would download; sends no request, writes nothing")
    a = ap.parse_args()
    ids = parse_ids(a.papers)
    if a.batch is None and not ids:
        ap.error("say which papers: --batch N and/or --papers id,id,... (one batch is ~1,090 downloads)")
    if a.limit < 0:
        ap.error("--limit must be 0 (= all) or more")
    rows, cut = read_manifest(MANIFEST)
    chosen = choose(rows, a.batch, ids, a.limit)
    print(f"[MANIFEST] {MANIFEST}: {len(rows):,} papers"
          + (f" ({cut} cut-off line(s) left out: the downloader may be rewriting it)" if cut else ""))
    asked = [f"batch {a.batch}"] if a.batch is not None else []
    asked += [f"{len(ids)} paper(s) named"] if ids else []
    asked += [f"the first {a.limit}"] if a.limit else []
    print(f"[PAPERS] {len(chosen)} to download again ({', '.join(asked)})")
    if a.dry_run:
        for r in chosen:
            pid, sha0 = r["paper number"].strip(), r["sha256"].strip().lower()
            pdf_ok = "ok" if (SAMPLE_DIR / f"{pid}.pdf").exists() else "MISSING"
            text_ok = "ok" if (SAMPLE_CACHE / f"{sha0}.json").exists() else "MISSING"
            print(f"  {r.get('order', ''):>5}. {pid:>6}  batch {r.get('batch', ''):<2} {r.get('source', ''):<20} "
                  f"{r.get('pdf_url', '')[:70]:<70}  sample PDF {pdf_ok}, cached text {text_ok}")
        print(f"[DRY RUN] nothing downloaded, nothing written (a run makes a new folder in {RUNS_ROOT})")
        return 0
    try:                                             # as phase2_download.py: its PDF check needs Docling
        pdf_text._converter(False)
        __import__("pypdfium2")
    except (pdf_text.DoclingMissing, ImportError) as ex:
        fatal(f"[FATAL] {ex}\n        Run this script with the Python that has Docling: "
                 f"HF_HOME=$HOME/venv-docling/hf-home ~/venv-docling/bin/python -B phase2_reproduce.py ...")

    run_dir = new_run_dir()
    pdf_dir, cache_dir = run_dir / "pdfs", run_dir / "text_cache"
    pdf_dir.mkdir()
    cache_dir.mkdir()
    aside_dir = run_dir / "set_aside"   # fetch_one reuses a PDF that an earlier run set aside there: none (never made)
    report = run_dir / "reproduce_report.csv"
    write_report(report, [])
    print(f"[RUN] folder {run_dir}\n[RUN] one paper at a time with phase2_download.fetch_one: official sources only, "
          f"the downloader's own requests, pauses and checks")
    http = dl.Http()
    out, stopped, started = [], "", time.time()
    try:
        with cf.ProcessPoolExecutor(max_workers=1) as procs:     # the PDF check in its own process, as the downloader
            for k, r in enumerate(chosen, 1):
                try:
                    row = reproduce_one(r, http, pdf_dir, cache_dir, aside_dir, procs, a.no_text)
                except BrokenProcessPool:
                    stopped = "a PDF-parsing process died (BrokenProcessPool)"
                    break
                except (pdf_text.OCRUnavailable, pdf_text.DoclingMissing) as ex:
                    stopped = str(ex)
                    break
                out.append(row)
                write_report(report, out)
                print(f"[{k}/{len(chosen)}] {row['paper number']:>6}  {(row.get('new source') or '-'):<20} "
                      f"{row['result']:<14} {row['detail'][:110]}  ({row['seconds']} s)")
    except KeyboardInterrupt:
        stopped = "interrupted (Ctrl-C)"
    write_report(report, out)
    lines = summary_lines(out, chosen, run_dir, a.no_text, stopped, time.time() - started)
    (run_dir / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))
    if stopped:
        return 2
    return 0 if len(out) == len(chosen) and all(r["result"] in REPRODUCED for r in out) else 1


if __name__ == "__main__":
    sys.exit(main())
