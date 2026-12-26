# Wait or Act

[Deal Desk](../README.md) · [Operator guide](docs/operator-guide.md) · [Response policy](docs/bring-your-data.md) · [Agent starter](docs/starter.md)

A buyer needs time to answer. Find the last whole minute the seller can wait without losing the fallback or breaking the contribution floor. Silence is its own outcome.

From the Deal Desk root, run `python -I -B -S agent.py wait-or-act example` for the independent timing decision. Run `python -I -B -S agent.py combined example` to bind it to current deal terms.

## Run the original commands

From this directory with Node.js 22.18 or newer, run the early and late scenarios.

```sh
node wait.mjs examples/early.json --json
node wait.mjs examples/late.json --json
```

A two-minute wait risks $50. At six minutes the fallback has expired and the worst loss is $1,150. [Inspect the calculation](src/wait-review.mjs) or [compare the receipts](docs/results.json).

## Rights and history

This module uses the [MIT license](LICENSE). See the [scope](RIGHTS.md). See [shared materials](docs/shared-materials.md) for specific files with separate permissions. The [original repository](https://github.com/MotiveGraph/wait-or-act) preserves the release history.
