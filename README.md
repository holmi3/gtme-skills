<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.svg">
  <img src="docs/images/banner-light.svg" alt="GTM Engineering skills" width="100%">
</picture>

# GTM Engineering skills

Two skills for Claude Code that I built and ran for go-to-market work, cleaned up so anyone can use them.

- **[TAM builder](skills/tam-builder/)** turns a company's website into a ranked list of the accounts it should sell to first, with the reason for every score.
- **[Organic outreach](skills/organic-outreach/)** learns how you write from your own LinkedIn messages and drafts new ones that sound like you. It never touches LinkedIn: you paste and send every message yourself.

In both, the agent reads and writes while small scripts do the counting, so you can check every number. Nothing is sent without a person.

## What comes out

[![Cordlark's homepage beside the account page made from it: 48 accounts drawn as cords on a telephone switchboard, each plugged in as high as its score](skills/tam-builder/docs/images/cordlark.png)](skills/tam-builder/sample/example/)

Cordlark is an invented phone company. Its website is on the left, and the account page the TAM builder made for it is on the right. Each cord is one account, plugged in as high as its score.

**Does the score find real buyers?** The kit has a test for that. It scores companies the seller names as customers next to companies from the same industries that it doesn't name, then counts how often the customer comes out higher. A coin flip would get 50%. The Cordlark example gets 77%, and company size alone gets 63%. All of those companies are invented, so this shows how the test works, not how accurate the scores are. [How the test works](skills/tam-builder/references/ranked-sample.md#the-customer-test).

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
