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
| `Connections.csv` | whether an invite was accepted | no, only matched and dropped |
| `Profile.csv` | your own name | no |

Other people's messages are read once to mark "replied" and are never stored. Their names go into `my-data/names_to_mask.txt` so scrub can mask them where you used them. Drafts LinkedIn saved but you never sent are skipped.

## Where to put it

Anywhere outside a git repo, or inside `my-data/`, which this skill's `.gitignore` already excludes. The zip holds your whole inbox: treat it like a password file. Delete the zip once the import has run if you don't need it.

## Limits worth knowing

- "Replied" means they wrote anything later in the conversation. A "no thanks" counts as a reply.
- `Invitations.csv` may only list recent or pending invites, so the accepted count can undercount older notes.
- Reply rates on fewer than about 10 messages are hints. The tally prints n next to every rate.
- Messages that started as email or in person are not in the export. Add them with the `text` import if you want them counted.
