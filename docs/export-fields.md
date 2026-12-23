# Deal Desk export templates

Save the raw CSV files under the paths below in a private packet. In a full checkout they are already in `templates/`. The blank files contain headers only. Keep IDs as text, use UTF-8 and ISO dates, and check units before mapping. Examples are fictional.

[Required control files](bring-your-data.md#input-map) · [Review a column mapping](agent-run.md#reuse-an-export-layout)

Supply these companion files from the same review scope where applicable. Check the reviewer controls in the input guide.

## approvals.csv

[Download blank CSV](../templates/approvals.csv) · [See populated example](../examples/approvals.csv)

| Header | Meaning | Example |
| --- | --- | --- |
| `id` | Stable identifier for the record in this table | `RM` |
| `job` | Work request shared by alternative options | `Renew` |
| `pool` | Resource bucket with shared capacity | `Mon` |
| `minor` | Contribution in integer US cents | `125000` |
| `capacity` | Slots available to this pool | `1` |
| `eligible` | Option eligibility flag, 1 or 0 | `1` |
| `prior` | Whether the option belongs to the prior plan, 1 or 0 | `1` |
| `locked` | Whether the commitment is locked, 1 or 0 | `0` |
| `terms` | Terms revision for the option | `Quote5` |
| `duty` | Obligation covered by the approval | `onboard` |
| `issuer` | Authority issuing the approval | `Desk` |
| `until` | First minute when approval no longer applies | `10` |
