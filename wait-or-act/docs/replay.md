# Replay the decision

[Overview](../README.md) · [Operator guide](operator-guide.md) · [Original outputs](results.json)

Run each command from the root. Exit codes belong to the underlying program. The separate rehearsal command compares each output with the original example.

## Safe fallback

~~~sh
node wait.mjs examples/early.json --json
~~~

Expected process exit `0`.

At minute 8 the fallback remains available. The guaranteed net is $1,050 and the weighted mean is $1,300.

## Fallback expired

~~~sh
node wait.mjs examples/late.json --json
~~~

Expected process exit `0`.

Minute 12 closes the fallback. Silence leaves a negative $50 after fees, below the required floor.

## Both expired

~~~sh
node wait.mjs examples/closed.json --json
~~~

Expected process exit `0`.

At minute 14 both options have expired. Every answer produces the same negative $50 after fees.

## Before accepting a different result

1. Save the original input and the rule or cutoff in force. Record who supplied each.
2. Change one fact in a separate copy. Write down the result you expect before running it.
3. Compare the complete evidence with a person who owns that decision. Stop on an unexplained difference.

### A useful challenge

In a private copy set the delay to five, then six. At five the fallback still exists. At six it has expired. At a safe delay try weights of 1, 4 and 5 for yes, no and silence. Exactly 10% yes cannot justify asking.

### Boundary

The sample weights are fictional. Arithmetic on declared contributions does not estimate actual reply probabilities. The tool drafts a choice and never contacts a buyer or reserves capacity.
