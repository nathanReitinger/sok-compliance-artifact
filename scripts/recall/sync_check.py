#!/usr/bin/env python3
"""
sync_check.py -- is QUEST's copy of recall/ the same as the laptop's? (plain Python 3.6, no packages needed)

  python3 sync_check.py --zip      # on the laptop: writes sync_manifest.csv AND the upload zip (see below)
  python3 sync_check.py --patch    # on the laptop: a SMALL zip of only the files changed since the upload zip
  python3 sync_check.py --patch --code   # on the laptop: the same, but only the scripts and READMEs (see below)
  python3 sync_check.py --write    # on the laptop, before an upload with rsync: writes sync_manifest.csv only
  python3 sync_check.py            # on QUEST after the upload (or on the laptop): compares every file with it
  python3 sync_check.py --quick    # the same, by name and size only (no reading of the files)

--zip writes recall_upload_<date>_<time>.zip next to the recall/ folder. It holds exactly the files of the manifest
(and the manifest), under recall/, read once for both, then read back from the zip and checked against the manifest.
It never changes or reuses an older zip. Unzipped in /path/to/project/recall (QUEST_DIR) it gives
/path/to/project/recall/recall/ (your folder on QUEST: /path/to/project/recall/recall/claude-misc).

--patch writes recall_patch_<date>_<time>.zip next to the recall/ folder: only the files that differ from (or are not
in) the newest recall_upload_*.zip there, plus the new sync_manifest.csv. It is cumulative: it holds every change since
that full upload, so the newest patch alone brings QUEST up to date (older patches can be skipped). Unzipped over
/path/to/project/recall/recall/ (unzip -o in QUEST_DIR), it replaces those files and nothing else
(relevance_runs/ stays).

--patch --code writes the same kind of recall_patch_<date>_<time>.zip, for code only: use it while a Phase 2
download is running (a normal --patch would take the half-done download along). QUEST is taken to have the newest
recall_upload_*.zip or recall_patch_*.zip next to recall/ (by the date and time in its name). The zip holds the
scripts and READMEs straight in claude-misc/ (*.py, *.md) that differ from that newest zip or from the newest full
upload zip (so it stays cumulative for code), plus a sync_manifest.csv: the newest zip's, with only the rows of
those files replaced (or added). Its other rows (PDFs, text_cache/, Phase 2 records) are copied unchanged, so on
QUEST the check ends IN SYNC after the unzip. It also takes the final-decision test (Phase 5) the same way, by
the same two comparisons: final_decision_test.csv, the PDFs of claude-misc/final_decision_test/ and their
text_cache/ entries (their rows join the manifest the same way). The full upload has no final-decision test, so
every code patch carries it (about 270 MB) and the newest code patch alone is always enough. The calibration set
(Phase 6) goes along the same way: calibration_test.csv, the PDFs of claude-misc/calibration_extra/ and their
text_cache/ entries. Only these are read here, and the laptop's own sync_manifest.csv is left alone. Send the data
with a normal --patch after the download.

sync_manifest.csv lists every file a run on QUEST reads (path relative to recall/, size in bytes, sha256):
  claude-misc/          the scripts, README, Phase 2 records and text_cache/ (not relevance_runs/, phase2_set_aside/,
                        __pycache__/, hidden files or the manifest itself)
  seed_few_shot_examples/, seed_phase_one_test/, seed_special/, data_phase_two/   the PDFs
  claude-misc/final_decision_test/relevant/, .../not_relevant/   the PDFs of the final-decision test (Phase 5)
  claude-misc/calibration_extra/relevant/, .../not_relevant/     the calibration set's other PDFs (Phase 6)
The check reports:
  MISSING    listed in the manifest, not here
  DIFFERENT  here, but with another size or content
  EXTRA      a PDF here that the manifest does not list. In a seed folder or data_phase_two/ it would be decided
             (or used as an example), so it counts as out of sync; so does one in claude-misc/final_decision_test/
             or claude-misc/calibration_extra/.
             Other extra files in claude-misc/ or text_cache/ are only listed: they change nothing.
It ends with IN SYNC (exit code 0) or OUT OF SYNC (exit code 1). run_on_quest.py --check runs it first.
"""

import argparse
import csv
import hashlib
import io
import os
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent            # recall/claude-misc
RECALL = HERE.parent                              # recall/
MANIFEST = HERE / "sync_manifest.csv"
QUEST_DIR = "/path/to/project/recall"        # on QUEST, the folder that holds recall/ (unzip here)
TEST_DIRS = ["claude-misc/final_decision_test/relevant", "claude-misc/final_decision_test/not_relevant"]   # Phase 5
TEST_CSV = "claude-misc/final_decision_test.csv"
CAL_DIRS = ["claude-misc/calibration_extra/relevant", "claude-misc/calibration_extra/not_relevant"]   # Phase 6
CAL_CSV = "claude-misc/calibration_test.csv"
PDF_DIRS = ["seed_few_shot_examples/five_relevant", "seed_few_shot_examples/five_not_relevant",
            "seed_phase_one_test/yes_relevant_seed", "seed_phase_one_test/not_relevant_seed", "seed_special",
            "data_phase_two"] + TEST_DIRS + CAL_DIRS
MISC_SKIP_DIRS = {"__pycache__", "relevance_runs", "phase2_set_aside"}   # QUEST's own runs; laptop-only files
CACHE = "claude-misc/text_cache"


def visible(p):
    return not p.name.startswith(".") and p.is_file()


def wanted_files():
    """Every file that belongs on QUEST, as paths relative to recall/ (sorted)."""
    out = [p for p in HERE.iterdir() if visible(p) and p.name != MANIFEST.name and p.suffix != ".pyc"]
    cache = RECALL / CACHE
    if cache.is_dir():
        out += [p for p in cache.iterdir() if visible(p)]
    for d in PDF_DIRS:
        folder = RECALL / d
        if folder.is_dir():
            out += [p for p in folder.iterdir() if visible(p)]
    return sorted(str(p.relative_to(RECALL)).replace(os.sep, "/") for p in out)


def sha256(path):
    h = hashlib.sha256()
    with open(str(path), "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def is_test_pdf(rel):
    """A PDF of the final-decision test (Phase 5 decides every PDF in its two folders) or of calibration_extra/ (the
    calibration set's other PDFs, Phase 6)."""
    return any(rel.startswith(d + "/") for d in TEST_DIRS + CAL_DIRS)


def is_test_csv(rel):
    return rel in (TEST_CSV, CAL_CSV)


def group(rel):
    if rel.startswith(CACHE + "/"):
        return "text_cache"
    if any(rel.startswith(d + "/") for d in CAL_DIRS):
        return "calibration set PDFs"
    if is_test_pdf(rel):
        return "final-decision test PDFs"
    if rel.startswith("claude-misc/"):
        return "scripts and records"
    if rel.startswith("data_phase_two/"):
        return "data_phase_two PDFs"
    return "seed PDFs"


def counts(paths):
    c = {}
    for rel in paths:
        c[group(rel)] = c.get(group(rel), 0) + 1
    return ", ".join("%s %d" % (k, v) for k, v in sorted(c.items()))


def save_manifest(rows):
    tmp = MANIFEST.with_name("." + MANIFEST.name + ".tmp")     # hidden, so never listed itself
    with open(str(tmp), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["path", "bytes", "sha256"])
        w.writeheader()
        w.writerows(rows)
    tmp.replace(MANIFEST)


def report(rows, files):
    total = sum(r["bytes"] for r in rows)
    print("[SYNC] wrote %s: %d files, %.2f GB (%s)" % (MANIFEST.name, len(rows), total / 1e9, counts(files)))
    for d in PDF_DIRS:
        n = sum(1 for r in files if r.startswith(d + "/"))
        print("         %-42s %5d PDF(s)" % (d + "/", n))


def write():
    files = wanted_files()
    rows = []
    for i, rel in enumerate(files, 1):
        p = RECALL / rel
        rows.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)})
        if i % 500 == 0:
            print("  %d / %d files read" % (i, len(files)), flush=True)
    save_manifest(rows)
    report(rows, files)
    print("[SYNC] upload now, then run on QUEST:  python3 sync_check.py")
    return 0


def left_out(files):
    """Files under recall/ that the zip leaves out (not needed on QUEST), counted per folder."""
    keep = set(files) | {"claude-misc/" + MANIFEST.name}
    groups = {}
    for root, dirs, names in os.walk(str(RECALL)):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for n in names:
            if n.startswith("."):
                continue
            rel = str((Path(root) / n).relative_to(RECALL)).replace(os.sep, "/")
            if rel in keep:
                continue
            parts = rel.split("/")
            key = "/".join(parts[:2]) if parts[0] in ("claude-misc", "seed_few_shot_examples",
                                                     "seed_phase_one_test") else parts[0]
            if key != rel:
                key += "/"
            groups[key] = groups.get(key, 0) + 1
    return groups


def make_zip():
    """One pass: hash every file for the manifest and write the same bytes into the zip; then check the zip."""
    files = wanted_files()
    dest = RECALL.parent
    final = dest / ("recall_upload_%s.zip" % time.strftime("%Y-%m-%d_%H%M%S"))
    partial = dest / ("." + final.name + ".partial")
    if final.exists():
        print("[ZIP] FAIL: %s exists already; run again in a second." % final)
        return 1
    rows = []
    print("[ZIP] writing %s (%d files) ..." % (final, len(files) + 1), flush=True)
    try:
        with zipfile.ZipFile(str(partial), "w", allowZip64=True) as zf:
            for i, rel in enumerate(files, 1):
                p = RECALL / rel
                st = p.stat()
                stamp = time.localtime(st.st_mtime)[:6]
                info = zipfile.ZipInfo("recall/" + rel, stamp if stamp[0] >= 1980 else (1980, 1, 1, 0, 0, 0))
                info.external_attr = 0o100644 << 16                        # rw-r--r-- after unzip
                info.compress_type = zipfile.ZIP_STORED if rel.endswith(".pdf") else zipfile.ZIP_DEFLATED
                info.file_size = st.st_size
                h, size = hashlib.sha256(), 0
                with open(str(p), "rb") as src, zf.open(info, "w") as dst:
                    for block in iter(lambda: src.read(1 << 20), b""):
                        h.update(block)
                        size += len(block)
                        dst.write(block)
                rows.append({"path": rel, "bytes": size, "sha256": h.hexdigest()})
                if i % 500 == 0:
                    print("  %d / %d files zipped" % (i, len(files)), flush=True)
            save_manifest(rows)
            info = zipfile.ZipInfo("recall/claude-misc/" + MANIFEST.name, time.localtime()[:6])
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(str(MANIFEST), "rb") as f:
                manifest_bytes = f.read()
            zf.writestr(info, manifest_bytes)
        report(rows, files)
        print("[ZIP] reading the zip back and checking every file against the manifest ...", flush=True)
        with zipfile.ZipFile(str(partial)) as zf:
            names = zf.namelist()
            want = ["recall/" + r["path"] for r in rows] + ["recall/claude-misc/" + MANIFEST.name]
            if sorted(names) != sorted(want) or len(names) != len(set(names)):
                print("[ZIP] FAIL: the zip does not hold exactly the manifest's files.")
                return 1
            for i, r in enumerate(rows, 1):
                h, size = hashlib.sha256(), 0
                with zf.open("recall/" + r["path"]) as f:          # also checks each file's CRC at its end
                    for block in iter(lambda: f.read(1 << 20), b""):
                        h.update(block)
                        size += len(block)
                if size != r["bytes"] or h.hexdigest() != r["sha256"]:
                    print("[ZIP] FAIL: %s differs inside the zip." % r["path"])
                    return 1
                if i % 500 == 0:
                    print("  %d / %d files checked" % (i, len(rows)), flush=True)
            if zf.read("recall/claude-misc/" + MANIFEST.name) != manifest_bytes:
                print("[ZIP] FAIL: the manifest inside the zip differs.")
                return 1
        partial.replace(final)
    finally:
        if partial.exists():
            partial.unlink()
    print("[ZIP] OK: %s, %.2f GB, %d files, all read back and matching the manifest."
          % (final.name, final.stat().st_size / 1e9, len(rows) + 1))
    groups = left_out(files)
    if groups:
        print("[ZIP] left out (not needed on QUEST):")
        for k in sorted(groups):
            print("         %-48s %5d file(s)" % (k, groups[k]))
    print("[ZIP] next: copy it to QUEST (from %s):" % dest)
    print("         scp %s <netid>@HPC_LOGIN_HOST:%s/" % (final.name, QUEST_DIR))
    print("      then on QUEST, ONE of these (README_relevance.md, runbook):")
    print("      a) the first upload, a fresh start: the old folder, with its runs, is kept as recall_old_<time>")
    print("         cd %s && mv recall recall_old_$(date +%%Y%%m%%d_%%H%%M) && unzip -q %s "
          "&& cd recall/claude-misc && python3 run_on_quest.py --check" % (QUEST_DIR, final.name))
    print("      b) a later upload, e.g. a new batch: unpacked over the folder; relevance_runs/ stays")
    print("         cd %s && unzip -o -q %s && cd recall/claude-misc && python3 sync_check.py && python3 "
          "run_on_quest.py --check --phase 4" % (QUEST_DIR, final.name))
    print("      Never move or replace recall/ while a job is queued or running (squeue -u $USER).")
    return 0


def _zip_member(zf, rel, src_path, stamp=None):
    """Write one file into an open zip as recall/<rel> (rw-r--r--); returns (bytes, sha256) of what was written."""
    st = src_path.stat()
    stamp = stamp or time.localtime(st.st_mtime)[:6]
    info = zipfile.ZipInfo("recall/" + rel, stamp if stamp[0] >= 1980 else (1980, 1, 1, 0, 0, 0))
    info.external_attr = 0o100644 << 16
    info.compress_type = zipfile.ZIP_STORED if rel.endswith(".pdf") else zipfile.ZIP_DEFLATED
    info.file_size = st.st_size
    h, size = hashlib.sha256(), 0
    with open(str(src_path), "rb") as src, zf.open(info, "w") as dst:
        for block in iter(lambda: src.read(1 << 20), b""):
            h.update(block)
            size += len(block)
            dst.write(block)
    return size, h.hexdigest()


def make_patch():
    """A small zip of the files that changed since the newest full upload zip (cumulative), plus the new manifest."""
    dest = RECALL.parent
    uploads = sorted(dest.glob("recall_upload_*.zip"))
    if not uploads:
        print("[PATCH] FAIL: no recall_upload_*.zip in %s: make the full upload first (python3 sync_check.py --zip)."
              % dest)
        return 1
    base_zip = uploads[-1]
    try:
        with zipfile.ZipFile(str(base_zip)) as zf:
            text = zf.read("recall/claude-misc/" + MANIFEST.name).decode("utf-8")
    except (KeyError, zipfile.BadZipFile, OSError) as e:
        print("[PATCH] FAIL: cannot read the manifest inside %s (%s)." % (base_zip.name, e))
        return 1
    base = {r["path"]: r for r in csv.DictReader(text.splitlines())}
    files = wanted_files()
    print("[PATCH] comparing %d files with %s (%d files) ..." % (len(files), base_zip.name, len(base)), flush=True)
    rows, changed = [], []
    for i, rel in enumerate(files, 1):
        p = RECALL / rel
        row = {"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)}
        rows.append(row)
        old = base.get(rel)
        if old is None or int(old["bytes"]) != row["bytes"] or old["sha256"] != row["sha256"]:
            changed.append(rel)
        if i % 500 == 0:
            print("  %d / %d files read" % (i, len(files)), flush=True)
    gone = sorted(p for p in base if p not in set(files))
    if not changed and not gone:
        print("[PATCH] nothing changed since %s: nothing to upload." % base_zip.name)
        return 0
    final = dest / ("recall_patch_%s.zip" % time.strftime("%Y-%m-%d_%H%M%S"))
    partial = dest / ("." + final.name + ".partial")
    if final.exists():
        print("[PATCH] FAIL: %s exists already; run again in a second." % final)
        return 1
    save_manifest(rows)
    with open(str(MANIFEST), "rb") as f:
        manifest_bytes = f.read()
    try:
        with zipfile.ZipFile(str(partial), "w", allowZip64=True) as zf:
            for rel in changed:
                size, digest = _zip_member(zf, rel, RECALL / rel)
                want = next(r for r in rows if r["path"] == rel)
                if size != want["bytes"] or digest != want["sha256"]:
                    print("[PATCH] FAIL: %s changed while it was being zipped; run --patch again." % rel)
                    return 1
            info = zipfile.ZipInfo("recall/claude-misc/" + MANIFEST.name, time.localtime()[:6])
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, manifest_bytes)
        with zipfile.ZipFile(str(partial)) as zf:
            want = sorted(["recall/" + rel for rel in changed] + ["recall/claude-misc/" + MANIFEST.name])
            if sorted(zf.namelist()) != want:
                print("[PATCH] FAIL: the patch zip does not hold exactly the changed files.")
                return 1
            by_path = {r["path"]: r for r in rows}
            for rel in changed:
                h = hashlib.sha256()
                with zf.open("recall/" + rel) as f:
                    for block in iter(lambda: f.read(1 << 20), b""):
                        h.update(block)
                if h.hexdigest() != by_path[rel]["sha256"]:
                    print("[PATCH] FAIL: %s differs inside the patch zip." % rel)
                    return 1
            if zf.read("recall/claude-misc/" + MANIFEST.name) != manifest_bytes:
                print("[PATCH] FAIL: the manifest inside the patch zip differs.")
                return 1
        partial.replace(final)
    finally:
        if partial.exists():
            partial.unlink()
    print("[PATCH] OK: %s, %.1f MB: %d changed or new file(s) since %s + the new %s, all read back and matching."
          % (final.name, final.stat().st_size / 1e6, len(changed), base_zip.name, MANIFEST.name))
    for rel in changed:
        print("         %s%s" % (rel, "   (new)" if rel not in base else ""))
    if gone:
        print("[PATCH] %d file(s) of %s no longer exist here; unzip cannot delete them on QUEST. In claude-misc/ "
              "they change nothing, except a PDF of the final-decision test; a PDF would be decided, so delete it on "
              "QUEST:" % (len(gone), base_zip.name))
        for rel in gone:
            print("         rm %s/recall/%s" % (QUEST_DIR, rel))
    print("[PATCH] next: copy it to QUEST (from %s):" % dest)
    print("         scp %s <netid>@HPC_LOGIN_HOST:%s/" % (final.name, QUEST_DIR))
    print("      then on QUEST (wait until no job of yours is running: squeue -u $USER):")
    print("         cd %s && unzip -o -q %s && cd recall/claude-misc && python3 sync_check.py"
          % (QUEST_DIR, final.name))
    print("      It must end with IN SYNC. Your runs (relevance_runs/) are not touched.")
    return 0


def is_code(rel):
    """A script or README straight in claude-misc/ (what --patch --code uploads)."""
    return rel.startswith("claude-misc/") and "/" not in rel[len("claude-misc/"):] and rel.endswith((".py", ".md"))


def test_files():
    """The files of the final-decision test (Phase 5) and of the calibration set (Phase 6) that --patch --code takes
    along: final_decision_test.csv and calibration_test.csv, the PDFs of final_decision_test/ and calibration_extra/
    and their text_cache/ entries (the cache file named by each PDF's sha256); [] if they are not built. Paths
    relative to recall/."""
    out = []
    for csv_rel in (TEST_CSV, CAL_CSV):
        if (RECALL / csv_rel).is_file():
            out.append(csv_rel)
    for d in TEST_DIRS + CAL_DIRS:
        folder = RECALL / d
        if folder.is_dir():
            for p in sorted(folder.iterdir()):
                if visible(p):
                    rel = str(p.relative_to(RECALL)).replace(os.sep, "/")
                    out.append(rel)
                    entry = "%s/%s.json" % (CACHE, sha256(p))
                    if (RECALL / entry).is_file() and entry not in out:
                        out.append(entry)
    return sorted(out)


def dated_zips(prefix):
    """[(date and time, path)] of the <prefix><date>_<time>.zip files next to recall/, oldest first."""
    out = []
    for p in RECALL.parent.glob(prefix + "*.zip"):
        try:
            stamp = time.strptime(p.name[len(prefix):-len(".zip")], "%Y-%m-%d_%H%M%S")[:6]
        except ValueError:
            print("[PATCH] note: %s left out (no <date>_<time> in its name)." % p.name)
            continue
        out.append((stamp, p))
    return sorted(out)


def zip_manifest(zip_path):
    """The rows of the sync_manifest.csv inside an upload or patch zip, by path."""
    with zipfile.ZipFile(str(zip_path)) as zf:
        text = zf.read("recall/claude-misc/" + MANIFEST.name).decode("utf-8")
    reader = csv.DictReader(text.splitlines())
    rows = list(reader)
    if reader.fieldnames != ["path", "bytes", "sha256"]:
        raise ValueError("its columns are %s, not path, bytes, sha256" % (reader.fieldnames,))
    for r in rows:
        if None in r or None in r.values() or not r["bytes"].isdigit():
            raise ValueError("a row is not path,bytes,sha256: %s" % (r,))
    by_path = {r["path"]: r for r in rows}
    if len(by_path) != len(rows):
        raise ValueError("a path is listed twice")
    return by_path


def make_code_patch():
    """--patch --code: a zip of the scripts and READMEs that changed, plus a manifest that is the newest zip's (what
    QUEST has) with only their rows replaced. Reads no data file; the laptop's sync_manifest.csv is left alone."""
    dest = RECALL.parent
    uploads = dated_zips("recall_upload_")
    if not uploads:
        print("[PATCH] FAIL: no recall_upload_*.zip in %s: make the full upload first (python3 sync_check.py --zip)."
              % dest)
        return 1
    patches = dated_zips("recall_patch_")
    full_zip, quest_zip = uploads[-1][1], max(uploads + patches)[1]
    manifests = {}
    for z in sorted({full_zip, quest_zip}):
        try:
            manifests[z] = zip_manifest(z)
        except (KeyError, zipfile.BadZipFile, OSError, ValueError, csv.Error) as e:
            print("[PATCH] FAIL: cannot read the manifest inside %s (%s)." % (z.name, e))
            return 1
    full, quest = manifests[full_zip], manifests[quest_zip]
    since = quest_zip.name if quest_zip == full_zip else "%s or %s" % (quest_zip.name, full_zip.name)
    print("[PATCH] --code: QUEST is taken to have %s (the newest of the %d recall_upload_/recall_patch_ zip(s) here, "
          "by the date and time in the name); the newest full upload is %s."
          % (quest_zip.name, len(uploads) + len(patches), full_zip.name))
    files = sorted(str(p.relative_to(RECALL)).replace(os.sep, "/") for p in HERE.iterdir()
                   if visible(p) and is_code("claude-misc/" + p.name))
    n_code = len(files)
    tests = test_files()
    files = sorted(set(files) | set(tests))
    print("[PATCH] --code: reading the %d scripts and READMEs in claude-misc/ (*.py, *.md)%s; no other data file is "
          "read." % (n_code, " and the %d files of the final-decision test and the calibration set (their CSVs, PDFs "
                              "and the PDFs' text_cache/ entries)" % len(tests) if tests else ""), flush=True)
    rows, changed = {}, []
    for rel in files:
        p = RECALL / rel
        row = {"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)}
        rows[rel] = row
        # against both zips: a script, README or file of the final-decision test that differs from the newest full
        # upload goes into every code patch (the full upload has no final-decision test), so the newest code patch
        # alone is always enough, as for code; the price: each code patch carries the test (about 270 MB)
        olds = (full.get(rel), quest.get(rel))
        if any(old is None or int(old["bytes"]) != row["bytes"] or old["sha256"] != row["sha256"] for old in olds):
            changed.append(rel)
    gone = sorted(p for p in set(full) | set(quest) if (is_code(p) or is_test_pdf(p) or is_test_csv(p))
                  and p not in rows)
    dropped = [p for p in gone if p in quest]
    if not changed and not dropped:
        print("[PATCH] --code: no script, README or file of the final-decision test or the calibration set differs "
              "from %s: nothing to upload." % since)
        return 0
    out = dict(quest)                                # QUEST's manifest: every data row stays as it is
    for rel in dropped:
        del out[rel]
    out.update((rel, rows[rel]) for rel in changed)
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=["path", "bytes", "sha256"])
    w.writeheader()
    w.writerows(out[rel] for rel in sorted(out))
    manifest_bytes = buf.getvalue().encode("utf-8")   # goes into the zip only, never into the laptop's manifest
    final = dest / ("recall_patch_%s.zip" % time.strftime("%Y-%m-%d_%H%M%S"))
    partial = dest / ("." + final.name + ".partial")
    if final.exists():
        print("[PATCH] FAIL: %s exists already; run again in a second." % final)
        return 1
    try:
        with zipfile.ZipFile(str(partial), "w", allowZip64=True) as zf:
            for rel in changed:
                size, digest = _zip_member(zf, rel, RECALL / rel)
                if size != rows[rel]["bytes"] or digest != rows[rel]["sha256"]:
                    print("[PATCH] FAIL: %s changed while it was being zipped; run --patch --code again." % rel)
                    return 1
            info = zipfile.ZipInfo("recall/claude-misc/" + MANIFEST.name, time.localtime()[:6])
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, manifest_bytes)
        with zipfile.ZipFile(str(partial)) as zf:
            want = sorted(["recall/" + rel for rel in changed] + ["recall/claude-misc/" + MANIFEST.name])
            if sorted(zf.namelist()) != want:
                print("[PATCH] FAIL: the patch zip does not hold exactly the changed files.")
                return 1
            for rel in changed:
                h, size = hashlib.sha256(), 0
                with zf.open("recall/" + rel) as f:
                    for block in iter(lambda: f.read(1 << 20), b""):
                        h.update(block)
                        size += len(block)
                if size != rows[rel]["bytes"] or h.hexdigest() != rows[rel]["sha256"]:
                    print("[PATCH] FAIL: %s differs inside the patch zip." % rel)
                    return 1
            if zf.read("recall/claude-misc/" + MANIFEST.name) != manifest_bytes:
                print("[PATCH] FAIL: the manifest inside the patch zip differs.")
                return 1
        partial.replace(final)
    finally:
        if partial.exists():
            partial.unlink()
    n_test = sum(1 for rel in changed if not is_code(rel))
    print("[PATCH] OK: %s, %.1f MB, code%s: %d script/README file(s)%s + a %s for QUEST, all read back and matching:"
          % (final.name, final.stat().st_size / 1e6, " and test files" if n_test else " only",
             len(changed) - n_test, " and %d file(s) of the final-decision test or the calibration set" % n_test
             if n_test else "", MANIFEST.name))
    shown = [rel for rel in changed if is_code(rel) or is_test_csv(rel)]
    if n_test:
        per = {}
        for rel in changed:
            if not is_code(rel) and not is_test_csv(rel):
                k = "%s/" % rel.rsplit("/", 1)[0]
                per[k] = per.get(k, 0) + 1
        for k in sorted(per):
            print("         %-36s %d new or changed file(s)" % (k, per[k]))
    for rel in shown:
        old = quest.get(rel)
        if old is None:
            note = "new"
        elif int(old["bytes"]) != rows[rel]["bytes"] or old["sha256"] != rows[rel]["sha256"]:
            note = "changed since " + quest_zip.name
        else:
            note = "as in %s (changed since the full upload)" % quest_zip.name
        print("         %-36s %s" % (rel, note))
    print("[PATCH] its %s is the one in %s with only these rows replaced or added%s; its other %d rows (PDFs, "
          "text_cache/, Phase 2 records) are copied unchanged. The laptop's own %s is not changed."
          % (MANIFEST.name, quest_zip.name, " (and %d dropped, see below)" % len(dropped) if dropped else "",
             len(out) - len(changed), MANIFEST.name))
    print("[PATCH] left out: the data changed since %s (Phase 2 PDFs, text_cache/, Phase 2 records). Send it with a "
          "normal  python3 sync_check.py --patch  after the download." % quest_zip.name)
    if gone:
        print("[PATCH] %d script(s), README(s) or test file(s) of %s no longer exist here; unzip "
              "cannot delete them on QUEST. A script or README changes nothing there (the check lists it as EXTRA); "
              "a PDF of the test would be decided, so the check stays OUT OF SYNC until it is gone. To remove them:"
              % (len(gone), since))
        for rel in gone:
            print("         rm %s/recall/%s" % (QUEST_DIR, rel))
    print("[PATCH] next: copy it to QUEST (from %s):" % dest)
    print("         scp %s <netid>@HPC_LOGIN_HOST:%s/" % (final.name, QUEST_DIR))
    print("      then on QUEST (squeue -u $USER: a job already deciding papers is not touched; a job still loading its\n"
          "      model, with no '[RUN] folder:' line in its log yet, wait for that line):")
    print("         cd %s && unzip -o -q %s && cd recall/claude-misc && python3 sync_check.py"
          % (QUEST_DIR, final.name))
    print("      It must end with IN SYNC (QUEST must have %s unpacked already: if not, unpack that first). Your runs "
          "(relevance_runs/) are not touched." % quest_zip.name)
    return 0


def check(quick):
    if not MANIFEST.exists():
        print("[SYNC] FAIL: %s not found. On the laptop run  python3 sync_check.py --write  and upload again."
              % MANIFEST.name)
        return 1
    with open(str(MANIFEST), newline="", encoding="utf-8") as f:
        listed = {r["path"]: r for r in csv.DictReader(f)}
    here = set(wanted_files())
    missing = sorted(p for p in listed if p not in here)
    extra = sorted(p for p in here if p not in listed)
    different = []
    todo = sorted(p for p in listed if p in here)
    for i, rel in enumerate(todo, 1):
        p = RECALL / rel
        row = listed[rel]
        if p.stat().st_size != int(row["bytes"]) or (not quick and sha256(p) != row["sha256"]):
            different.append(rel)
        if i % 500 == 0:
            print("  %d / %d files checked" % (i, len(todo)), flush=True)
    # PDFs in a seed folder, the data or the final-decision test: they would be decided (or used as examples)
    bad_extra = [p for p in extra if not p.startswith("claude-misc/") or is_test_pdf(p)]
    info_extra = [p for p in extra if p not in bad_extra]
    print("[SYNC] %s: %d files listed (%s); %s" % (MANIFEST.name, len(listed), counts(listed),
                                                  "names and sizes only (--quick)" if quick else "sha256 of every file"))

    def show(label, items, why):
        if items:
            print("[SYNC] %-9s %4d  %s" % (label, len(items), why))
            for x in items[:15]:
                print("               %s" % x)
            if len(items) > 15:
                print("               ... and %d more" % (len(items) - 15))
    show("MISSING", missing, "listed in the manifest, not here")
    show("DIFFERENT", different, "another size" + ("" if quick else " or content") + " than on the laptop")
    show("EXTRA", bad_extra, "PDFs here that the laptop does not have (they would be decided): remove them, or "
                             "rsync that folder with --delete")
    show("EXTRA", info_extra, "files only here in claude-misc/ (they change nothing)")
    if missing or different or bad_extra:
        print("[SYNC] OUT OF SYNC: copy the files from the laptop again (README_relevance.md, 'Copy to QUEST').")
        return 1
    print("[SYNC] IN SYNC: every file matches the laptop's copy.")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", action="store_true", help="laptop: write sync_manifest.csv and the upload zip")
    ap.add_argument("--patch", action="store_true",
                    help="laptop: write sync_manifest.csv and a small zip of the files changed since the upload zip")
    ap.add_argument("--code", action="store_true",
                    help="with --patch: only the scripts and READMEs (claude-misc/*.py, *.md) and the final-decision "
                         "test's and the calibration set's CSVs, PDFs and texts (every code patch carries them, about "
                         "270 MB); the other rows "
                         "of its manifest come from the newest zip here, and the laptop's sync_manifest.csv is left "
                         "alone")
    ap.add_argument("--write", action="store_true", help="laptop: write sync_manifest.csv from the files here")
    ap.add_argument("--quick", action="store_true", help="compare names and sizes only (no sha256)")
    a = ap.parse_args()
    if a.code and not a.patch:
        ap.error("--code goes with --patch only:  python3 sync_check.py --patch --code")
    if sum(1 for x in (a.zip, a.patch, a.write) if x) > 1 or ((a.zip or a.patch) and a.quick):
        ap.error("give --zip, --patch or --write alone (each writes the manifest itself)")
    sys.exit(make_zip() if a.zip else (make_code_patch() if a.code else make_patch()) if a.patch
             else write() if a.write else check(a.quick))


if __name__ == "__main__":
    main()
