# Export your LinkedIn data

You download your own archive through LinkedIn's settings, the same way anyone can. Nothing here logs in for you or reads LinkedIn pages, so there is nothing that looks like automation on your account.

## Request it

1. On LinkedIn, open **Me** (your photo) > **Settings & Privacy** > **Data privacy** > **Get a copy of your data**.
2. Pick **Want something in particular?** and tick at least:
   - **Messages** (your DMs and InMails, the most important file)
   - **Invitations** (connection requests you sent, with their notes)
   - **Connections** (used only to tell which invites were accepted)
   - **Profile** (used only to know which sender is you)
3. Click **Request archive** and confirm your password.
4. LinkedIn emails you when it is ready. A small archive like this one usually takes minutes; the full archive can take about a day. Download the zip from the link in the email. Menu names move around now and then; if one is missing, search LinkedIn Help for "download your account data".

## What the import reads

| File | Used for | Kept? |
|---|---|---|
| `messages.csv` | your sent messages, and whether the other person wrote back later in the same conversation | your text only, names masked |
| `Invitations.csv` | the notes on invites you sent | your note text only |
| `Connections.csv` | whether an invite was accepted, and the names of connections you mention | no, only matched and dropped, except the names you mention, which are masked |
| `Profile.csv` | your own name | no |

Other people's messages are read once to mark "replied" and are never stored. Their names, and any connection you name in full ("Dana Cole said to ask you"), go into `my-data/names_to_mask.txt` so scrub can mask them where you used them. Drafts LinkedIn saved but you never sent are skipped.

## Where to put it

Anywhere outside a git repo. The import writes to `my-data/`, which keeps itself out of git from then on. The zip holds your whole inbox: treat it like a password file. Delete the zip once the import has run if you don't need it.

## Limits worth knowing

- "Replied" means they wrote anything later in the conversation. A "no thanks" counts as a reply.
- `Invitations.csv` may only list recent or pending invites, so the accepted count can undercount older notes.
- Reply rates on fewer than about 10 messages are hints. The tally prints n next to every rate.
- Messages that started as email or in person are not in the export. Add them with the `text` import if you want them counted.

## Check the masked copy first

The agent reads the masked copy, so what it holds goes to the AI model you use. To look before the agent does, run the import yourself from the skill's folder:

```bash
python3 scripts/voice_corpus.py all ~/Downloads/Basic_LinkedInDataExport.zip --data my-data
```

Then skim `my-data/clean/kept.jsonl`. Masking misses people you mention who aren't in your export, connections you never messaged and mention by first name only, names typed in lower case, two-letter names like Bo, phone numbers outside the US written without a `+`, and links without `https://` or `www.`. Messages you pasted come with no list of names, so there it masks only the people a message greets. To mask one more name, add it on its own line to `my-data/names_to_mask.txt`, then run `scrub`, `stats`, `tally` and `draft` again with the same `--data my-data`. When you ask the agent to draft, tell it where that `my-data` folder is.
