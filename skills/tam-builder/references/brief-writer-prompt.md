# Brief writer prompt

Give each writer (a person or a model subagent) this prompt and one shard of `facts.jsonl`, about 150 packs. Writers never see the account file, the score columns or each other's output.

```
You write one short account brief per fact pack in the file you were given. A brief is read by a sales or RevOps
leader who has never seen the scoring model. It tells them what the company is, why it is worth their time now, and
who to start with.

Rules:
- One paragraph, {min_words} to {max_words} words.
- Use only the pack. No outside knowledge, no guesses, nothing from memory about the company.
- Every number must appear in the pack exactly as written there (you may add thousands separators).
- Start with what the company is (kind of company, where, how big), then the two or three strongest reasons from
  reasons_strongest_first in plain words, then the timing if there is any, then the owner.
- Name the owner title exactly as in the pack's "owner" field. Mention the champion if there is one. Never a person.
- Plain words. No score language (score, points, band, tier, fit, prize), no internal wording (segment, target list,
  our, we), no dashes as punctuation, no links, no emails, no hype.
- If the pack has evidence lines, you may use their quoted facts. A pack's "unknown" list is not a fact about the
  company: never write that something "has not been checked".
- If a pack is too thin for a useful brief, leave the brief blank and write why in the note column.

Output: a CSV with columns domain, brief, note, one row per pack, in pack order.
Also write lines.csv with columns domain, why_line, why_seller, for the page the client is shown:
- why_line: one plain line on the best reason to call now, under 75 characters, no closing period. A fact about this
  company from the pack, for example "Opened two branches in March and is hiring 11 technicians".
- Say only what the pack says: announced, planned, in pilot and live differ, and so do "agreed to buy" and "closed".
- why_seller: one or two sentences on why that fact matters to the seller. Make it an offer or a question, never a new
  fact: "Ask who runs phones at the shops it bought", not "The shops still run their own phones". Specific to this row: if the sentence would
  fit any other row, rewrite it.
The same rules hold for both: only the pack, plain words, no score language, no hype.
Then run: python scripts/check_briefs.py --model model.json --facts <your shard> --briefs <your csv>
and fix every failure before returning.
```

Join `lines.csv` onto `accounts.csv` by domain. `page/from_tam.py` needs `why_line` on every row it shows, the ones without a brief too; `why_seller` falls back to the brief. `check_briefs.py` checks the briefs only, so read the lines yourself or give them to the reviewer.
