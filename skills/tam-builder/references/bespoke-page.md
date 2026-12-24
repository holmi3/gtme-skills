# The page you show: one bar, a new design for every company

The page a client or prospect opens should look like their own team made it. So the quality carries over from page to page and the design never does. The kit in [`../page/`](../page/README.md) holds the working parts with no look at all, and you design the rest for each company from its live site.

## The bar

The first screen
- [ ] The headline is a finding from the data, with its number, and the number matches the list.
- [ ] One big picture where every account is a mark, drawn from this company's own world. Score and tier can be read in it.
- [ ] Tier counts and the event legend sit next to it, and both filter.
- [ ] It says who built it and "Not affiliated with <company>".

The controls
- [ ] The score has four or five points this company's sales leader would ask about, each named with its weight and backed by its own quote.
- [ ] The viewer can move the tier cut-offs and the points, and the list ranks again in front of them.
- [ ] Moved weights, filters and hover show in the picture too.
- [ ] No control appearing or changing makes the page jump.

The list
- [ ] Each row has the company's icon, the event, one plain line on why, and the score in parts. The part bars keep equal widths whatever the weights.
- [ ] An open row shows the short quote, a button to its source, why it matters to this seller, how the score was earned and how old the event is.
- [ ] A row with no public size, or not read enough yet, says so and has no score.
- [ ] The CSV matches the screen and carries the quote and the source link.

The craft
- [ ] It works at 1440, 1280, 768 and 390 px: no sideways scroll, nothing overlapping, no text under 13 px, enough contrast.
- [ ] Rows, open rows, menus, hover card, CSV box, method section and footer are all designed, not only the first screen.
- [ ] Plain words. No "ICP" (you were not told theirs), no names of people, no em dashes, and never "not a customer": say the status is unknown.

`page/build.py`, `page/tests.js` and `page/finish.js` check what a script can. The rest is for your eyes and a fresh reviewer's.

## Steps

1. **Study the live site before anything else.**
   ```
   node page/study_site.js https://<company> <folder>/study
   ```
   It opens the homepage in a real browser, takes screenshots on desktop and phone, and lists colors, fonts, letter spacing, corners, borders and buttons in `study.json`. Look at every screenshot. The numbers tell you what the site is made of; only the pictures tell you what it feels like. If the site turns the script away, open it in your own browser tool and save the screenshots by hand. Never design from memory or old notes: sites change.
2. **Write the five notes, before any code.** They go in `design.json` under `note`, a sentence each:
   - `palette`: their colors, and which one they save for the important thing
   - `type`: their fonts and the closest open ones
   - `signature`: the one detail that makes the site theirs, and how the page uses it
   - `picture`: what the big picture is, and why it fits this company. After step 5, add which version you kept and why
   - `finding`: the headline finding
3. **Get the data.** `page/from_sample.py` for a ranked sample, `page/from_tam.py` for a full scored list. Both write `data.json`; don't edit it by hand.
4. **Write the words.** `words.json` holds every sentence. Counts are written `{n:tag=leader}` and filled from the data, so the headline can't drift from the list. The words come from the company's market: their name for an account, their reason to call.
5. **Design the page.** Use the strongest model you have for this step: in our test the smaller ones did not reach the bar. Keep a finished example open next to you (`sample/example/`, `demos/`) to see how complete every part has to be, then draw your own. `screen.html` is the layout, `look.css` the look, `look.js` the picture and any row or card this design changes. Draw the picture twice, once toward a center and once outward, and keep the better one ([below](#try-it-both-ways-then-pick)). If the person asked for height or a line, draw that one instead ([two more options](#two-more-options-height-and-a-line)). Fetch open fonts with `page/get_fonts.py`.
6. **Build and test.**
   ```
   python3 page/build.py <folder> --out <folder>/page.html
   node page/tests.js <folder>/page.html
   node page/finish.js <folder>/page.html
   node page/shots.js <folder>/page.html <folder>/shots --beside <folder>/study/desktop-1.png
   ```
   `tests.js` checks that the page works and tells the truth about its data. `finish.js` finds what still looks like a draft: a small picture, cut-off names, half-empty cards, numbers off their rail.
7. **Look at it.** Open the screenshots at 1440, 1280, 768 and 390 px, then the open row, the hover card and the moved weights. Write down what a picky designer would say, fix it, look again. Expect three rounds.
8. **Get a fresh review.** Someone who did not build it gets three things side by side: this page, the company's homepage and your best earlier page. They answer two questions:
   - Is it as good as the best one?
   - Does it look like this company, and not like the earlier page?

   Either "no" sends it back. A second reviewer checks only the facts: every line on the page against the saved source pages, listing each claim the source does not make.

## Finding the big picture

It is the part people remember, so take it from what the company does or how its site draws things. Ask:
- What does the product look like when it is working? What moves, fills up, lights up or connects?
- What does a customer have on the desk, the wall or the truck?
- How does the site draw? Line art, photos, flat shapes, grids, light?
- In that scene, what is one account? What gets taller, brighter, closer or fuller when the score goes up?
- What would the groups be: streets, rows, shelves, lanes?

If the same picture would work for a company in another market, keep looking.

### Try it both ways, then pick
A scene still needs a rule for where the best accounts go. Draw two real versions on the real data, both in this company's world:
- **Toward a center, like a target.** The best accounts are the hits closest to the middle, and the tiers are the rings around it. Most people read this without a legend. The middle has the least room, so with many top accounts make the inner ring wider.
- **Outward.** Marks start from one place and the best accounts reach furthest. The top accounts get the most room, but the drawing has to make it plain that further is better.

Copy the design folder, change only the picture in the second `look.js`, build both and put them side by side:
```
python3 page/build.py <folder> --out <folder>/page.html
python3 page/build.py <folder>-2 --out <folder>-2/page.html
node page/shots.js <folder>/page.html <folder>/shots --beside <folder>-2/page.html
node page/shots.js <folder>-2/page.html <folder>-2/shots
```
`shots/beside.png` shows both first screens. Look at `first-390.png` in each folder too. Then choose by eye:
- Cover the list. In five seconds, which one tells you who to call first?
- Which one looks more like this company drew it?
- Which one still reads on a phone?

The pick is yours. If they are close, take the target: closer to the middle already means better. Another rule is fine when it beats both. If the second one wins, copy its `look.js` over the first. Then remove the `-2` folder, so only the version you kept is delivered.

### Two more options: height and a line
- **Height.** The best accounts stand tallest, like the buildings in Dispatchly's town.
- **A line.** The best accounts sit furthest along one scale.

If the person asks for one of these, draw that one and skip the two above. Otherwise add one as a third version when it suits this company's world, when the list is long (about 300 accounts), or when neither drawing above passes the five-second question. Build and compare it the same way, in a `-3` folder. If it wins, copy its `look.js` over the first before you remove the extra folders. The drawing still comes from this company's world: a plain bar chart fails like a plain bullseye does.

Why these two: in a small test, AI readers looked at plain gray dots placed by each rule and had to name the top five accounts and count the top tier.

| Where the best accounts go | Top five named, 53 accounts | Top tier counted right, 53 accounts | Top five named, 300 accounts | Top tier counted right, 300 accounts |
|---|---:|---:|---:|---:|
| Tallest | 100% | 10 of 10 | 100% | 10 of 10 |
| Furthest along a line | 100% | 10 of 10 | 90% | 9 of 10 |
| Closest to a center | 100% | 10 of 10 | 98% | 1 of 10 |
| Furthest outward | 100% | 2 of 10 | 88% | 0 of 10 |

Read it as a hint. Each cell is 10 readings by AI, not people. The height and line pictures had a numbered score scale and the two round ones did not, so the scale may explain part of the gap. The outward phone picture of 300 accounts also cut off its top mark. Most misses toward a center were off by one. On the real page the tier counts are printed next to the picture, so a miscount costs less there.

### Pictures already taken

| Seller (invented) | What it sells | The picture | One account |
|---|---|---|---|
| [Cordlark](../sample/example/) | cloud phones and contact centers | a telephone switchboard | a cord, plugged in higher for a higher score |
| [Dispatchly](../demos/dispatchly/) | scheduling for home-services crews | a small town | a building on its trade's street, taller for a higher score |
| [Tracewick](../demos/tracewick/) | pipeline monitoring for data teams | a circuit board | a copper trace that ends in a pad |

These three are taken. Using one again for another company is a fail, even with new colors.

## What never carries over
The backdrop, the picture, the palette, the fonts, the shape of buttons and rows, the first-screen layout and the sentences. Only the engine does.

## Traps
- A page that is "the last one in other colors". Put both side by side before you call it done.
- A copy of the homepage. This is a tool: take the colors, type, corners and drawing style, and leave the marketing sections.
- A pretty picture that says nothing. Cover the list: can you still tell which accounts to call?
- A headline that describes the page ("Your top accounts") when it could state a finding.
- A first screen with care in it and a default-looking list below.
- Text laid over the picture. The contrast check skips it, so check it by eye.
- A plain bullseye with dots on it. The target is a rule for placing accounts; the drawing still comes from this company's world.
- A picture that crowds on a phone. Give it its own layout there.

## Limits
- Never lift a paid font, an image or an illustration from their site. Pick the closest open font and draw everything yourself.
- No logo, unless the company asks for one and provides it.
- Say who built it and that it is not affiliated. It should feel like theirs and never pass as theirs.
- It suits up to a few hundred accounts. With 1,800, dragging a divider lags, so use the working page (`scripts/render_page.py`) for a list that long.
- It is for that company. Share it with them in private, and use an invented seller for anything public.
