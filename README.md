<h1><picture>
  <source media="(max-width: 600px)" srcset="docs/cover-small.svg">
  <img src="docs/cover.svg" width="1200" alt="Deal Desk · See what a new promise would displace before you approve it.">
</picture></h1>

**Plan scarce specialist capacity before promising a date.** Compare the contribution of conflicting commitments, identify the smallest release and check how long a seller can wait for an answer. The solver accepts up to six jobs, three alternatives per job and four one-unit pools in USD.

[Verify the complete offer with a separate reference](docs/combined.md#verify-a-specific-offer) · [Use your own quote](docs/export-fields.md)

```sh
python -I -B -S agent.py combined example --strict
```

The example puts **$790** at stake. A reply can take up to **two minutes** before the fallback closes. If the quote and response policy disagree, the review stops.

**Try with a coding agent**

> Run the strict example. Show what the new promise would displace, the cost of keeping both commitments and when the fallback expires. Keep approval with the decision owner.

[**Run with your exports**](docs/combined.md) · [Wait or Act](wait-or-act/README.md) · [CSV templates](docs/export-fields.md) · [Agent starter](docs/starter.md)

## What the approvals cost together

In the fictional schedule, either promise alone costs nothing. Keeping both costs $790 in contribution. The renewal occupies Monday and the expansion takes Tuesday. The new buyer needs one of those two slots.

<picture>
  <source media="(max-width: 640px)" srcset="docs/decision-small.svg">
  <img src="docs/decision.svg" width="940" alt="Keep either approval for $3,025. Keeping both brings contribution down to $2,235. Fictional example.">
</picture>

[Open Review.html locally to compare three decisions](Review.html) · [Inspect the numbers](docs/result.json)

[Race two offers offline](docs/concurrent-offers.md) with `python -I -B -S concurrent_offers.py`. See why a revision can fit the schedule and still reveal a private booking.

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

## What does keeping both promises cost?

Fictional replay with one change to the input.

| Quote clock | Minute 7 | Minute 10 |
| --- | --- | --- |
| Flexible contribution | $3,025 | Unavailable |
| Cost of both commitments | $790 | Unavailable |
| Review | [REVIEW](docs/example-decision.json) | [HOLD](docs/changed-decision.json) |

Keeping both commitments leaves $2,235 at minute 7. Once the approval expires, refresh the terms before quoting a cost.

[Reproduce the change](docs/bring-your-data.md) · [Copy an agent prompt](docs/starter.md) · [See the terms route](https://github.com/ai-gtm-co/revenue-skills/blob/main/docs/routes.md#terms)

## Review the cost of competing commitments

**Bring these records.** An approvals export with decision windows and contribution on the same quote clock. [Field map](docs/bring-your-data.md#input-map) · [Next review](https://github.com/MotiveGraph/approval-graph)

From this checkout, use Python 3.12 and Node.js 22.18 or newer. Create `../packets` once in a private folder outside Git. The first command creates a fictional packet. [Preflight](docs/agent-run.md#check-the-packet-before-review) checks the inputs. The last command checks that the same files reached the decision.

~~~sh
python -I -B -S agent.py init ../packets/deal-desk
python -I -B -S agent.py preflight ../packets/deal-desk --save ../deal-desk-ready.json
python -I -B -S agent.py run ../packets/deal-desk --at 7 --expect ../deal-desk-ready.json --save ../deal-desk-decision.json
~~~

**Expected result · `REVIEW`.** The fixed commitments cost $790 against the flexible plan. Compare the alternatives before giving up a commitment. A business hold exits with code 3. The sample uses quote minute `7`. For a real run, replace both clock arguments with the current quote minute.

For a real review, build a separate packet from one authorized export set. Replace every sample file together and use fresh output names. The required paths inside `deal-desk/` are `approvals.csv`.

<details>
<summary>Open this review in Revenue desk</summary>

Use the matching [Revenue Skills installation](https://github.com/ai-gtm-co/revenue-skills/blob/main/docs/team.md) alongside this checkout. Start here, then switch into the sibling directory.

~~~sh
cd ../revenue-skills
python -I -B -S gtm.py workspace ../packets --out ../deal-desk-cut
python -I -B -S gtm.py run-all ../deal-desk-cut --exports ../packets --only deal-desk --deal-at 7 --out ../deal-desk-checks
python -I -B -S gtm.py dashboard ../deal-desk-cut --run ../deal-desk-checks --out ../deal-desk-desk.html
~~~

Open the local HTML file and select **Reviews** for the finding, next step and reviewer. Keep `deal-desk-checks/run.json` with the source cut. For a terms review, add the approval register and run `connect.py` with the terms route.

</details>

## Use your own data

Use Node.js 22.18 in the project root. Start in a private workspace with a new sibling folder. The first command creates sample files. The second reads that folder locally.

~~~sh
node handoff.mjs --init ../deal-desk-input
node handoff.mjs --folder ../deal-desk-input --at 7
~~~

Keep the original export read-only. Follow the [input map](docs/bring-your-data.md#input-map) to replace the sample files together for one authorized review. Run only the `--folder` command again. Replace `--at 7` with the current minute on your quote clock. Keep the inputs and results outside Git.

**Read the result.** Compare `flexible` with `both_fixed`. Their difference is `cost_of_commitments`. Use `minimum_releases` to size the negotiation. Open the detailed calculation to see the options.

[Operator guide](docs/operator-guide.md) · [Decision schema](docs/decision.schema.json) · [Save the decision privately](docs/bring-your-data.md#save-the-decision-privately)

## Review a folder

The folder command uses fictional inputs for this run. Keeping both commitments costs $790 against the flexible plan.

~~~sh
node handoff.mjs --example
~~~

Expect `REVIEW` and exit 0. Show the owner the opportunity cost once. Compare each alternative and its displaced work before changing terms.

[Set up your own folder](docs/bring-your-data.md) · [Expected summary](docs/example-decision.json) · [Change one condition](docs/changed-decision.json) · [Command reference](workflow.json)

## Try the deal desk

From the project root, use Node.js 22.18 to run the fictional case locally.

~~~sh
node try-case.mjs
~~~

The [exercise](try-case.mjs) checks the expected decision, a failure and its repair. Exit 0 means the checks passed. Add `--json` for the underlying figures.

## Change one assumption

Set `locked` to `1` on the `RM` row in a copy outside the checkout. Run the same command with that path. Only `XT` can move. A locked placement is fixed outside the remaining optimization, so compare the change within each run. Never compare the two runs' flexible totals directly.

Change `--now` to `10`. The quote expired at that tick. Expect `HOLD`, exit 3 and no joint price. Request a fresh quote from its issuer before recalculating. The first exercise tests a new fictional quote at tick 10.

## Adapt the calculation

[Map a quote table or call the JavaScript functions](docs/desk.md). Keep the same currency, cost basis and clock. Include all options that compete for a shared slot. The bounded solver handles up to six jobs, three choices each and four single-unit pools. It never approves an exception or books a resource.

[Challenge a capacity shortfall](docs/operator-guide.md#what-if-monday-is-unavailable) · [Price a commitment](src/approval-cost.mjs) · [Inspect the solver](src/retention.mjs) · [Check the alternatives](test/retention.test.mjs)

## In the next review

For every exception, compare the contribution after all active commitments with the flexible baseline. Track concessions with no current quote separately.

[Compare both results and prepare the owner’s decision note](docs/decision-note.md)

If a release depends on a buyer’s answer, check the [reply window](docs/combined.md) against the same quote.

## Scope and feedback

Version 0.4.0. All worked records are fictional. The existing [Apache 2.0 license](LICENSE) covers the Deal Desk material. The [Wait or Act module](wait-or-act/RIGHTS.md) uses MIT. Open [Handbook.html](Handbook.html) locally to search the guides. On GitHub, HTML links display source code. Keep operational records outside the checkout. [Safe use and reporting](SECURITY.md) · [Reproduce a discrepancy](CONTRIBUTING.md)

[Files also available in Revenue Skills](docs/shared-materials.md) · [Type and illustration notices](docs/design/README.md)
