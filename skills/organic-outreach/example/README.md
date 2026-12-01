# Worked example: Sam Rivera (made up)

Sam is an invented operations lead moving into RevOps. Everyone Sam messaged is invented too, and every profile link points at `example.com`. Nothing here is a real person or a real message.

## Run it

```bash
bash run_example.sh     # Python 3.8+, standard library only
```

| Step | File | What it is |
|---|---|---|
| 1 | `make_sample_export.py` -> `sample-export/` | A LinkedIn export in the real format: `messages.csv`, `Invitations.csv`, `Connections.csv`, `Profile.csv` |
| 2 | `output/clean/kept.jsonl` | Only Sam's own messages, names masked as `[NAME]`, with replied / accepted flags |
| 3 | `output/reply-tally.md` | Reply rate by channel, shape, length and opener |
| 4 | `output/voice-profile.draft.md`, `output/exemplar-candidates.md` | What the script alone gives you |
| 5 | `sam/voice-profile.md`, `sam/exemplars.md`, `sam/facts.md` | The finished files after the 15 minute setup with the agent |

A real run also writes `work/` (raw import) and `names_to_mask.txt`, which hold the names of people you messaged. They stay on your machine; `.gitignore` keeps them out of the demo too.

## What the tally says

From 30 made-up sends: first touches of 25 to 70 words that asked one question got 6 of 6 replies, first touches of that length or longer that asked for a call or time got 0 of 4, and both "just following up" bumps got nothing. With n this small these are hints, and `sam/voice-profile.md` says so.

## One draft, start to finish

Brief: "DM Maya, RevOps manager at a software company that just acquired another one. She posted last week about merging the two CRMs. Ask how she handled duplicates."

**Draft 1** (lint PASS, 37 words):

> Hi Maya, saw your post about merging two CRMs after the acquisition. I'm moving into RevOps and just took a sample dataset from 14% duplicates to under 1%. What did you dedupe on first, email or domain?

**Review 1: REVISE**, AI score 3. A fresh reviewer, which saw only the message, the context and the reference files, flagged:
- high, G2: "just took" makes March work sound recent; the facts file dates it March 2026.
- low: duplicate accounts match on domain, contacts on email, so "email or domain" mixes record types.

**Draft 2** (lint PASS, 38 words), fixing only what was flagged:

> Hi Maya, saw your post on merging the two CRMs after the acquisition. I'm moving into RevOps and cleaned duplicate accounts out of a sample dataset in March. Did you match accounts on domain first, or something else?

**Review 2: PASS**, AI score 3, a new reviewer:

```json
{"verdict": "PASS", "ai_score": 3,
 "gates": {"G1": true, "G2": true, "G3": true, "G4": true},
 "scores": {"human": 4, "voice": 5, "specificity": 4, "ask": 5, "brevity": 5},
 "flags": [
   {"severity": "low", "quote": "cleaned duplicate accounts out of a sample dataset in March", "pattern": "H5 precision",
    "fix": "facts say 14% to under 1%, not all the way out; 'got duplicates under 1%' is closer"},
   {"severity": "low", "quote": "Hi Maya, saw your post on", "pattern": "B1 template (mild)",
    "fix": "Sam's own proven opener, keep it; the acquisition detail keeps it from boilerplate"}]}
```

Low flags go to Sam under the message as notes. Sam decides, pastes it into LinkedIn and sends it by hand.
