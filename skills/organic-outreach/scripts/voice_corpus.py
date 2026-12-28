#!/usr/bin/env python3
"""Turn your own LinkedIn data export into a voice corpus and a reply-rate tally. Standard library only.

  python3 scripts/voice_corpus.py linkedin <export.zip or folder> [--me "Your Name"] [--data DIR]
  python3 scripts/voice_corpus.py text     <file.txt> [--channel cold-email] [--data DIR]   # extra sent messages,
                                                                                           # blank line between them
  python3 scripts/voice_corpus.py scrub    [--data DIR]   # work/*.jsonl -> clean/kept.jsonl (names, emails, links masked)
  python3 scripts/voice_corpus.py stats    [--data DIR]   # clean/kept.jsonl -> clean/stats.json
  python3 scripts/voice_corpus.py tally    [--data DIR]   # clean/kept.jsonl -> reply-tally.md (reply rate per approach)
  python3 scripts/voice_corpus.py draft    [--data DIR]   # stats + tally -> voice-profile.draft.md and exemplar candidates
  python3 scripts/voice_corpus.py all <export> [--me ...] [--data DIR]   # linkedin, scrub, stats, tally, draft

DIR defaults to ./my-data. It holds your real messages, so my-data, or a new DIR, gets its own .gitignore that keeps all of it out of git.
Never commit it.

What is kept: only text YOU wrote. Other people's messages are read once to tell whether you got a reply, then
dropped. Their names, and any connection your messages name in full, are collected into DIR/names_to_mask.txt (local) so
scrub can mask them in your text.
"""
import csv, io, json, re, statistics, sys, unicodedata, zipfile
from collections import Counter, defaultdict
from datetime import datetime
from functools import lru_cache
from itertools import takewhile
from pathlib import Path

SENT_SPLIT = re.compile(r"(?<=[.?!])\s+|\n+")


# ---------------- small helpers ----------------
def arg(flag, default=None):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def positional():
    out, skip = [], False
    for a in sys.argv[2:]:
        if skip:
            skip = False
            continue
        if a.startswith("--"):
            skip = True
            continue
        out.append(a)
    return out


def data_dir():
    return Path(arg("--data", "my-data"))


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} rows -> {path}")


def read_jsonl(path):
    with open(path, encoding="utf-8-sig") as f:
        return [json.loads(l) for l in f if l.strip()]


def start_private(d):
    """my-data, or a new folder that holds nothing but the export zip, keeps itself out of git. A folder used for other things is left alone."""
    held = [p for p in d.iterdir() if p.suffix.lower() != ".zip"] if d.exists() else []
    if not (d / ".gitignore").exists() and (d.name == "my-data" or not held):
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitignore").write_text("# Your real messages. Never commit.\n*\n", encoding="utf-8")


def add_names(d, names, me):
    f = d / "names_to_mask.txt"
    existing = set()
    if f.exists():
        existing = {l.strip() for l in f.read_text(encoding="utf-8-sig").splitlines() if l.strip()}
    mine = {n.lower() for n in me}
    new = {n.strip() for n in names if n and n.strip() and n.strip().lower() not in mine}
    d.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(sorted(existing | new)) + "\n", encoding="utf-8")


def parse_date(s):
    s = (s or "").strip().replace(" UTC", "")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%m/%d/%y, %I:%M %p", "%m/%d/%Y, %I:%M %p",
                "%d %b %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def iso(s):
    d = parse_date(s)
    return d.strftime("%Y-%m-%d %H:%M") if d else (s or "")


# ---------------- LinkedIn export ----------------
def _decode_csv_bytes(raw):
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def open_csvs(path):
    p, out = Path(path), {}
    if not p.exists():
        sys.exit(f"error: export not found: {path}")
    if p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.lower().endswith(".csv"):
                    out[Path(n).name.lower()] = _decode_csv_bytes(z.read(n))
    else:
        for f in p.rglob("*.csv"):
            out[f.name.lower()] = _decode_csv_bytes(f.read_bytes())
    return out


def rows_ci(text):
    """CSV rows with lower-cased keys. LinkedIn puts a 'Notes:' preamble above the header in some files."""
    lines = text.splitlines()
    start = 0
    for i, l in enumerate(lines[:10]):
        if l.lower().startswith("notes") or not l.strip() or l.startswith('"When exporting'):
            start = i + 1
        elif "," in l:
            break
    rdr = csv.DictReader(io.StringIO("\n".join(lines[start:])))
    for r in rdr:
        yield {(k or "").strip().lower(): (v or "").strip() for k, v in r.items() if k is not None}


def find_me(csvs, cli_me):
    if cli_me:
        return {cli_me, cli_me.split()[0]}
    prof = csvs.get("profile.csv")
    if prof:
        for r in rows_ci(prof):
            full = f"{r.get('first name', '')} {r.get('last name', '')}".strip()
            if full:
                return {full, r.get("first name", "")}
    # fall back: the sender who appears in the most conversations is the archive owner
    msgs = csvs.get("messages.csv")
    if msgs:
        per = defaultdict(set)
        for r in rows_ci(msgs):
            per[r.get("from", "")].add(r.get("conversation id"))
        if per:
            name = max(per, key=lambda k: len(per[k]))
            return {name, name.split()[0]}
    sys.exit("could not tell who you are; pass --me \"Your Name\"")


def cmd_linkedin(path):
    d = data_dir()
    csvs = open_csvs(path)
    print("csv files found:", ", ".join(sorted(csvs)) or "none")
    me = find_me(csvs, arg("--me"))
    full_me = max(me, key=len)
    is_me = lambda n: n.strip().lower() == full_me.lower()
    print("archive owner:", full_me)
    rows, names, wrote_to_me = [], set(), set()

    msgs = csvs.get("messages.csv")
    if not msgs:
        print("no messages.csv in the export. Request the archive with Messages ticked (see references/linkedin-export.md).")
    else:
        convs = defaultdict(list)
        for r in rows_ci(msgs):
            if r.get("is message draft", "").lower() == "yes":
                continue
            convs[r.get("conversation id")].append(r)
        for cid, ms in convs.items():
            ms.sort(key=lambda r: parse_date(r.get("date")) or datetime.min)
            mine_since_theirs = 0
            for i, r in enumerate(ms):
                sender = r.get("from", "")
                if not is_me(sender):
                    names.add(sender)
                    wrote_to_me.add(sender.lower())
                    mine_since_theirs = 0
                    continue
                to = [n.strip() for n in r.get("to", "").split(",") if n.strip()]
                names.update(to)
                they_wrote_before = any(not is_me(x.get("from", "")) for x in ms[:i])
                replied = any(not is_me(x.get("from", "")) for x in ms[i + 1:])
                if not they_wrote_before and mine_since_theirs == 0:
                    step = "first-touch"
                elif not they_wrote_before:
                    step = "follow-up"
                else:
                    step = "in-thread" if mine_since_theirs == 0 else "follow-up"
                mine_since_theirs += 1
                folder = r.get("folder", "").lower()
                channel = "inmail" if ("inmail" in folder or (r.get("subject") and step == "first-touch")) else "dm"
                rows.append({"source": "linkedin", "id": f"{cid}:{i}", "date": iso(r.get("date")),
                             "channel": channel, "step": step, "text": r.get("content", ""),
                             "replied": replied, "counterpart_names": to,
                             "meta": {"subject": r.get("subject", "")}})

    # connection notes: Invitations.csv; accepted = the invitee is now in Connections.csv
    connected = set()
    con, inv = csvs.get("connections.csv"), csvs.get("invitations.csv")
    wrote = plain("\n".join([r["text"] + "\n" + r["meta"]["subject"] for r in rows] +
                            [r.get("message", "") for r in rows_ci(inv or "") if r.get("direction", "").upper() == "OUTGOING"]))
    if con:
        for r in rows_ci(con):
            if r.get("url"):
                connected.add(r["url"].rstrip("/").lower())
            full = f"{r.get('first name', '')} {r.get('last name', '')}".strip()
            if full:
                connected.add(full.lower())
                if " " in full and mask_name(wrote, full) != wrote:  # someone you name in a message, as in "Dana Cole said to ask you"
                    names.add(full)
    if inv:
        for j, r in enumerate(rows_ci(inv)):
            if r.get("direction", "").upper() != "OUTGOING" or not r.get("message"):
                continue
            to = r.get("to", "")
            names.add(to)
            url = r.get("inviteeprofileurl", "").rstrip("/").lower()
            accepted = bool(con) and ((url and url in connected) or to.lower() in connected)
            replied = bool(to) and to.lower() in wrote_to_me
            rows.append({"source": "linkedin", "id": f"inv:{j}", "date": iso(r.get("sent at")),
                         "channel": "connection-note", "step": "first-touch", "text": r.get("message", ""),
                         "replied": replied, "accepted": accepted if con else None,
                         "counterpart_names": [to], "meta": {}})
    if not rows:
        sys.exit("error: no messages found for this archive owner (check that messages.csv has rows and --me matches the FROM column)")
    start_private(d)
    add_names(d, names, me)
    (d / "me.txt").write_text("\n".join(sorted(me)) + "\n", encoding="utf-8")
    write_jsonl(d / "work" / "linkedin.jsonl", rows)


def cmd_text(path):
    d = data_dir()
    channel = arg("--channel", "cold-email")
    blocks = [b.strip() for b in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig")) if b.strip()]
    rows = [{"source": "text", "id": f"{Path(path).stem}:{i}", "date": "", "channel": channel, "step": "first-touch",
             "text": b, "replied": None, "counterpart_names": [], "meta": {}} for i, b in enumerate(blocks)]
    start_private(d)
    write_jsonl(d / "work" / f"text_{Path(path).stem}.jsonl", rows)


# ---------------- scrub ----------------
SENSITIVE = (r"\b(salary|salaries|rent|mortgage|debt|loan|bank|unemploy\w*|laid off|fired|therap\w*|doctor|"
             r"diagnos\w*|medication|anxiety|depress\w*|hospital|surgery|lawyer|lawsuit|divorce|password|"
             r"api key\w*|token|ssn|social security)\b")
EXPLETIVES = r"\b(f+u+c+k\w*|sh[i1]t\w*|bullshit|damn\w*|wtf|lmao)\b"


WORD = r"[^\W\d_][\w'’-]*"
CLOSED = r"(?=[ \t]*(?:[,!.?:;–—-]|$))"
GREETING = re.compile(
    rf"((?:^[^\w\n]*|[.!?][ \t]+)(?i:hi|hey|hello|howdy|dear|hiya|heya|good (?:morning|afternoon|evening))"
    rf"(?:[ \t]+|[ \t]*\n[ \t]*(?!(?i:hi|hey|hello|howdy|dear|hiya|heya)\b))"  # "Hi" on its own line, then "Priya"
    rf"(?:(?:Dr|Mr|Mrs|Ms|Prof)\.?[ \t]+)?)({WORD})"
    rf"((?:[ \t]+(?:{WORD}|&)){{1,4}}{CLOSED})?({CLOSED})?", re.M)
# Looser openings, where the word is a name only when a comma, a stop or the line's end follows it.
OPENING = re.compile(
    rf"((?:^[^\w\n]*|[.!?][ \t]+)(?i:(?:hi|hey|hello|good (?:morning|afternoon|evening))(?:,| there| again)|thanks|thank you|"
    rf"congrats|congratulations|(?:good )?morning|happy \w+day)[ \t]+)({WORD})((?:[ \t]+(?:{WORD}|&)){{1,4}})?{CLOSED}", re.M)
FIRST_LINE = re.compile(rf"(\A(?:(?i:subject:).*\n)?[ \t]*)({WORD})([ \t]+{WORD})?(?=[ \t]*[,–—-][ \t]*\n)")  # "Priya," alone on the first line
PARTICLES = set("van der den ter de la del di da dos du von bin al el le".split())  # small words inside a last name
NOT_A_NAME = set("""there all everyone everybody team folks both guys friend friends again hiring recruiting sir madam world howdy""".split())
# Capitalized words that open a sentence right after "Hey" with no comma. "Hey Hope," still counts as a name.
OPENERS = set("""absolutely amazing any appreciate are as awesome been big came can congrats congratulations could curious did
                 do excited fellow first from glad good great happy have here hope how huge if in is it just let long looks love loved my nice no not
                 noticed on quick random read really same saw so sorry sounds super thank thanks that the this totally wanted was we what
                 when where why would wow yes you your""".split())
# These open a sentence too, but can be a name (Sunday, Best, Dr. Last). Right after "Hi" they always count as one,
# except in "Hey Tuesday works for me".
MAYBE_NAMES = set("""hi hey hello dear hiya heya greetings regards best cheers sincerely welcome morning afternoon evening
                     question update last fyi honestly today tomorrow yesterday
                     monday tuesday wednesday thursday friday saturday sunday""".split())
OPENERS |= MAYBE_NAMES
NAMES_TOO = {"hope", "love", "long", "do"}                    # openers that are a name when a comma follows on the next line
# "Hi Linh" with "Le," wrapped onto the next line.
WRAPPED = re.compile(
    rf"((?:^[^\w\n]*|[.!?][ \t]+)(?i:hi|hey|hello|dear|hiya|heya|good (?:morning|afternoon|evening))(?:[ \t]+|[ \t]*\n[ \t]*)(?:(?:Dr|Mr|Mrs|Ms|Prof)\.?[ \t]+)?)"
    rf"({WORD})((?:[ \t]+{WORD})?)[ \t]*\n[ \t]*({WORD})(?=((?:[ \t]+{WORD})?)[ \t]*(?:[,!.?:;–—-]|\Z))", re.M)


STROKES = str.maketrans("ŁłØøĐđĦħŦŧı", "LlOoDdHhTti")  # letters Unicode does not count as a plain one plus an accent


@lru_cache(maxsize=1 << 16)
def plain(s):
    """Drop accents, straighten apostrophes and keep the length, so a match in the result points at the same place in the text."""
    s = s.replace("’", "'").translate(STROKES)
    if s.isascii():
        return s
    split = ((c, unicodedata.normalize("NFD", c)) for c in s)
    return "".join(d[0] if all(map(unicodedata.combining, d[1:])) else c for c, d in split)


@lru_cache(maxsize=1 << 16)
def lowered(s):
    """Lower case, with one space for every gap, so a name split over two lines is found too."""
    return " ".join(s.lower().split())


# Thai, Lao, Chinese, Japanese and Korean run a name into the next word, so there is no word edge to look for.
NO_SPACES = re.compile("[\u0e00-\u0eff\u1100-\u11ff\u3005-\u30ff\u3130-\u318f\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\U00020000-\U0003ffff]")


def mask_name(text, name):
    """Replace name with [NAME] as a whole word. Accents don't count (Zoë is Zoe), and an export may hold MAYA or maya for
    Maya, so any spelling that starts with a capital counts; an ordinary word does not (Will is not will)."""
    name, bare = " ".join(plain(name).split()), plain(text)
    if name.lower() not in lowered(bare):  # most names aren't in most messages, and an export can hold thousands of both
        return text
    edge = "" if NO_SPACES.search(name) else r"\b"
    for m in reversed(list(re.finditer(edge + r"\s+".join(map(re.escape, name.split())) + edge, bare, re.I))):
        if " ".join(m.group().split()) == name or m.group()[0].isupper():
            text = text[:m.start()] + "[NAME]" + text[m.end():]
    return text


def name_parts(name):
    """The words of a name, without the marks around a nickname (Robert "Bob" Chen), and both halves of Anne-Marie."""
    for word in name.split():
        word = word.strip(".,()[]\"“”„«»'‘’")
        yield word
        if "-" in word:
            yield from word.split("-")


def mask_greeting(text, mine):
    """Mask the names a message opens with, and again wherever it repeats them. Pasted messages come with no list of names,
    so this is all that catches them."""
    met = set()
    # "What's" opens a sentence like "What" does, "I'm" like "I", but the first part of No'am is not a word of its own.
    root = lambda w: re.sub("['’](s|re|ve|d|ll|m|t)$", "", w.lower())
    is_name = lambda w: w[0].isupper() and root(w) not in NOT_A_NAME | OPENERS | {"i"}

    def goes_on(after):
        """An ordinary word before the next "and": "Hi Dana Following up!" is a name and a sentence, not a last name."""
        words = [w.lower() for _, w in takewhile(lambda gw: gw[1].lower() not in ("and", "&"), after) if w[0].islower()]
        return any(w not in PARTICLES for w in words)

    def one(m):
        hello, first, rest = m.group(1), m.group(2), m.group(3) or ""
        closed = m.re is not GREETING or m.group(4) is not None
        word = first.lower()
        # "Hi" and "Thanks, that helps" on the next line is no name, but "Hope," or "Sterling," there is.
        loose = m.re is not GREETING or "\n" in hello and not word.endswith("ing") and word not in NAMES_TOO
        if len(first) < 2 or not first[0].isupper() or root(first) == "i" or word in NOT_A_NAME or word in mine:
            return m.group(0)
        greeted = m.re is GREETING and word in MAYBE_NAMES and not re.match(r"[ \t]+works for\b", m.string[m.end(2):])
        if not greeted and (root(first) in OPENERS or word.endswith("ing")) and (rest or not closed or loose):
            return m.group(0)
        out, words, left = "[NAME]", [first], re.findall(r"([ \t]+)(\S+)", rest)
        team = False
        if m.re is GREETING and 1 <= len(left) <= 2 and all(w[0].isupper() and root(w) != "i" for _, w in left):
            # "Hi Linh Le," or "Hi Dana Long!": only capitals up to the stop, so all of it is the name, ordinary words too.
            team = any(w.lower() in NOT_A_NAME for _, w in left)
            words, left = words + [w for _, w in left if is_name(w)], []
        while left:                                           # "Dana van der Berg and Priya": every name, up to the first other word
            at = next((i for i, (_, w) in enumerate(left) if w.lower() not in PARTICLES), len(left))
            if at < len(left) and is_name(left[at][1]) and not goes_on(left[at + 1:]):
                words.append(left[at][1])
                left = left[at + 1:]
            elif len(left) > 1 and left[0][1].lower() in ("and", "&") and is_name(left[1][1]):
                out += "".join(left[0]) + left[1][0] + "[NAME]"
                words.append(left[1][1])
                left = left[2:]
            else:
                break
        if left and m.re is FIRST_LINE:                       # "Friday update -"
            return m.group(0)
        # "Hi Acme team," greets nobody by name and a first line is a guess, so neither is masked again further down.
        if m.re is not FIRST_LINE and closed and not team and (not left or left[0][1].lower() in ("and", "&")):
            met.update(w for w in words if len(w) > 2 and w.lower() not in mine)
        return hello + out + "".join(gap + w for gap, w in left)

    def unwrap(m):
        hello, first, second, last, more = m.groups()
        known = lambda w: is_name(w) or w[0].isupper() and w.lower() in MAYBE_NAMES
        if known(first) and (known(last) or last.lower() in NAMES_TOO) and all(w[0].isupper() for w in (last + second + more).split()):
            return f"{hello}{first}{second} {last}"
        return m.group(0)

    text = WRAPPED.sub(unwrap, text)
    for opening in (GREETING, OPENING, FIRST_LINE):
        text = opening.sub(one, text)
    for name in met:
        text = mask_name(text, name)
    return text


def mask(text, names, me):
    t = unicodedata.normalize("NFC", text)
    t = re.sub(r"\S+@\S+\.\w+", "[EMAIL]", t)
    t = re.sub(r"\+\d[\d ().\u00a0-]{6,18}\d\b|\(?\b(?:1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b", "[PHONE]", t)
    t = re.sub(
        r"https?://\S+|www\.\S+|\b(?:linkedin\.com/(?:in|pub|company|sales)/|(?:x|twitter)\.com/[A-Za-z0-9_]+|github\.com/[A-Za-z0-9_-]+)\S*",
        "[URL]", t, flags=re.I
    )
    mine = {m.lower() for m in me}
    for n in sorted(names, key=len, reverse=True):
        n = unicodedata.normalize("NFC", n)
        if len(n) < 2 or n.lower() in mine or n.lower() == "linkedin member":  # what LinkedIn calls a closed account, not a name
            continue
        t = mask_name(t, n)
        for part in name_parts(n):
            if len(part) > 2 and part.lower() not in mine:
                t = mask_name(t, part)
    return mask_greeting(t, mine)


def cmd_scrub():
    d = data_dir()
    names = []
    if (d / "names_to_mask.txt").exists():
        names = [l.strip() for l in (d / "names_to_mask.txt").read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    me = []
    if (d / "me.txt").exists():
        me = [l.strip() for l in (d / "me.txt").read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    kept, dropped = [], []
    for f in sorted((d / "work").glob("*.jsonl")):
        for r in read_jsonl(f):
            text = (r.get("text") or "").strip()
            if not text:
                continue
            good, cut, gap = [], Counter(), ""
            for s in re.split(f"({SENT_SPLIT.pattern})", text):
                if not s.strip():
                    gap = "\n" if "\n" in s else gap or " "
                    continue
                s = s.strip()
                if re.search(EXPLETIVES, s, re.I):
                    cut["expletive"] += 1
                    continue
                if re.search(SENSITIVE, s, re.I):
                    cut["sensitive"] += 1
                    continue
                good += [gap if good else "", s]
                gap = ""
            theirs = names + r.get("counterpart_names", [])
            # A greeting is found by where its line starts and ends, so the lines are joined only after masking.
            clean = mask("".join(good), theirs, me).replace("\n", " ")
            if len(clean.split()) < 4:
                dropped.append({"id": r["id"], "drop_reasons": ["too little left after scrub"] + list(cut)})
                continue
            meta = {k: mask(v, theirs, me) for k, v in (r.get("meta") or {}).items()}
            kept.append({**r, "text": clean, "meta": meta, "counterpart_names": [], "scrubbed": dict(cut),
                         "weight": 3 if r.get("replied") else 1})
    write_jsonl(d / "clean" / "kept.jsonl", kept)
    write_jsonl(d / "clean" / "dropped.jsonl", dropped)


# ---------------- stats ----------------
STOP = set("the a an and or but to of in on for with at by from is are was were be been it this that i you we my your "
           "me so if as just about have has had do did not no can will would could should there their they them he "
           "she his her what when how all any up out its it's i'm i've i'd don't name".split())
CONTRACTION = re.compile(r"\b\w+'(s|re|ve|d|ll|m|t)\b", re.I)


def describe(rs):
    sents, openers, closers, words, bigr = [], Counter(), Counter(), Counter(), Counter()
    contr = q = ex = total_w = 0
    for r in rs:
        t = r["text"]
        ss = [s for s in SENT_SPLIT.split(t) if s.strip()]
        sents += [len(s.split()) for s in ss]
        if ss:
            openers[" ".join(ss[0].split()[:2]).lower().strip(",")] += 1
            closers[ss[-1].split()[-1].lower()] += 1 if len(ss) > 1 else 0
        toks = re.findall(r"[a-z']+", t.lower())
        total_w += len(toks)
        contr += len(CONTRACTION.findall(t))
        q += t.count("?")
        ex += t.count("!")
        words.update(w for w in toks if w not in STOP and len(w) > 2)
        bigr.update(" ".join(p) for p in zip(toks, toks[1:]) if not set(p) <= STOP)
    lens = [len(r["text"].split()) for r in rs]
    return {
        "messages": len(rs), "replied": sum(1 for r in rs if r.get("replied")),
        "words_per_message_median": statistics.median(lens) if lens else None,
        "sentence_len_mean": round(statistics.mean(sents), 1) if sents else None,
        "sentence_len_stdev": round(statistics.pstdev(sents), 1) if sents else None,
        "contractions_per_100w": round(100 * contr / max(total_w, 1), 2),
        "questions_per_msg": round(q / max(len(rs), 1), 2),
        "exclaims_per_msg": round(ex / max(len(rs), 1), 2),
        "top_openers": openers.most_common(10),
        "top_words": words.most_common(30),
        "top_phrases": bigr.most_common(20),
    }


def cmd_stats():
    d = data_dir()
    rows = read_jsonl(d / "clean" / "kept.jsonl")
    out = {"ALL": describe(rows),
           "replied": describe([r for r in rows if r.get("replied")]),
           "no_reply": describe([r for r in rows if r.get("replied") is False])}
    for ch in sorted({r["channel"] for r in rows}):
        out[ch] = describe([r for r in rows if r["channel"] == ch])
    (d / "clean" / "stats.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"wrote {d / 'clean' / 'stats.json'}")


# ---------------- tally ----------------
ASK_TIME = re.compile(r"\b(\d+|five|ten|fifteen|twenty)\s*min|\b(call|chat|coffee|zoom|meet)\b", re.I)


def bucket_len(n):
    return "under 25 words" if n < 25 else ("25 to 70 words" if n <= 70 else "over 70 words")


def approach(r):
    t = r["text"]
    shape = "asks for a call or time" if ASK_TIME.search(t) else ("asks a question" if "?" in t else "no question")
    return shape


def rate(rs, key="replied"):
    n = len(rs)
    k = sum(1 for r in rs if r.get(key))
    return n, k, (f"{round(100 * k / n)}%" if n else "-")


def cmd_tally():
    d = data_dir()
    rows = read_jsonl(d / "clean" / "kept.jsonl")
    firsts = [r for r in rows if r.get("step") == "first-touch" and r.get("replied") is not None]
    lines = ["# Reply tally", "",
             f"Built {arg('--as-of') or f'{datetime.now():%Y-%m-%d}'} from {len(rows)} of your sent messages. A reply means the other person",
             "wrote anything later in the same conversation. Small groups (n under 10) are a hint, not a finding.", "",
             "## First touches by channel", "", "| Channel | Sent | Replied | Rate | Accepted |", "|---|---|---|---|---|"]
    for ch in sorted({r["channel"] for r in firsts}):
        rs = [r for r in firsts if r["channel"] == ch]
        n, k, p = rate(rs)
        acc = [r for r in rs if r.get("accepted") is not None]
        a = f"{sum(1 for r in acc if r['accepted'])} of {len(acc)}" if acc else "-"
        lines.append(f"| {ch} | {n} | {k} | {p} | {a} |")
    lines += ["", "## First touches by shape", "", "| Shape | Length | Sent | Replied | Rate |", "|---|---|---|---|---|"]
    groups = defaultdict(list)
    for r in firsts:
        groups[(approach(r), bucket_len(len(r["text"].split())))].append(r)
    for (shape, ln), rs in sorted(groups.items(), key=lambda kv: -rate(kv[1])[1]):
        n, k, p = rate(rs)
        lines.append(f"| {shape} | {ln} | {n} | {k} | {p} |")
    fu = [r for r in rows if r.get("step") == "follow-up" and r.get("replied") is not None]
    if fu:
        n, k, p = rate(fu)
        lines += ["", "## Follow-ups (you wrote again before they answered)", "",
                  f"{n} sent, {k} got a reply ({p})."]
    lines += ["", "## Best openers (first two words, first touches with 3 or more sends)", "",
              "| Opener | Sent | Replied | Rate |", "|---|---|---|---|"]
    op = defaultdict(list)
    for r in firsts:
        op[" ".join(r["text"].split()[:2]).strip(",").lower()].append(r)
    for o, rs in sorted(op.items(), key=lambda kv: (-rate(kv[1])[1], -len(kv[1]))):
        if len(rs) >= 3:
            n, k, p = rate(rs)
            lines.append(f"| {o} | {n} | {k} | {p} |")
    (d / "reply-tally.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {d / 'reply-tally.md'}")


# ---------------- draft profile ----------------
def cmd_draft():
    d = data_dir()
    rows = read_jsonl(d / "clean" / "kept.jsonl")
    st = json.loads((d / "clean" / "stats.json").read_text(encoding="utf-8-sig"))
    a, rep, no = st["ALL"], st["replied"], st["no_reply"]
    fmt = lambda pairs: ", ".join(f'"{k}" ({v})' for k, v in pairs[:8]) or "none yet"
    md = [
        "# Voice profile (draft, numbers filled by voice_corpus.py)", "",
        "The agent finishes this file with you: read the numbers, read the exemplar candidates, then write each",
        "section in plain words. Delete this paragraph when done.", "",
        "## The numbers", "",
        "| | All sent | Got a reply | No reply |", "|---|---|---|---|",
        f"| Messages | {a['messages']} | {rep['messages']} | {no['messages']} |",
        f"| Median words | {a['words_per_message_median']} | {rep['words_per_message_median']} | {no['words_per_message_median']} |",
        f"| Sentence length (mean, stdev) | {a['sentence_len_mean']}, {a['sentence_len_stdev']} | "
        f"{rep['sentence_len_mean']}, {rep['sentence_len_stdev']} | {no['sentence_len_mean']}, {no['sentence_len_stdev']} |",
        f"| Contractions per 100 words | {a['contractions_per_100w']} | {rep['contractions_per_100w']} | {no['contractions_per_100w']} |",
        f"| Questions per message | {a['questions_per_msg']} | {rep['questions_per_msg']} | {no['questions_per_msg']} |",
        f"| Exclamation points per message | {a['exclaims_per_msg']} | {rep['exclaims_per_msg']} | {no['exclaims_per_msg']} |",
        "", f"Openers you use most: {fmt(a['top_openers'])}", "",
        f"Openers in messages that got replies: {fmt(rep['top_openers'])}", "",
        f"Phrases you repeat: {fmt(a['top_phrases'])}", "",
        "## How I open", "- {two or three real openers, quoted, from the replied column first}", "",
        "## Sentence length and rhythm", "- {from the numbers above, in words}", "",
        "## Words I use, words I never use", "- Use: {plain words from your phrase list}", "- Never: {}", "",
        "## How I ask", "- {your usual ask per channel, quoted from an exemplar}", "",
        "## How I sign off", "- {exactly}", "",
        "## Habits to keep out of outreach", "- {filler, hedges, intensifiers the numbers show}", "",
        "## What got replies", "See `reply-tally.md`. The learning loop adds one row per approach as results come in.", "",
        "| Approach | Channel | Period | Sent | Replies | Notes |", "|---|---|---|---|---|---|", "",
    ]
    (d / "voice-profile.draft.md").write_text("\n".join(md), encoding="utf-8")
    cand = sorted([r for r in rows if r.get("step") == "first-touch"],
                  key=lambda r: (not r.get("replied"), not r.get("accepted"), len(r["text"])))
    ex = ["# Exemplar candidates", "",
          "Your own first touches, replied first, names already masked. Pick 5 to 10 for `exemplars.md`, note why each",
          "worked, and fix anything that breaks a hard rule (say what you changed).", ""]
    for r in cand[:20]:
        tag = "replied" if r.get("replied") else ("accepted" if r.get("accepted") else "no reply")
        ex += [f"### {r['channel']}, {r['date'][:7]}, {tag}", "", "> " + r["text"].replace("\n", "\n> "), ""]
    (d / "exemplar-candidates.md").write_text("\n".join(ex), encoding="utf-8")
    print(f"wrote {d / 'voice-profile.draft.md'} and {d / 'exemplar-candidates.md'}")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 else 2)
    cmd, pos = sys.argv[1], positional()
    if cmd == "all":
        cmd_linkedin(pos[0]); cmd_scrub(); cmd_stats(); cmd_tally(); cmd_draft()
    else:
        {"linkedin": lambda: cmd_linkedin(pos[0]), "text": lambda: cmd_text(pos[0]), "scrub": cmd_scrub,
         "stats": cmd_stats, "tally": cmd_tally, "draft": cmd_draft}[cmd]()
