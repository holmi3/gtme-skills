# Turning the import into a voice

The script does the counting. The agent and the user do the reading. Plan on about 15 minutes together.

## 1. Read the tally first
Open `my-data/reply-tally.md`. Say back to the user, in two or three sentences, what it shows: which channel and shape got replies, whether long first touches did worse, whether follow-ups ever worked. Give n with every rate. With fewer than 10 sends in a group, call it a hint.

## 2. Voice profile
Copy `templates/voice-profile.md` to `my-data/voice-profile.md`. Fill each section from `voice-profile.draft.md` and the exemplar candidates:
- **How I open**: quote two or three real openers, from replied messages first.
- **Rhythm**: turn the numbers into words ("about 11 words a sentence, short ones mixed in, contractions most of the time").
- **Words I use / never use**: plain words they repeat; words that are not them.
- **How I ask**: their usual ask per channel, quoted.
- **Sign-off**: exactly what they write, or "none on LinkedIn".
- **Habits to keep out**: what the no-reply column has that the replied column does not (long intros, "I hope this finds you well", three skills in a row, a call ask on the first touch).
Show it to the user. Their corrections win over the numbers.

## 3. Exemplars
Copy `templates/exemplars.md`. Pick 5 to 10 messages from `exemplar-candidates.md`, replied first, a spread of channels. For each: the message, names masked, then one line on why it likely worked. If an exemplar breaks a hard rule (a dash, a colon), fix it and say what changed. Also keep one or two that got no reply as "what not to do", marked as such.

## 4. Facts
Copy `templates/facts.md`. Ask the user, do not infer: current role or situation, two or three things they built or did with a number they can stand behind, tools they really use, where they are, what they want. Every line is a claim the drafts may use, so every line must be true and current. Anything not here, the drafter asks about.

## 5. Rules
Walk through `skills/copy-review/references/hard-rules.md`. Ask: any topic you never raise? Any phrase you never use about your work? That becomes H6. Ask whether the channel lengths in `skills/copy-review/references/channels.md` match what won in the tally, and change both that file and `CHANNELS` in `lint.py` if not.

## 6. Check it works
Draft one message the user actually needs this week, run it through review, and ask: "would you send this as is?" Every edit they make is a voice note. Add it to the profile ("changed 'I would be grateful for' to 'Could you'"). These edits are the fastest training there is.

## Redo
Export again every month or two and rerun `voice_corpus.py all`. The learning loop compares the new tally with the old one.
