<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.svg">
  <img src="docs/images/banner-light.svg" alt="GTM Engineering skills" width="100%">
</picture>

# GTM Engineering skills

Two skills for Claude Code that I built and ran for go-to-market work, cleaned up so anyone can use them.

- **[TAM builder](skills/tam-builder/)** turns a company's website into its TAM (total addressable market): a ranked list of the accounts it should sell to first, with the reason for every score.
- **[Organic outreach](skills/organic-outreach/)** learns how you write from your own LinkedIn messages and drafts new ones that sound like you. It never touches LinkedIn: you paste and send every message yourself.

In both, the agent reads and writes while small scripts do the counting, so you can check every number. Nothing is sent without a person.

## What comes out

[![Cordlark's homepage beside the account page made from it: 48 accounts drawn as cords on a telephone switchboard, each plugged in as high as its score](skills/tam-builder/docs/images/cordlark.png)](skills/tam-builder/sample/example/)

Cordlark is an invented phone company. Its website is on the left, and the account page the TAM builder made for it is on the right. Each cord is one account, plugged in as high as its score.

**How the score gets tested.** The kit scores the seller's listed customers and similar companies it doesn't list, then counts how often the customer scores higher. A coin flip gets 50%. On Cordlark's invented data the score gets 77%, and company size alone gets 63%. The test covers 45 of the 100 points: the rest are things a customer has already acted on. Invented companies say nothing about real accuracy; that takes a run on a real seller. [How to run the test](skills/tam-builder/references/ranked-sample.md#the-customer-test).

## Try it

```
cd skills/tam-builder/example
bash run_example.sh        # Python 3.8+, standard library only
open output/ranked.html    # macOS; on Linux run: xdg-open output/ranked.html & (or open in a browser)
```

To install a skill, copy its folder into your agent's skills directory. Each skill has a `SKILL.md`, the format Claude Code reads.

## Author
Built by Aaron Holmblad ([github.com/holmi3](https://github.com/holmi3)), GTM engineer. The methods were learned in Jared Waxman's GTM Engineer School and generalized from systems I built and ran during it.

## Credits
- The context layer template is inspired in part by the brainstarter skill from Jared Waxman's GTM Engineer School. The refresh loop, suppression rules and learning from outreach results are my additions.

## License
MIT. See [LICENSE](LICENSE).
