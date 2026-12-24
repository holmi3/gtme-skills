#!/usr/bin/env python3
"""check_briefs.py: hold every account brief to its fact pack. Standard library only.

    python check_briefs.py --model model.json --facts facts.jsonl --briefs briefs.csv            # check, writes nothing
    python check_briefs.py --model model.json --facts facts.jsonl --briefs briefs.csv --apply accounts.csv

briefs.csv columns: domain (the model's key), brief, note. A blank brief needs a note saying why.

Checks, one line per failure, exit code 1 if any:
- every pack in scope has a brief, or a note explaining the blank
- word count inside the model's brief.min_words to brief.max_words, one paragraph
- every number in the brief (digits or spelled-out words) appears in the pack (a date gives its year, and its day next to the month),
  and numeric facts are not swapped across labels
- no score language, no internal wording (model brief.banned), no dash used as punctuation, no URL or email
- the brief names the pack's owner title
- no two briefs are the same once the company name is taken out
--apply (only when every check passes) writes brief, owner, champion and owner_basis onto the account file, after
saving a .bak copy beside it.
"""
import argparse, json, re, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import read, read_json, read_text, write  # noqa: E402

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
ISO_DATE = re.compile(r"\b(\d{4})-\d{2}(?:-\d{2})?\b")
MULT = re.compile(r"\bx\d+(?:\.\d+)?\b", re.I)
DASH = re.compile("[—–]| -- | - ")
LINK = re.compile(
    r"https?://|www\.|\S+@\S+\.\w|\b(?:linkedin\.com/(?:in|pub|company|sales)/|(?:x|twitter)\.com/[A-Za-z0-9_]+|github\.com/[A-Za-z0-9_-]+)",
    re.I,
)
ROLE_WORDS = {
    "VP", "Head", "Chief", "Director", "Manager", "Lead", "Leader", "Owner", "Team",
    "Support", "Sales", "Operations", "Security", "Engineering", "Finance", "Legal",
    "Product", "Marketing", "Revenue", "Customer", "Success", "Account", "Executive",
    "Officer", "President", "Vice", "General", "Managing", "Senior", "Principal",
    "Staff", "Partner", "Founder", "Human", "Resources", "IT", "HR", "The",
}
NAME = r"[A-ZÀ-ÖØ-Þ](?=\w*[^\W\d_A-Z])[\w'’-]{1,20}"
PERSON = rf"(?:(?:Mr|Ms|Mrs|Dr)\.?\s+)?({NAME}\s+{NAME})\b"
PERSON_CUE = re.compile(
    r"(?i:\b(?:ask|contact|message|dm|pitch|ping|reach\s+out\s+to|talk\s+to|speak\s+(?:with|to)))\s+" + PERSON
    # These also open a line about a product ("Start with Help Desk migration"), so the name has to end the phrase.
    + r"|(?i:\b(?:email|call|start\s+with|open\s+with))\s+" + PERSON + r"(?=\s*(?:[,.;:(]|$)|\s+(?:and|or|who|first|at)\b)"
)

ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
SCALES = {"hundred": 100, "thousand": 1000, "million": 1_000_000, "billion": 1_000_000_000}
NUM_WORDS = set(ONES) | set(TENS) | set(SCALES)
STOPWORDS = {"a", "an", "and", "at", "by", "count", "for", "in", "last", "number", "of", "on", "or", "the", "to", "total"}
LABEL_SYNONYMS = {
    "staff": {"employees", "employee", "headcount"},
    "employees": {"staff", "employee", "headcount"},
    "agents": {"agent"},
    "roles": {"role", "jobs", "job", "positions", "position", "openings", "opening"},
}


def nums(text):
    return {t.replace(",", "").rstrip(".") for t in NUM.findall(text)}


def strip_dates_and_mults(text):
    return MULT.sub("", ISO_DATE.sub(r"\1", text))


def word_nums(text):
    """Extract spelled-out cardinal numbers as (value_str, phrase) pairs, skipping a lone 'one' or 'hundred'."""
    tokens = re.findall(r"[A-Za-z]+|[^A-Za-z\s]+", text)
    out, i = [], 0
    while i < len(tokens):
        w = tokens[i].lower()
        if w not in NUM_WORDS:
            i += 1
            continue
        start = i
        phrase = []
        while i < len(tokens):
            lw = tokens[i].lower()
            if lw in NUM_WORDS:
                phrase.append(lw)
                i += 1
            elif lw in ("-", "and") and i + 1 < len(tokens) and tokens[i + 1].lower() in NUM_WORDS:
                i += 1
            else:
                break
        if phrase == ["one"] or all(w in SCALES for w in phrase):  # "one of", "its first hundred days"
            continue
        total, cur = 0, 0
        for pw in phrase:
            if pw in ONES:
                cur += ONES[pw]
            elif pw in TENS:
                cur += TENS[pw]
            elif pw == "hundred":
                cur = (cur or 1) * 100
            elif pw in SCALES:
                total += (cur or 1) * SCALES[pw]
                cur = 0
        val = total + cur
        out.append((str(val), " ".join(tokens[start:i])))
    return out


MONTHS = "January February March April May June July August September October November December".split()


def drop_pack_dates(text, p):
    """Take "December 18" and "18 Dec" out of a brief when the pack has that date, so the 18 isn't read as a count."""
    for y, m, d in set(re.findall(r"\b(\d{4})-(\d\d)-(\d\d)\b", json.dumps(p.get("facts") or {}))):
        text = text.replace(f"{y}-{m}-{d}", y)
        if 1 <= int(m) <= 12:
            name = MONTHS[int(m) - 1]
            month, day = rf"(?:{name}|{name[:3]}\.?)", rf"{int(d)}(?:st|nd|rd|th)?"
            text = re.sub(rf"\b(?:{month} {day}|{day} {month})(?!\w)", " ", text, flags=re.I)
    return text


def pack_allowed_numbers(p):
    """Return (free_nums, unit_nums) allowed from a fact pack without leaking date month/day digits."""
    free = nums(p.get("company") or "")  # a name like Studio54
    unit_nums = {}  # num_str -> set of unit stems required nearby when num appears only in a label/phrase
    for k, v in (p.get("facts") or {}).items():
        sv = str(v).strip()
        if sv.lower() in ("no", "none", "unknown", ""):
            continue
        free |= nums(strip_dates_and_mults(sv))
        for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s+([A-Za-z]+)", strip_dates_and_mults(str(k))):
            n_str = m.group(1).replace(",", "").rstrip(".")
            unit = m.group(2).lower().rstrip("s")
            unit_nums.setdefault(n_str, set()).add(unit)
    for r in p.get("reasons_strongest_first") or []:
        sr = strip_dates_and_mults(str(r))
        # Numbers tied to a unit in a reason (e.g. "last 12 months") stay unit-scoped unless already free
        for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s+([A-Za-z]+)", sr):
            n_str = m.group(1).replace(",", "").rstrip(".")
            unit = m.group(2).lower().rstrip("s")
            if unit in ("month", "year", "day", "week"):
                unit_nums.setdefault(n_str, set()).add(unit)
        cleaned = re.sub(r"\b\d[\d,]*(?:\.\d+)?\s+(?:months?|years?|days?|weeks?)\b", "", sr, flags=re.I)
        free |= nums(cleaned)
    for ev in p.get("evidence") or []:
        free |= nums(strip_dates_and_mults(str(ev.get("quote", ""))))
        free |= nums(strip_dates_and_mults(str(ev.get("value", ""))))
    return free, unit_nums


def check_numbers_and_swaps(text, p):
    """Return list of error strings for unsupported numbers, spelled-out numbers, or swapped fact values."""
    errs = []
    free, unit_nums = pack_allowed_numbers(p)
    text = drop_pack_dates(text, p)

    # 1. Digit numbers in brief
    bad_digits = []
    for m in NUM.finditer(text):
        n_str = m.group(0).replace(",", "").rstrip(".")
        if n_str in free:
            continue
        if n_str in unit_nums:
            after = text[m.end():m.end() + 25].lower()
            if any(re.search(r"\b" + re.escape(u) + r"s?\b", after) for u in unit_nums[n_str]):
                continue
        bad_digits.append(n_str)
    if bad_digits:
        errs.append(f"numbers not in the pack: {', '.join(sorted(set(bad_digits)))}")

    # 2. Spelled-out number words
    bad_words = []
    for val, phrase in word_nums(text):
        last = phrase.split()[-1]
        if val not in free and not any(re.search(rf"\b{last}\W+{u}s?\b", text, re.I) for u in unit_nums.get(val, ())):
            bad_words.append(f"{phrase} ({val})")
    if bad_words:
        errs.append(f"spelled-out numbers not in the pack: {', '.join(bad_words)}")

    # 3. Swapped metric-value pairs across numeric facts
    num_facts = {}  # label -> (val_str, keyword_set)
    for k, v in (p.get("facts") or {}).items():
        sv = str(v).strip().replace(",", "")
        if re.fullmatch(r"\d+(?:\.\d+)?", sv):
            words = {w for w in re.findall(r"[a-z]+", str(k).lower()) if w not in STOPWORDS}
            expanded = set(words)
            for w in list(words):
                expanded |= LABEL_SYNONYMS.get(w, set())
            num_facts[k] = (sv, expanded)
    own = {}  # value -> every word that can name it
    for val, kw in num_facts.values():
        own.setdefault(val, set()).update(kw)
    for clause in re.split(r"[.;:]|,(?!\d)|\band\b|\bwith\b", text, flags=re.I):
        if re.search(r"\b(?:hir|recruit|add|seek|look|vacanc)", clause, re.I):  # "hiring 6 agents" is the open roles, not the agent count
            continue
        said = set(re.findall(r"[a-z]+", clause.lower()))
        for m in NUM.finditer(clause):
            n_str = m.group(0).replace(",", "").rstrip(".")
            before = re.search(r"([a-z]+) of $", clause[:m.start()].lower())
            after = re.match(r"(?: [a-z]+)*", clause[m.end():].lower()).group(0).split()
            for label, (val, kw) in num_facts.items():
                if n_str not in own or val == n_str or said & (own[n_str] - kw):
                    continue
                # Only a label right on the number counts: "85 staff", "85 open support roles", "a staff of 85".
                touching = {before.group(1)} if before else set()
                for w in after:
                    if w not in kw:
                        break
                    touching.add(w)
                if touching & (kw - own[n_str]):
                    errs.append(f"number {n_str} is given as '{label}' (pack has {label}={val})")
                    break
    return errs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True); ap.add_argument("--facts", required=True)
    ap.add_argument("--briefs", required=True); ap.add_argument("--apply")
    a = ap.parse_args()
    model = read_json(a.model, "brief")
    cfg, key = model["brief"], model.get("key", "domain")
    packs = {}
    try:
        for line in read_text(a.facts).split("\n"):
            if line.strip():
                p = json.loads(line)
                packs[p[key]] = p
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        sys.exit(f"error: {a.facts} is not a facts file written by brief_facts.py ({e})")
    if not packs:
        sys.exit(f"error: {a.facts} has no fact packs")
    briefs = {b.get(key): b for b in read(a.briefs)[0]}
    banned = [(re.compile(r"\b" + re.escape(w) + r"\b", re.I), w) for w in cfg.get("banned", [])]
    fails, seen = [], {}

    for k, p in packs.items():
        b = briefs.get(k)
        text = (b or {}).get("brief", "").strip()
        if not text:
            if not (b or {}).get("note", "").strip():
                fails.append(f"{k}: no brief and no note")
            continue
        words = len(text.split())
        if "\n" in text:
            fails.append(f"{k}: more than one paragraph")
        if not cfg["min_words"] <= words <= cfg["max_words"]:
            fails.append(f"{k}: {words} words (allowed {cfg['min_words']} to {cfg['max_words']})")
        for err in check_numbers_and_swaps(text, p):
            fails.append(f"{k}: {err}")
        for rx, w in banned:
            if rx.search(text):
                fails.append(f"{k}: banned wording '{w}'")
        if DASH.search(text):
            fails.append(f"{k}: dash used as punctuation")
        if LINK.search(text):
            fails.append(f"{k}: URL or email in the brief")
        # Names the pack itself uses for the company, its place or its tools. Not the evidence quotes: those can name a person.
        known = " ".join([p.get("company") or "", *map(str, (p.get("facts") or {}).values())]).lower()
        for pm in PERSON_CUE.finditer(text):
            cand = pm.group(1) or pm.group(2)
            if cand.lower() in known or any(w in ROLE_WORDS for w in cand.split()):
                continue
            fails.append(f"{k}: possible person name '{cand}' in the brief")
        if p["owner"] and p["owner"].lower() not in text.lower():
            fails.append(f"{k}: does not name the owner title '{p['owner']}'")
        body = re.sub(re.escape(p.get("company", "")), "", text, flags=re.I).strip().lower() if p.get("company") else text.lower()
        if body in seen:
            fails.append(f"{k}: same brief as {seen[body]}")
        seen[body] = k
    for k in briefs:
        if k not in packs:
            fails.append(f"{k}: brief for a row with no pack (out of scope)")

    for f in fails:
        print("FAIL", f)
    print(f"{len(packs)} packs, {sum(1 for k in packs if briefs.get(k, {}).get('brief', '').strip())} briefs, {len(fails)} failures")
    if fails:
        sys.exit(1)
    if a.apply:
        rows, cols = read(a.apply)
        shutil.copyfile(a.apply, a.apply + ".bak")
        for c in ("brief", "owner", "champion", "owner_basis"):
            if c not in cols: cols.append(c)
        for r in rows:
            p = packs.get(r[key])
            r["brief"] = briefs.get(r[key], {}).get("brief", "").strip() if p else ""
            r["owner"] = p["owner"] if p else ""
            r["champion"] = p["champion"] if p else ""
            r["owner_basis"] = p["owner_basis"] if p else ""
        write(a.apply, rows, cols)
        print(f"applied to {a.apply} (backup {a.apply}.bak)")


if __name__ == "__main__":
    main()
