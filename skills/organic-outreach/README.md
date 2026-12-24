<div align="center">

[![License: MIT](https://img.shields.io/badge/license-MIT-0f766e.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B%2C%20standard%20library-1d3b53.svg)](#quick-start)
[![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-d97706.svg)](SKILL.md)
[![No LinkedIn automation](https://img.shields.io/badge/LinkedIn%20automation-none-0f766e.svg)](#safe-for-your-linkedin-account)

**Easier outreach drafts that sound like you, not like AI. It learns your voice and what gets you replies from your own LinkedIn messages.**

</div>

Most AI outreach reads like AI outreach: "I hope this finds you well", three skills in a row, a call ask from a stranger. People can tell, and they don't reply. This skill writes the way you already write when it works, because it learns from the messages you sent and which ones got answers.

It's a skill for Claude Code (or any agent that reads `SKILL.md`). The agent writes the drafts. Small Python scripts do the counting and the rule checks, so you can see where every number came from.

## You train it first

Out of the box it only knows the basics of a good short message. It starts sounding like you after one short setup:

1. **Export your LinkedIn data** (messages, invitations, connections, profile) from LinkedIn's own settings page. [How](references/linkedin-export.md). Takes a few clicks and usually arrives by email within minutes.
2. **Run the import.** One command keeps only the messages you wrote, masks the emails, phone numbers, links and names it recognizes, and counts your reply rate by channel, message shape, length and opener.
3. **Finish your voice profile with the agent,** about 15 minutes: how you open, how long your sentences run, how you ask, your sign-off, and a facts file that is the only source of claims about you. [How](references/voice-setup.md).

No export? Paste 15 to 30 messages you sent instead. Drafts stay more generic until it has real messages to learn from, and they keep improving every time you correct one.

## Safe for your LinkedIn account

**Nothing here touches LinkedIn.** No browser bots, no scraping, no auto-connect, no auto-send, no scheduled messages. LinkedIn restricts and bans accounts for automated activity, and this skill is built so there is nothing for it to flag: you download your own data through LinkedIn's normal "Get a copy of your data" page, and you copy, paste and send every message yourself. The skill will not suggest automation tools either.

## What you get

- **Drafts in your voice.** Built from your own openers, sentence length, contractions and sign-off, with your best messages as examples to match in rhythm, never copied.
- **What actually wins, from your data.** A reply tally like "who I am plus one question: 9 of 11 replied; a call ask in the first DM: 0 of 4" (from the made-up example). Drafts lean toward what worked for you.
- **A second reader on every draft.** The [copy review](skills/copy-review/) subskill sees only the final text, scores how AI it sounds (1 to 10), checks the hard rules, the facts and the ask, and returns PASS or REVISE with the exact words to fix.
- **No made-up facts.** Every claim about you comes from your `facts.md`. Anything missing, the agent asks.
- **Sequence aware.** It reads what you already sent, so a follow-up never repeats the first ask or re-pitches. [Steps](references/sequence.md).
- **A learning loop.** The [outreach learning loop](skills/outreach-learning-loop/) subskill compares each new export with the last one and proposes rule changes you approve.
- **What stays on your computer.** The import script runs locally and uploads nothing. It writes to `my-data/`, a folder that keeps itself out of git, and it never stores other people's messages. The agent then reads the masked copy of yours, so that text goes to the AI model you use. Messages you paste into the chat go there unmasked. Masking can miss a name, so [check it yourself first](references/linkedin-export.md#check-the-masked-copy-first).

## Quick start

**1. See it on made-up data** (Python 3.8+, standard library only, no keys):

```bash
git clone https://github.com/holmi3/gtme-skills   # skip if you already cloned gtme-skills
cd gtme-skills/skills/organic-outreach/example
bash run_example.sh
```

That writes a sample LinkedIn export for an invented person, imports it, and builds `output/reply-tally.md`, `output/voice-profile.draft.md` and `output/exemplar-candidates.md`. [`example/README.md`](example/README.md) shows the finished voice files and one draft with its review.

**2. Install the skill** (from the `gtme-skills/` repo root; if you are still in `example/`, run `cd ../../..` first):

```bash
mkdir -p ~/.claude/skills
cp -r skills/organic-outreach ~/.claude/skills/
```

**3. Train it on your own messages.** In Claude Code:

```text
Set up organic outreach with my LinkedIn export at ~/Downloads/Basic_LinkedInDataExport.zip
```

**4. Draft.**

```text
Draft a LinkedIn DM to Maya, RevOps manager at Acme. She posted last week about merging two CRMs after an acquisition. I want to ask how she handled duplicates.
```

You get the message ready to paste, the review block under it, and any questions (a missing fact, a weak hook) below that. Then you send it yourself.

## How it fits together

```
your LinkedIn export (you download it)
   |  scripts/voice_corpus.py: your text only, names masked
   v
my-data/  reply-tally.md  voice-profile.md  exemplars.md  facts.md
   |
   v
draft (SKILL.md) -> lint -> copy review (fresh reader) -> you paste and send
   ^                                                         |
   |  outreach learning loop: new export, compare tallies,   |
   +---- you approve each rule change <----------------------+
```

## Files

```
organic-outreach/
  SKILL.md                 drafting: setup, write, rewrite, score
  references/              linkedin-export, voice-setup, sequence
  templates/               blank voice-profile, facts, exemplars
  scripts/voice_corpus.py  import, scrub, stats, tally, draft profile
  skills/
    copy-review/           reviewer prompt, hard rules, AI tells, channels, lint
    outreach-learning-loop/
  example/                 made-up export and the finished voice files
```

## License
MIT. See [LICENSE](LICENSE).
