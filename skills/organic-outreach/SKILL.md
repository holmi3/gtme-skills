---
name: organic-outreach
description: Draft short outreach in the user's own voice, learned from their own sent LinkedIn messages, with zero AI tells. Use to set up a voice from a LinkedIn data export, to write, rewrite or score a connection note, DM, InMail, cold email, follow-up, thank-you or info-interview ask, and when anyone says "make this sound like me", "de-AI this", "humanize this" or "what outreach of mine actually gets replies". Drafts only; it never sends and never automates LinkedIn.
license: MIT
---

# Organic outreach

Easier drafts in your own voice. The skill learns how you write, and which of your messages got replies, from your own LinkedIn data export. Then it drafts from that, and a second reader checks every draft before you see it.

It has to be trained a little first. Out of the box it only knows generic good manners for short outreach. Its drafts start sounding like you once it has your sent messages (Setup below, about 15 minutes) and get better as the learning loop adds what got replies.

**It never touches LinkedIn.** No browser automation, no scraping, no auto-send, no scheduled posting. LinkedIn bans accounts for automated activity. You download your own data through LinkedIn's normal settings page, and you paste and send every message yourself.

## Layout

| Path | What |
|---|---|
| `references/linkedin-export.md` | How to request and download your LinkedIn data, and which files matter |
| `references/voice-setup.md` | How the agent turns the import into your voice profile, facts and exemplars |
| `references/sequence.md` | Which step of a sequence a message is, and what each step may say |
| `templates/` | Blank `voice-profile.md`, `facts.md`, `exemplars.md` to copy into your data folder |
| `scripts/voice_corpus.py` | Imports the export, keeps only your own text, masks names, counts reply rates |
| `skills/copy-review/` | The second reader: hard rules, AI tells, channel limits, lint, reviewer prompt |
| `skills/outreach-learning-loop/` | Turns new results into rule changes you approve |
| `example/` | A made-up export for "Sam Rivera" and what the import makes from it |

Your own data lives in a folder of your choosing, `my-data/` by default (git-ignored). It holds your real messages. Never commit it or put it in a public place.

## Setup (once, then again every month or two)

1. **Export.** Walk the user through `references/linkedin-export.md`. They request the archive in LinkedIn settings and download the zip themselves. Do not log in for them, open LinkedIn in an automated browser, or fetch anything from LinkedIn.
2. **Import.** `python3 scripts/voice_corpus.py all <path to the zip> --data my-data`. This writes:
   - `my-data/clean/kept.jsonl`: only messages the user wrote, names, emails, phone numbers and links masked
   - `my-data/reply-tally.md`: reply rate by channel, by message shape and length, by opener
   - `my-data/voice-profile.draft.md`: the numbers (length, rhythm, contractions, questions) with blank sections
   - `my-data/exemplar-candidates.md`: their first touches, replied first
   If the user has sent emails or other messages they want included, save them as plain text with a blank line between messages and run `voice_corpus.py text <file> --channel cold-email --data my-data`, then `scrub`, `stats`, `tally`, `draft`.
3. **Finish the profile with the user** (`references/voice-setup.md`). Copy `templates/*.md` into `my-data/`, fill `voice-profile.md` from the draft and the candidates, pick 5 to 10 exemplars, and write `facts.md` by asking. Show the user each file and let them correct it. They own every line.
4. **Set the rules.** Read `skills/copy-review/references/hard-rules.md` with the user. Add their own never-do rules (H6 is left for that). Keep `skills/copy-review/scripts/lint.py` in step with any number they change.

If the user skips the export, they can paste 15 to 30 messages they sent instead (`text` import). Say plainly that drafts will sound generic until there are real messages to learn from.

## Every draft

1. Read `my-data/voice-profile.md`, `my-data/exemplars.md`, `my-data/facts.md`, `my-data/reply-tally.md`, `references/sequence.md`, and from `skills/copy-review/references/` the hard rules, channels and slop patterns. If a learning loop is set up, run its drafting preflight first.
2. Work out the **mode**: WRITE (a brief, no draft), REWRITE (a draft is given), or SCORE (check only).
3. Work out the **step** from what was already sent in the thread (`references/sequence.md`), then the **channel**. Never repeat an ask the thread already makes.
4. Collect the **recipient context** (role, company, one real hook) and the **goal** in one sentence. No real hook means ask for one. A fake or generic hook is worse than no message. For a note about an open role, the role is the hook.
5. Any fact about the user that the message needs and `facts.md` does not hold: stop and ask. Never fill the gap.

### WRITE
1. Open with the single most specific true thing about the recipient. No warm-up.
2. At most one fact about the user that connects to it. Not a résumé.
3. One clear, small ask. Prefer the shapes that won in `reply-tally.md` over anything generic.
4. Write it the way the user would say it out loud, using their openers, sentence length, contractions and sign-off from `voice-profile.md`. Imitate the rhythm of the exemplars; never copy one.
5. Cut every sentence that can go.
6. Lint: `python3 skills/copy-review/scripts/lint.py --channel <channel> <file or ->`. Fix every FAIL.
7. Review (below).

### REWRITE
Keep the user's intent, facts, ask and any of their own phrasing that already passes. Do not "upgrade" plain words. Strip hard-rule breaks and AI tells. Restructure only if it follows the AI template (compliment, pivot to self, three benefits, ask). Lint, then review.

### SCORE
Lint and review exactly as below, then report. Do not rewrite unless asked.

## Review (always, by a separate reader)

Hand the final text to `skills/copy-review/` with the voice files from `my-data/`. The reviewer sees only the message, the channel, what was already sent, the recipient context and the reference files. Never pass it your drafts, reasoning or the brief's wording. PASS goes to the user. REVISE: fix only what it flags and review again with a fresh reviewer, two revisions at most, then hand over the best version with the open flags.

## What the user sees
1. The message, ready to paste, and nothing else inside it. For email, `Subject: ...` on its own line above the body.
2. The review block: PASS or REVISE, the AI score (1 to 10), the five scores, any flags.
3. Questions or concerns, if any: a missing fact, a weak hook, a time to check. Never inside the message.

## Never
- Send, schedule or queue a message, or automate anything on LinkedIn (no browser bots, scrapers, auto-connect or auto-message tools). Suggest none of them.
- Invent or round up a fact, metric, title, date, tool or mutual connection.
- Claim superiority ("what sets me apart", "unlike most candidates").
- Put a contacted person's name, message or profile link in a repo, a pull request or anything public. Names stay in the user's private data folder.
- Repeat an ask the thread already makes, or re-pitch in a follow-up.
