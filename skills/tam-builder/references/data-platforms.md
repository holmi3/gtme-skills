# Data platforms: ask first, fall back for free

The skill runs on public pages alone. If the owner already pays for a data platform, it can make stages 2 and 3 faster and fuller. Ask before stage 0, once, one platform per line, and build only on the ones they say yes to.

## The question
Ask it like this and wait for an answer on every line:

```
Which of these do you have an account for, connected to this agent (MCP, API key or an export you can drop in)?
Answer y or n for each. Anything you say n to gets a free fallback.

  Clay       y / n
  Sumble     y / n
  Apollo     y / n
  Exa        y / n
  Apify      y / n
  A CRM (HubSpot, Salesforce or other), read-only export   y / n
  Anything else you want used? (name it)
```

Write the answers to `<client>-context/research/platforms.md` (stage 0 creates the folder when it copies the template), one line per platform: `y` or `n`, how it is connected (MCP, API, export file), and any spend limit the owner gives. A `y` with no working connection is treated as `n` and noted in `QUESTIONS.md`. Test the connection with one small call before relying on it.

## What each one is used for, and the fallback

| Platform | If yes, use it for | If no, do this instead |
|---|---|---|
| **Clay** | Stage 2: company search by industry, size and country. Stage 3: filling firmographic columns (headcount, industry, HQ) and enrichment columns the model reads. | Firmographics from the company's own about and careers pages (`fetch_pages.py --preset account`); leave a value `unknown` when no page says it. |
| **Sumble** | Stage 2: job-post and technology searches per segment. Stage 3: tools in use, open roles and team sizes by function. | Read careers pages and public job boards with `fetch_pages.py`, and count only roles the saved page shows. |
| **Apollo** | Stage 2: firmographic company search, and lookalikes if your plan has them. Company fields only. | Same as Clay's fallback. |
| **Exa** | Stage 2 lookalikes ("companies like these five"). Stage 3: finding the right public page for a timing signal (funding, a new leader, a launch) before it is read. | The agent's ordinary web search, then `fetch_pages.py` or a browser tool with `--import-text`. |
| **Apify** | Stage 3: reading pages a plain fetch cannot, such as sites drawn by JavaScript, or public job boards whose terms allow automated reads. Same robots.txt and pause rules, a few pages per company. | A browser tool for the few pages that need it, registered with `--import-text`. |
| **CRM export** | Stage 2 suppression: current customers, open deals and partners, by domain. | Ask the owner for a plain list of customer domains; until then, mark the suppression check as not done in the stage 2 log. |

Other sources the owner names (a funding database, a technology lookup, an intent feed) follow the same rules. Add a row to `platforms.md` saying what it is used for and what the fallback is.

## Rules that hold either way
- **Spend is approved per run.** A `y` means the account exists, not that spending is approved. Before any paid call at scale: run 10 rows, show the cost and the output, then ask. Record what each run cost in its research file.
- **Every value keeps its source.** A platform value carries `[source: <platform>, <query or column>, pulled YYYY-MM-DD]` in `evidence.csv` or the list's notes, and still has to fit the model's closed lists. A platform value that disagrees with a saved page is a conflict for a person, not an overwrite.
- **Counts mean what the platform says they mean.** A count of job posts or mentions is not a headcount. Keep a `count_type` column (see `universe.md`).
- **Accounts, never people.** Even when a platform returns contacts, this skill keeps company fields only. Finding contacts is a later, separate step.
- **No logins and no scraping behind one.** Use a platform through its own API, MCP or export, at a normal pace. Never drive its website with a script.
- **A `n` never blocks the build.** Every stage has a free path. A missing platform shows up as more `unknown` cells and more research-band rows, which is the honest result.
