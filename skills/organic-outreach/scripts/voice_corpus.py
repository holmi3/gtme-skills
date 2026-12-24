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

DIR defaults to ./my-data. It holds your real messages, so it is git-ignored. Never commit it.

What is kept: only text YOU wrote. Other people's messages are read once to tell whether you got a reply, then
dropped. Their names are collected into DIR/names_to_mask.txt (local) so scrub can mask them in your text.
"""
import unicodedata
import csv, io, json, re, statistics, sys, zipfile
from collections import Counter, defaultdict
from datetime import datetime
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
    con = csvs.get("connections.csv")
    if con:
        for r in rows_ci(con):
            if r.get("url"):
                connected.add(r["url"].rstrip("/").lower())
            full = f"{r.get('first name', '')} {r.get('last name', '')}".strip()
            if full:
                connected.add(full.lower())
    inv = csvs.get("invitations.csv")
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
    add_names(d, names, me)
    (d / "me.txt").write_text("\n".join(sorted(me)) + "\n", encoding="utf-8")
    write_jsonl(d / "work" / "linkedin.jsonl", rows)


def cmd_text(path):
    d = data_dir()
    channel = arg("--channel", "cold-email")
    blocks = [b.strip() for b in re.split(r"\n\s*\n", Path(path).read_text(encoding="utf-8-sig")) if b.strip()]
    rows = [{"source": "text", "id": f"{Path(path).stem}:{i}", "date": "", "channel": channel, "step": "first-touch",
             "text": b, "replied": None, "counterpart_names": [], "meta": {}} for i, b in enumerate(blocks)]
    write_jsonl(d / "work" / f"text_{Path(path).stem}.jsonl", rows)


# ---------------- scrub ----------------
SENSITIVE = (r"\b(salary|salaries|rent|mortgage|debt|loan|bank|unemploy\w*|laid off|fired|therap\w*|doctor|"
             r"diagnos\w*|medication|anxiety|depress\w*|hospital|surgery|lawyer|lawsuit|divorce|password|"
             r"api key\w*|token|ssn|social security)\b")
EXPLETIVES = r"\b(f+u+c+k\w*|sh[i1]t\w*|bullshit|damn\w*|wtf|lmao)\b"


GREETING_NAME = re.compile(
    r"\b(Hi|Hey|Hello|Dear|Hiya|Heya|Good morning|Good afternoon|Good evening)(\s+)"
    r"([A-Z][^\W\d_]*(?:[-'’][^\W\d_]+)*(?:\s+[A-Z][^\W\d_]*(?:[-'’][^\W\d_]+)*)?)"
)
NOT_A_NAME = set("there all everyone everybody team folks both guys friend friends again".split())


ACCENTED_WORD = re.compile(r"(?<![^\W\d_])[^\W\d_]+(?![^\W\d_])")


def fold(s):
    """Lowercase and drop accents, so Zoë matches Zoe."""
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def mask(text, names, me):
    t = re.sub(r"\S+@\S+\.\w+", "[EMAIL]", text)
    t = re.sub(r"\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}\b", "[PHONE]", t)
    t = re.sub(
        r"https?://\S+|www\.\S+|\b(?:linkedin\.com/(?:in|pub|company|sales)/|(?:x|twitter)\.com/[A-Za-z0-9_]+|github\.com/[A-Za-z0-9_-]+)\S*",
        "[URL]", t, flags=re.I
    )
    mine = {m.lower() for m in me}
    for n in sorted(names, key=len, reverse=True):
        if len(n) < 2 or n.lower() in mine:
            continue
        t = mask_name(t, n)
        for part in n.split():
            if len(part) > 2 and part.lower() not in mine:
                t = mask_name(t, part)
    # A greeting names the person even when no export listed them (pasted text has no names list).
    def greet(m):
        words = m.group(3).split()
        if fold(words[0]) in NOT_A_NAME or all(fold(w) in mine for w in words):
            return m.group(0)
        return m.group(1) + m.group(2) + "[NAME]"
    t = GREETING_NAME.sub(greet, t)
    # A capitalized word written with accented letters (Jose with an accent, say) is a person's name far more
    # often than not, even when it is not in the greeting or the names list.
    def accented(m):
        w = m.group(0)
        if w.isascii() or not w[0].isupper() or fold(w) in mine or not any(ord(c) > 127 and c.isalpha() for c in w):
            return w
        return "[NAME]"
    return ACCENTED_WORD.sub(accented, t)


def mask_name(t, n):
    """Replace n with [NAME] as a whole word, ignoring case-insensitive accent differences."""
    want = fold(n)
    pat = re.compile(r"(?<![^\W\d_])[^\W\d_](?:[^\W\d_]|[\u0300-\u036f'’-])*(?![^\W\d_])")
    return pat.sub(lambda m: "[NAME]" if fold(m.group(0)) == want else m.group(0), t)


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
            good, cut = [], Counter()
            for s in SENT_SPLIT.split(text):
                s = s.strip()
                if not s:
                    continue
                if re.search(EXPLETIVES, s, re.I):
                    cut["expletive"] += 1
                    continue
                if re.search(SENSITIVE, s, re.I):
                    cut["sensitive"] += 1
                    continue
                good.append(s)
            clean = mask(" ".join(good), names + r.get("counterpart_names", []), me)
            if len(clean.split()) < 4:
                dropped.append({"id": r["id"], "drop_reasons": ["too little left after scrub"] + list(cut)})
                continue
            kept.append({**r, "text": clean, "counterpart_names": [], "scrubbed": dict(cut),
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
