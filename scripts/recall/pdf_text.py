#!/usr/bin/env python3
"""
pdf_text.py -- PDF -> text with Docling, the strict "is this PDF machine-readable?" check, and the text cache.

Used by
  pdf_text.py --all       on the laptop: puts the text of every PDF of Phases 1-3 into claude-misc/text_cache/
  phase2_download.py      Phase 2 (laptop): checks each downloaded PDF
  relevance_qwen.py       Phases 1 and 3 (QUEST): reads the text from text_cache/ (copy it along; QUEST needs no Docling)

HOW A PDF BECOMES TEXT
  Docling (IBM Research, https://github.com/docling-project/docling), its standard PDF pipeline:
    - docling-parse reads the PDF's own text layer: the characters the publisher embedded. Nothing is OCR-ed and no
      language model writes any text, so no word is guessed.
    - the Heron layout model finds, on each page, the title, headings, paragraphs, lists, captions, footnotes,
      tables, formulas, figures and the running page headers and footers, and puts the blocks in reading order
      (a two-column paper is read column by column).
    - TableFormer rebuilds each table (written as a Markdown table).
  Result: Markdown, one string per page.

  Then a check for text that is in the PDF but not visible on the page. Some PDFs carry clipped or hidden text
  (one Phase 2 paper has 13,308 words in the text layer of a page that shows about 550). Every page with more words
  than a page of a paper can show (DENSE_PAGE_WORDS) is read again from its picture, with OCR (RapidOCR, inside
  Docling). If the picture shows less than HIDDEN_TEXT_RATIO of those words, the page has hidden text: its text is
  taken from the OCR reading, and the PDF fails the readability check (Phase 2 then takes the next paper of the
  order instead; a Phase 1 seed is still decided, with the OCR text of that page).

WHAT THE MODEL READS: every page from the first to the last, as Docling wrote it: title, authors, abstract, body,
footnotes, captions, tables, appendices and the REFERENCES. Nothing is cut by guessing where a part of the paper
starts. Left out only: the running page headers and footers that the layout model marks as such (journal name,
page number), the inside of figures (their captions are kept), and formulas Docling cannot read ("[formula]").
The only changes to the characters: Unicode NFKC (ligatures such as "ﬁ" become "fi"), soft hyphens and control
characters removed, runs of spaces made one space, at most one empty line in a row.

  python3 pdf_text.py --all                  # every PDF of Phases 1-3 -> text_cache/ (already cached ones are skipped)
  python3 pdf_text.py some.pdf a/folder      # these PDFs
  python3 pdf_text.py --show some.pdf        # print the text the model reads, and the readability report
  (use a Python that has Docling:  python3 -m venv ~/venv-docling && ~/venv-docling/bin/pip install docling)

No regular expressions in this file. Nothing here uses a GPU; Docling downloads its models once (Hugging Face).
"""

import argparse
import difflib
import hashlib
import html
import json
import os
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXTRACTOR_VERSION = "docling-1"     # bump if extraction changes, so cached text is rebuilt
TEXT_CACHE = HERE / "text_cache"

# the hidden-text check (see the top of this file). A page of a two-column paper shows up to ~1,450 words (99.5% of
# the 16,141 pages of the Phase 2 PDFs; reference lists in small type are the densest); 1,500 leaves room for that.
DENSE_PAGE_WORDS = 1500
HIDDEN_TEXT_RATIO = 0.5
DOCLING_THREADS = 4                 # CPU threads per Docling process
DOCLING_TIMEOUT = 900               # seconds per PDF
# The layout model's exact version (its Hugging Face commit) that read batch 1. Docling would otherwise take the
# newest one ("main"), so a later batch could be read by another layout model. TableFormer is pinned by Docling (v2.3.0).
LAYOUT_MODEL_REPO = "docling-project/docling-layout-heron"
LAYOUT_MODEL_REVISION = "8f39ad3c0b4c58e9c2d2c84a38465abf757272d8"

# ---------------------------------------------------------------------------------------------
#  READABILITY THRESHOLDS -- a PDF must pass ALL of these (edit here if you want it stricter)
# ---------------------------------------------------------------------------------------------
READABILITY = {
    # whole PDF
    "min_pages": 2,                 # at least 2 pages
    "max_pages": 120,               # a whole proceedings volume is not one paper (and is not parsed)
    "min_words": 1500,              # at least 1,500 words of text (a "word" has at least one letter or digit)
    "min_words_per_page": 150,      # on average (a scanned PDF without a text layer gives ~0)
    "min_pages_with_text": 0.60,    # share of pages with >= 50 words
    "max_cid_ratio": 0.10,          # glyphs the parser could not map to a letter ("(cid:12)", "GLYPH<...>")
    "max_bad_char_ratio": 0.005,    # U+FFFD, private-use and control characters
    "min_stopword_ratio": 0.25,     # share of words that are common English words (the, of, and ...)
    "max_long_token_ratio": 0.01,   # words longer than 25 letters = missing spaces between words
    "max_spaced_letter_ratio": 0.10,  # "t h e  p a p e r" = letters spaced apart: share of words that are single
                                      #   letters standing 3 or more in a row. Math variables (x, k, n) do not count
    "max_hidden_text_pages": 0,     # pages whose text layer holds text that is not visible (see the top)
    # first 3 pages (title, abstract, introduction) -- stricter
    "head_pages": 3,
    "min_head_words": 600,
    "max_head_cid_ratio": 0.03,
    "max_head_bad_char_ratio": 0.002,
    "min_head_stopword_ratio": 0.25,
    "max_head_long_token_ratio": 0.01,
    "max_head_spaced_letter_ratio": 0.10,
    # the expected title (when known) must be on the first pages, as a phrase (see title_match). The right paper
    # scores 0.98-1.0; another paper on the same topic usually under 0.6 (only very generic titles go higher)
    "min_title_match": 0.90,
}

_STOPWORDS = set("""
a about above after again against all also although among an and any are as at be because been before
being between both but by can could did do does doing during each either et etc for from further had has
have having here how however i if in into is it its itself may might more most much must no nor not of
on once only or other our out over own same should since so some such than that the their them then there
these they this those through thus to too under until up upon us very via was we were what when where
whether which while who whom why will with within without would yet you your
""".split())

_ALNUM = frozenset("abcdefghijklmnopqrstuvwxyz0123456789")


# ---------------------------------------------------------------------------------------------
#  small text helpers (plain string methods)
# ---------------------------------------------------------------------------------------------

def _is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch == "_"


def count_words(text: str) -> int:
    """Whitespace-separated tokens that hold at least one letter or digit (Markdown marks such as '|' and '##'
    are not words)."""
    return sum(1 for t in text.split() if any(ch.isalnum() for ch in t))


def _strip_nonword(t: str) -> str:
    """'(privacy),' -> 'privacy': drop the characters that are not letters, digits or '_' at both ends."""
    i, j = 0, len(t)
    while i < j and not _is_word_char(t[i]):
        i += 1
    while j > i and not _is_word_char(t[j - 1]):
        j -= 1
    return t[i:j]


def _fold(s: str) -> str:
    """Accents removed (NFKD, combining marks dropped), lower case."""
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch)).lower()


def _alnum(s: str) -> str:
    """Letters and digits only, lower case, accents removed: 'Privacy-Preserving  Ad\\nTargeting' ->
    'privacypreservingadtargeting'."""
    return "".join(ch for ch in _fold(s) if ch in _ALNUM)


def _has_word(s: str, word: str) -> bool:
    """word appears in s as a whole word (not inside a longer word)."""
    i = s.find(word)
    while i != -1:
        before = s[i - 1] if i > 0 else " "
        end = i + len(word)
        after = s[end] if end < len(s) else " "
        if not _is_word_char(before) and not _is_word_char(after):
            return True
        i = s.find(word, i + 1)
    return False


def _count_dot_leaders(s: str) -> int:
    """How many table-of-contents leaders: 6 or more dots (each may be followed by one space), then optional
    white space, then a number -- as in 'Introduction . . . . . . . 12'."""
    n, i, size = 0, 0, len(s)
    while i < size:
        if s[i] != ".":
            i += 1
            continue
        j, dots = i, 0
        while j < size and s[j] == ".":
            dots += 1
            j += 1
            if j < size and s[j] == " " and j + 1 < size and s[j + 1] == ".":
                j += 1
        k = j
        while k < size and s[k].isspace():
            k += 1
        if dots >= 6 and k < size and s[k].isdecimal():
            while k < size and s[k].isdecimal():
                k += 1
            n += 1
            i = k
        else:
            i = j
    return n


def _volume_number(s: str) -> bool:
    i = s.find("Volume ")
    while i != -1:
        if i + 7 < len(s) and s[i + 7].isdecimal():
            return True
        i = s.find("Volume ", i + 1)
    return False


def drop_front_matter(pages):
    """The pages from the paper's own first page on: skips leading pages of a book or proceedings volume (cover,
    title page, table of contents) that some publishers put in front of a single paper, e.g. Springer LNCS
    chapters. Looks at the first 4 pages only. A page with an abstract is the paper's own first page, never a
    cover. Used only to find the title on the first pages (title_match); the model's text keeps every page."""
    k = 0
    while k < min(4, len(pages) - 2):
        pg = pages[k]
        n_words = len(pg.split())
        toc = _count_dot_leaders(pg) >= 3
        cover = (n_words < 150
                 and (any(w in pg for w in ("(Ed.)", "(Eds.)", "Proceedings", "Lecture Notes", "LNCS", "Workshop"))
                      or _volume_number(pg))
                 and not _has_word(pg.lower(), "abstract"))
        if toc or cover:
            k += 1
        else:
            break
    return pages[k:]


# ---------------------------------------------------------------------------------------------
#  the text the model reads
# ---------------------------------------------------------------------------------------------

def clean_text(pages, first_page: int = 1) -> str:
    """The pages (from first_page on, counted from 1) joined into one string. Unicode NFKC (ligatures -> letters),
    soft hyphens and control characters removed, U+FFFD (a glyph without a character) made a space, runs of spaces
    made one space, at most one empty line in a row. Nothing else is changed or removed."""
    text = "\n\n".join(p for p in pages[max(0, first_page - 1):] if p.strip())
    text = unicodedata.normalize("NFKC", text).replace("­", "")
    text = "".join(" " if ch == "�" or (ch not in "\n\t" and unicodedata.category(ch) == "Cc") else ch
                   for ch in text)
    out, blank = [], False
    for line in text.split("\n"):
        line = " ".join(line.split())
        if line:
            out.append(line)
            blank = False
        elif out and not blank:
            out.append("")
            blank = True
    return "\n".join(out).strip()


def make_excerpt(text: str, max_chars: int) -> str:
    """The first max_chars characters of the text (title, abstract, introduction), cut after the last full
    sentence before the limit (or the last word, if no sentence ends in the last fifth)."""
    if len(text) <= max_chars:
        return text
    head = text[:max_chars]
    stop = max(head.rfind(". "), head.rfind(".\n"))
    if stop > max_chars * 0.8:
        head = head[:stop + 1]
    else:
        sp = max(head.rfind(" "), head.rfind("\n"))
        if sp > max_chars * 0.8:
            head = head[:sp]
    return head.rstrip() + "\n[... rest of the paper omitted ...]"


# ---------------------------------------------------------------------------------------------
#  extraction (Docling)
# ---------------------------------------------------------------------------------------------

class DoclingMissing(RuntimeError):
    pass


class OCRUnavailable(RuntimeError):
    """The OCR of the hidden-text check does not work in this Python: an install problem, not the PDF's. Nothing is
    cached and phase2_download.py stops, so a later batch is never read by other rules than batch 1."""


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def looks_like_pdf(path) -> bool:
    try:
        with open(path, "rb") as f:
            head = f.read(1024)
        return b"%PDF-" in head
    except OSError:
        return False


_CONVERTERS = {}
_OCR_STATE = {}                     # this process: "ok" once the OCR self-test passed, else "error"

# The OCR self-test: a seed page whose text layer is the real text (~900 words). Before the first hidden-text check of
# a process, the OCR must read at least HIDDEN_TEXT_RATIO of its words; else every dense page would count as hidden
# text (or none would), and phase2_download.py stops instead.
OCR_TEST_PDF = HERE.parent / "seed_few_shot_examples" / "five_relevant" / "10257.pdf"
OCR_TEST_PAGE = 2


def _converter(ocr: bool):
    """Docling's PDF converter, built once per process. ocr=False: the text layer (the normal reading).
    ocr=True: the page picture read by OCR (only for the hidden-text check)."""
    if ocr not in _CONVERTERS:
        # public models are downloaded without sending a stored Hugging Face token
        os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
        os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
        try:
            from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions, TableFormerMode
            from docling.document_converter import DocumentConverter, PdfFormatOption
        except ImportError as e:
            raise DoclingMissing(f"Docling is not installed in this Python ({e}). Install it with: pip install docling"
                                 ) from e
        opts = PdfPipelineOptions()
        spec = getattr(opts.layout_options, "model_spec", None)
        if getattr(spec, "repo_id", "") == LAYOUT_MODEL_REPO:
            opts.layout_options.model_spec = spec.model_copy(update={"revision": LAYOUT_MODEL_REVISION})
        opts.do_table_structure = True
        opts.table_structure_options.mode = TableFormerMode.ACCURATE
        opts.do_ocr = ocr
        if ocr:
            opts.ocr_options = RapidOcrOptions(force_full_page_ocr=True, backend="torch", lang=["en"])
        opts.accelerator_options = AcceleratorOptions(device=AcceleratorDevice.AUTO, num_threads=DOCLING_THREADS)
        opts.document_timeout = DOCLING_TIMEOUT
        _CONVERTERS[ocr] = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    return _CONVERTERS[ocr]


def _ocr_self_test():
    """Once per process: the OCR must read OCR_TEST_PAGE of OCR_TEST_PDF. Raises OCRUnavailable if it does not."""
    if "error" in _OCR_STATE:
        raise OCRUnavailable(_OCR_STATE["error"])
    p = OCR_TEST_PAGE
    try:
        if not OCR_TEST_PDF.exists():
            raise FileNotFoundError(f"the self-test PDF {OCR_TEST_PDF} is missing")
        layer = count_words(_page_markdown(_converter(False).convert(
            str(OCR_TEST_PDF), raises_on_error=False, page_range=(p, p)).document, p))
        ocr = count_words(_ocr_page_raw(OCR_TEST_PDF, p))
    except DoclingMissing:
        raise
    except Exception as e:                     # noqa: BLE001 -- any failure here is the install's, not a PDF's
        _OCR_STATE["error"] = (f"the OCR of the hidden-text check does not work in this Python: its self-test on "
                               f"{OCR_TEST_PDF.name} page {p} failed ({type(e).__name__}: {str(e)[:200]})")
        raise OCRUnavailable(_OCR_STATE["error"]) from e
    if layer < 200 or ocr < HIDDEN_TEXT_RATIO * layer:
        _OCR_STATE["error"] = (f"the OCR of the hidden-text check does not work in this Python: on the self-test "
                               f"page ({OCR_TEST_PDF.name} page {p}, {layer} words in its text layer) it read "
                               f"{ocr} words")
        raise OCRUnavailable(_OCR_STATE["error"])
    _OCR_STATE["ok"] = f"{ocr} of {layer} words"


def _ocr_page_raw(path, page: int) -> str:
    """The Markdown of one page, read from its picture by OCR. Raises if Docling reports a failure."""
    res = _converter(True).convert(str(path), raises_on_error=False, page_range=(page, page))
    status = getattr(res.status, "name", str(res.status))
    if status not in ("SUCCESS", "PARTIAL_SUCCESS"):
        raise RuntimeError(f"docling OCR: {status} {_errors(res)}".strip())
    return _page_markdown(res.document, page)


def _ocr_page(path, page: int) -> str:
    """_ocr_page_raw, after the OCR self-test of this process (OCRUnavailable if the OCR does not work)."""
    if "ok" not in _OCR_STATE:
        _ocr_self_test()
    return _ocr_page_raw(path, page)


def docling_versions() -> str:
    try:
        from importlib.metadata import version
        return ", ".join(f"{p} {version(p)}" for p in ("docling", "docling-core", "docling-parse", "docling-ibm-models"))
    except Exception:                          # noqa: BLE001
        return "docling (version unknown)"


def _page_count(path) -> int:
    import pypdfium2                           # comes with Docling
    pdf = pypdfium2.PdfDocument(str(path))
    try:
        return len(pdf)
    finally:
        pdf.close()


def _page_markdown(doc, page_no: int) -> str:
    md = doc.export_to_markdown(page_no=page_no, escape_html=False, escape_underscores=False,
                                image_placeholder="", compact_tables=True)
    return md.replace("<!-- formula-not-decoded -->", "[formula]")


def _errors(res) -> str:
    msgs = []
    for e in (getattr(res, "errors", None) or [])[:3]:
        msgs.append(str(getattr(e, "error_message", e))[:160])
    return "; ".join(msgs)


def extract_pages(path):
    """(pages, info, error): pages = the Markdown of each page (list of str, page 1 first); info = how the PDF
    was read (parser versions, page count, the hidden-text check, Docling's confidence, seconds)."""
    t0 = time.time()
    info = {"extractor": docling_versions(), "page_count": 0, "dense_pages": [], "hidden_text_pages": [],
            "confidence": {}, "note": ""}
    try:
        n_pages = _page_count(path)
    except Exception as e:                     # noqa: BLE001 -- a PDF pdfium cannot open is unreadable
        return [], info, f"cannot open the PDF ({type(e).__name__}: {str(e)[:120]})"
    info["page_count"] = n_pages
    if n_pages > READABILITY["max_pages"]:
        info["note"] = f"not parsed: {n_pages} pages, more than one paper has"
        return [""] * n_pages, info, ""
    res = _converter(False).convert(str(path), raises_on_error=False)
    status = getattr(res.status, "name", str(res.status))
    if status not in ("SUCCESS", "PARTIAL_SUCCESS"):
        return [], info, f"docling: {status} {_errors(res)}".strip()
    if status == "PARTIAL_SUCCESS":
        info["note"] = f"docling: partial success ({_errors(res)})"
    conf = getattr(res, "confidence", None)
    for k in ("mean_grade", "low_grade", "parse_score", "layout_score", "table_score", "mean_score", "low_score"):
        v = getattr(conf, k, None)
        if v is None:
            continue
        if isinstance(v, (int, float)):
            info["confidence"][k] = None if v != v else round(float(v), 3)      # NaN -> None
        else:
            info["confidence"][k] = getattr(v, "name", str(v))
    pages = [_page_markdown(res.document, p) for p in range(1, n_pages + 1)]
    for i, md in enumerate(pages):
        words = count_words(md)
        if words <= DENSE_PAGE_WORDS:
            continue
        check = {"page": i + 1, "text_layer_words": words}
        try:
            ocr_md = _ocr_page(path, i + 1)
        except (OCRUnavailable, DoclingMissing):
            raise                              # the install's problem: nothing is cached, the caller stops
        except Exception as e:                 # noqa: BLE001 -- the OCR works (self-test) but not on this page
            check["ocr_error"] = f"{type(e).__name__}: {str(e)[:120]}"
            info["dense_pages"].append(check)
            info.setdefault("unchecked_pages", []).append(i + 1)    # not checked = not trusted: the PDF fails
            continue
        check["ocr_words"] = count_words(ocr_md)
        if check["ocr_words"] < HIDDEN_TEXT_RATIO * words:
            check["hidden_text"] = True
            pages[i] = ocr_md
            info["hidden_text_pages"].append(i + 1)
        info["dense_pages"].append(check)
    info["seconds"] = round(time.time() - t0, 1)
    return pages, info, ""


# ---------------------------------------------------------------------------------------------
#  readability check
# ---------------------------------------------------------------------------------------------

def _norm_words(s: str):
    """Lower-case words of letters and digits (accents removed); a word broken by a hyphen at a line end is joined."""
    s = _fold(s)
    out, i, size = [], 0, len(s)
    while i < size:                            # "-" + white space that holds a line break -> removed
        ch = s[i]
        if ch == "-":
            j = i + 1
            while j < size and s[j].isspace():
                j += 1
            if "\n" in s[i + 1:j]:
                i = j
                continue
        out.append(ch)
        i += 1
    words, cur = [], []
    for ch in out:
        if ch in _ALNUM:
            cur.append(ch)
        elif cur:
            words.append("".join(cur))
            cur = []
    if cur:
        words.append("".join(cur))
    return words


def title_match(title: str, first_pages) -> float:
    """How well the title appears AS A PHRASE near the top of the first pages: the share of the title's letters
    and digits found, in order and in pieces of 3 or more characters, in the best-matching stretch of text
    (spaces, punctuation, line breaks, case and accents ignored). 1.0 = the title is there word for word. A
    different paper on the same topic scores far lower: its pages share some of the title's words, not the title.
    first_pages: a list of page texts (or one string); only the first 4,000 letters and digits of each are searched."""
    t = _alnum(html.unescape(title))
    if len(t) < 8:
        return 1.0
    if isinstance(first_pages, str):
        first_pages = [first_pages]
    best = 0.0
    for page in first_pages:
        s = _alnum(page)[:4000]
        # second try with doubled letters collapsed: some PDFs print a bold title twice ('WWhhyy' for 'Why')
        for tt, ss in ((t, s), (_collapse(t), _collapse(s))):
            best = max(best, _phrase_score(tt, ss))
            if best >= 1.0:
                return 1.0
    return round(min(best, 1.0), 3)


def _collapse(s: str) -> str:
    """Runs of the same character made one: 'wwhhyy' -> 'why'."""
    return "".join(ch for i, ch in enumerate(s) if i == 0 or ch != s[i - 1])


def _phrase_score(t: str, s: str, k: int = 6) -> float:
    if len(s) < k or len(t) < k:
        return 0.0
    if t in s:
        return 1.0
    votes = {}                              # where the title would start, judged from its 6-letter pieces
    for i in range(0, len(t) - k + 1, 2):
        j = s.find(t[i:i + k])
        while j != -1:
            votes[(j - i) // 10] = votes.get((j - i) // 10, 0) + 1
            j = s.find(t[i:i + k], j + 1)
    best = 0.0
    for b, _ in sorted(votes.items(), key=lambda kv: -kv[1])[:6]:
        lo, hi = max(0, b * 10 - 30), min(len(s), b * 10 + int(len(t) * 1.5) + 40)
        sm = difflib.SequenceMatcher(None, t, s[lo:hi], autojunk=False)
        best = max(best, sum(m.size for m in sm.get_matching_blocks() if m.size >= 3) / len(t))
    return best


def title_words_match(title: str, first_pages_text: str) -> float:
    """Share of the title's distinct content words (3+ letters, not stopwords) found on the first pages.
    Reported for information only: a paper on the same topic also scores high on this."""
    want = {w for w in _norm_words(html.unescape(title)) if len(w) >= 3 and w not in _STOPWORDS}
    if not want:
        return 1.0
    words = _norm_words(first_pages_text)
    have, joined = set(words), "".join(words)      # joined: catches words split by line breaks / hyphens
    return round(sum(1 for w in want if w in have or (len(w) >= 6 and w in joined)) / len(want), 3)


def _spaced_letters(tokens) -> int:
    """How many tokens are single ASCII letters standing 3 or more in a row, as in 't h e  p a p e r'.
    Formulas rarely give 3 one-letter variables in a row, and math-italic or Greek symbols are not ASCII."""
    n, run = 0, 0
    for tok in tokens:
        if len(tok) == 1 and tok.isascii() and tok.isalpha():
            run += 1
            continue
        if run >= 3:
            n += run
        run = 0
    return n + (run if run >= 3 else 0)


def _text_stats(pages) -> dict:
    raw = "\n".join(pages)
    nfkc = unicodedata.normalize("NFKC", raw)
    tokens = nfkc.split()
    n_words = sum(1 for t in tokens if any(ch.isalnum() for ch in t))
    non_space = sum(1 for ch in nfkc if not ch.isspace())
    letters = sum(1 for ch in nfkc if ch.isalpha())
    bad = sum(1 for ch in nfkc if ch == "�" or "" <= ch <= ""
              or (unicodedata.category(ch) == "Cc" and ch not in "\n\r\t\x0c"))
    words = [_strip_nonword(t).lower() for t in tokens]
    alpha_words = [w for w in words if w.isalpha()]
    n_alpha = max(1, len(alpha_words))
    return {
        "words": n_words,
        "alpha_ratio": round(letters / max(1, non_space), 3),
        "cid_ratio": round((raw.count("(cid:") + raw.count("GLYPH<")) / max(1, n_words), 4),
        "bad_char_ratio": round(bad / max(1, len(nfkc)), 4),
        "stopword_ratio": round(sum(1 for w in alpha_words if w in _STOPWORDS) / n_alpha, 3),
        "long_token_ratio": round(sum(1 for w in alpha_words if len(w) > 25) / n_alpha, 4),
        "spaced_letter_ratio": round(_spaced_letters(raw.split()) / n_alpha, 4),
        "single_letter_ratio": round(sum(1 for w in alpha_words if len(w) == 1 and w not in ("a", "i"))
                                     / n_alpha, 3),     # for information (math variables count here)
    }


def readability_report(pages, expected_title: str = "", thresholds=None, hidden_text_pages=None,
                       unchecked_pages=None) -> dict:
    """Measure how machine-readable the extracted text is, for the whole PDF and for its first pages.
    Returns the numbers, 'readable' (True only if every check passes) and 'reasons' (the failed checks)."""
    th = dict(READABILITY)
    if thresholds:
        th.update(thresholds)
    hidden = list(hidden_text_pages or [])
    unchecked = list(unchecked_pages or [])
    n_pages = len(pages)
    whole = _text_stats(pages)
    head = _text_stats(pages[:th["head_pages"]])
    rep = {"pages": n_pages}
    rep.update(whole)
    rep["words_per_page"] = round(whole["words"] / max(1, n_pages), 1)
    rep["pages_with_text"] = round(sum(1 for p in pages if count_words(p) >= 50) / max(1, n_pages), 3)
    rep["hidden_text_pages"] = hidden
    rep.update({f"head_{k}": v for k, v in head.items()})
    first = [p for i, p in enumerate(pages[:1] + drop_front_matter(pages)[:2]) if i == 0 or p is not pages[0]]
    rep["title_match"] = title_match(expected_title, first) if expected_title else None
    rep["title_words_match"] = title_words_match(expected_title, "\n".join(first)) if expected_title else None

    checks = [
        (n_pages < th["min_pages"], f"only {n_pages} page(s)"),
        (n_pages > th["max_pages"], f"{n_pages} pages (a volume, not one paper)"),
        (whole["words"] < th["min_words"], f"only {whole['words']} words"),
        (rep["words_per_page"] < th["min_words_per_page"], f"{rep['words_per_page']} words/page"),
        (rep["pages_with_text"] < th["min_pages_with_text"], f"only {rep['pages_with_text']:.0%} of pages have text"),
        (whole["cid_ratio"] > th["max_cid_ratio"], f"unmapped glyphs ratio {whole['cid_ratio']}"),
        (whole["bad_char_ratio"] > th["max_bad_char_ratio"], f"bad-character ratio {whole['bad_char_ratio']}"),
        (whole["stopword_ratio"] < th["min_stopword_ratio"],
         f"common-word ratio {whole['stopword_ratio']} (garbled or not English)"),
        (whole["long_token_ratio"] > th["max_long_token_ratio"], f"run-together words {whole['long_token_ratio']}"),
        (whole["spaced_letter_ratio"] > th["max_spaced_letter_ratio"],
         f"letters spaced apart {whole['spaced_letter_ratio']}"),
        (len(hidden) > th["max_hidden_text_pages"],
         f"hidden text in the text layer of page(s) {', '.join(str(p) for p in hidden)} (read by OCR)"),
        (bool(unchecked), f"the hidden-text check (OCR) failed on page(s) {', '.join(str(p) for p in unchecked)}"),
        (head["words"] < th["min_head_words"], f"first pages: only {head['words']} words"),
        (head["cid_ratio"] > th["max_head_cid_ratio"], f"first pages: unmapped glyphs {head['cid_ratio']}"),
        (head["bad_char_ratio"] > th["max_head_bad_char_ratio"], f"first pages: bad characters {head['bad_char_ratio']}"),
        (head["stopword_ratio"] < th["min_head_stopword_ratio"], f"first pages: common-word ratio {head['stopword_ratio']}"),
        (head["long_token_ratio"] > th["max_head_long_token_ratio"], f"first pages: run-together words {head['long_token_ratio']}"),
        (head["spaced_letter_ratio"] > th["max_head_spaced_letter_ratio"],
         f"first pages: letters spaced apart {head['spaced_letter_ratio']}"),
        (rep["title_match"] is not None and rep["title_match"] < th["min_title_match"],
         f"title match {rep['title_match']} (title not found as a phrase: wrong paper or unreadable first page)"),
    ]
    reasons = [msg for failed, msg in checks if failed]
    rep["readable"] = not reasons
    rep["reasons"] = "; ".join(reasons)
    return rep


# ---------------------------------------------------------------------------------------------
#  cache (so a PDF is parsed once; keyed by the PDF's sha256, so renaming a file does not matter)
# ---------------------------------------------------------------------------------------------

def _finish(d, expected_title):
    d["clean_text"] = clean_text(d["pages"]) if d["pages"] else ""
    d["report"] = readability_report(d["pages"], expected_title, hidden_text_pages=d.get("hidden_text_pages"),
                                     unchecked_pages=d.get("unchecked_pages"))
    return d


def cached(pdf_path, cache_dir=None, digest=None):
    """The cached extraction of this PDF (this EXTRACTOR_VERSION), or None."""
    cache_dir = Path(cache_dir or TEXT_CACHE)
    digest = digest or sha256_file(pdf_path)
    f = cache_dir / f"{digest}.json"
    if f.exists():
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("extractor_version") == EXTRACTOR_VERSION:
                return d
        except (OSError, ValueError):
            pass
    return None


def load_or_extract(pdf_path, cache_dir=None, expected_title: str = "", extract: bool = True):
    """Return a dict: sha256, pages (list), clean_text, extractor, error, report (readability), page_count,
    hidden_text_pages, dense_pages, confidence. From the cache if this PDF was read before; else read now with
    Docling (extract=False: only the cache; a PDF not in it comes back with an error and no pages)."""
    pdf_path = Path(pdf_path)
    cache_dir = Path(cache_dir or TEXT_CACHE)
    digest = sha256_file(pdf_path)
    d = cached(pdf_path, cache_dir, digest)
    if d is not None:
        return _finish(d, expected_title)
    base = {"sha256": digest, "extractor_version": EXTRACTOR_VERSION, "extractor": "", "pages": [],
            "page_count": 0, "hidden_text_pages": [], "dense_pages": [], "confidence": {}, "note": ""}
    if not extract:
        return _finish(dict(base, error=f"not in the text cache ({cache_dir.name}/): run pdf_text.py on it"),
                       expected_title)
    pages, info, error = extract_pages(pdf_path)
    d = dict(base, **info, pages=pages, error=error)
    if pages:
        cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = cache_dir / f".{digest}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        tmp.replace(cache_dir / f"{digest}.json")
    return _finish(d, expected_title)


# ---------------------------------------------------------------------------------------------
#  command line: fill the cache
# ---------------------------------------------------------------------------------------------

ALL_DIRS = ["seed_few_shot_examples/five_relevant", "seed_few_shot_examples/five_not_relevant",
            "seed_phase_one_test/yes_relevant_seed", "seed_phase_one_test/not_relevant_seed", "seed_special",
            "data_phase_two"]


def _pdfs_in(paths):
    out = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            out += sorted(q for q in p.iterdir() if q.suffix.lower() == ".pdf" and not q.name.startswith("."))
        elif p.suffix.lower() == ".pdf":
            out.append(p)
    return out


def _work(args):
    path, cache_dir = args
    t0 = time.time()
    try:
        d = load_or_extract(path, cache_dir)
    except Exception as e:                     # noqa: BLE001
        return {"pdf": path, "error": f"{type(e).__name__}: {str(e)[:200]}", "seconds": round(time.time() - t0, 1)}
    r = d["report"]
    return {"pdf": path, "error": d["error"], "pages": r["pages"], "words": r["words"], "readable": r["readable"],
            "reasons": r["reasons"], "hidden": d.get("hidden_text_pages", []), "dense": len(d.get("dense_pages", [])),
            "seconds": round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", help="PDF files or folders")
    ap.add_argument("--all", action="store_true", help="every PDF of Phases 1-3 (seed folders + data_phase_two)")
    ap.add_argument("--workers", type=int, default=3, help="Docling processes at once (each uses ~2 GB of memory)")
    ap.add_argument("--cache-dir", default=str(TEXT_CACHE))
    ap.add_argument("--show", action="store_true", help="print the text the model reads + the readability report")
    a = ap.parse_args()
    paths = list(a.paths) + ([str(HERE.parent / d) for d in ALL_DIRS] if a.all else [])
    pdfs = _pdfs_in(paths)
    if not pdfs:
        ap.error("no PDFs given (paths or --all)")
    if a.show:
        for p in pdfs:
            d = load_or_extract(p, a.cache_dir)
            print(f"===== {p}  ({d['extractor'] or 'cache'})\n{d['clean_text']}\n")
            print(json.dumps({k: d["report"][k] for k in ("pages", "words", "readable", "reasons",
                                                          "hidden_text_pages")}, ensure_ascii=False))
        return
    todo = [p for p in pdfs if cached(p, a.cache_dir) is None]
    print(f"[TEXT] {len(pdfs)} PDFs, {len(pdfs) - len(todo)} already in {a.cache_dir}; reading {len(todo)} with "
          f"Docling, {a.workers} at a time ({docling_versions()})")
    if not todo:
        return
    t0, done, problems = time.time(), 0, []
    jobs = [(str(p), a.cache_dir) for p in todo]
    if a.workers > 1:
        import concurrent.futures as cf
        import multiprocessing as mp
        with cf.ProcessPoolExecutor(max_workers=a.workers, mp_context=mp.get_context("spawn")) as ex:
            results = ex.map(_work, jobs)
            for r in results:
                done += 1
                _progress(r, done, len(todo), t0, problems)
    else:
        for j in jobs:
            done += 1
            _progress(_work(j), done, len(todo), t0, problems)
    print(f"[TEXT] done in {(time.time() - t0) / 60:.0f} min. {len(problems)} PDF(s) with an error or not readable"
          + (":" if problems else "."))
    for line in problems:
        print("   " + line)


def _progress(r, done, total, t0, problems):
    name = Path(r["pdf"]).name
    el = time.time() - t0
    if r["error"]:
        problems.append(f"{name}: ERROR {r['error']}")
        flag = f"ERROR {r['error'][:100]}"
    else:
        flag = "ok" if r["readable"] else f"not readable: {r['reasons'][:100]}"
        if not r["readable"]:
            problems.append(f"{name}: {r['reasons']}")
        if r["hidden"]:
            flag += f"  [hidden text on page(s) {r['hidden']}]"
    print(f"[{done}/{total}] {name}: {r.get('pages', '?')} pages, {r.get('words', '?')} words, {r['seconds']}s  {flag}"
          f"   (~{el / done * (total - done) / 60:.0f} min left)", flush=True)


if __name__ == "__main__":
    main()
