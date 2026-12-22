<h1><picture>
  <source media="(max-width: 600px)" srcset="docs/cover-small.svg">
  <img src="docs/cover.svg" width="1200" alt="Offer Design · Two promises reduce available contribution by $790. Find which commitment to revisit. Fictional example.">
</picture></h1>

[**Start here**](#try-the-deal-desk) &nbsp; · &nbsp; [Compare two decisions](docs/decision-note.md) &nbsp; · &nbsp; [Use your data](docs/bring-your-data.md) &nbsp; · &nbsp; [Operator guide](docs/operator-guide.md) &nbsp; · &nbsp; [Quote format](docs/desk.md) &nbsp; · &nbsp; [Offline walkthrough](Review.html)

**Two approvals cost $0 apiece in isolation and $790 together.** Renewal wants Monday, Expansion wants Tuesday and Inbound can take either day. Find the smallest change that protects the best feasible contribution before making another promise.

## Try the deal desk

Extract the whole ZIP or clone the repository. From its root, run the example with Node.js 22. No packages, keys or account needed.

~~~sh
node try-case.mjs
~~~

The [exercise](try-case.mjs) checks the expected decision, a failure and its repair. Exit 0 means the checks passed. Add `--json` for the underlying figures.

## What the approvals cost together

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="Keep either approval for $3,025. Keeping both brings contribution down to $2,235. Fictional example.">
</picture>

*Fictional data.* [Open Review.html locally to compare three decisions](Review.html) · [Inspect the numbers](docs/result.json)

Run the calculation directly on [six quote rows](examples/approvals.csv).

```sh
node approval.mjs --quotes examples/approvals.csv --now 7
```

| What stays fixed | Monday | Tuesday | Friday | Contribution |
| --- | --- | --- | --- | ---: |
| Renewal on Monday | Renewal | Inbound | Expansion | $3,025 |
| Expansion on Tuesday | Inbound | Expansion | Renewal | $3,025 |
| Both | Renewal | Expansion | Empty | $2,235 |

Inbound contributes $890. Moving either existing job to Friday costs $100. The resulting $790 is the value of flexibility **under these quotes**. The model cannot price goodwill, unlisted promises or a delivery failure.

## Change one assumption

Set `locked` to `1` on the `RM` row in a copy outside the checkout. Run the same command with that path. Only `XT` can move. A locked placement is fixed outside the remaining optimization, so compare the change within each run. Never compare the two runs' flexible totals directly.

Change `--now` to `10`. The quote expired at that tick. Expect `HOLD`, exit 3 and no joint price. Request a fresh quote from its issuer before recalculating. The first exercise tests a new fictional quote at tick 10.

## Adapt the calculation

[Map a quote table or call the JavaScript functions](docs/desk.md). Keep the same currency, cost basis and clock. Include all options that compete for a shared slot. The bounded solver handles up to six jobs, three choices each and four single-unit pools. It never approves an exception or books a resource.

[Challenge a capacity shortfall](docs/operator-guide.md#what-if-monday-is-unavailable) · [Price a commitment](src/approval-cost.mjs) · [Inspect the solver](src/retention.mjs) · [Check the alternatives](test/retention.test.mjs)

## Review a folder

Keeping both commitments costs $790 against the flexible plan. This is the fictional input for the folder command.

~~~sh
node handoff.mjs --example
~~~

Expect `REVIEW` and exit 0. Show the owner the opportunity cost once. Compare each alternative and its displaced work before changing terms.

[Set up your own folder](docs/bring-your-data.md) · [Expected summary](docs/example-decision.json) · [Change one condition](docs/changed-decision.json) · [Command reference](workflow.json)

## In the next review

For every exception, compare the contribution after all active commitments with the flexible baseline. Track concessions with no current quote separately.

[Compare both results and prepare the owner’s decision note](docs/decision-note.md)

## Scope and feedback

Version 0.3.0. All worked records are fictional. The [Apache 2.0 license](LICENSE) accompanies this edition. Open [Handbook.html](Handbook.html) locally to search the guides. On GitHub, HTML links display source code. Keep operational records outside the checkout. [Safe use and reporting](SECURITY.md) · [Reproduce a discrepancy](CONTRIBUTING.md)

[Files also available in Revenue Skills](docs/shared-materials.md) · [Type and illustration notices](docs/design/README.md)
