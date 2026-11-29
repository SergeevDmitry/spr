# RFC 0003: Period statements, so a verifier can tell a record is missing

- **Status:** open for comment until 29 December 2026
- **Proposed by:** a representative of Luca
- **Opened:** 29 November 2026
- **Draft it targets:** draft 1
- **Type:** an addition: a new sealed object and two new package files. Nothing already sealed changes.

## What it changes

A company seals, for each accounting period, a statement of the records dated in it: how many there are, the Merkle root over them, and the totals by currency and direction, naming the statement of the period before by its hash. A package for a period carries its statement, and a checker MUST confirm that the records dated in the period are exactly the ones the statement counts.

## Why

A package manifest proves nothing in the package was changed. It cannot prove nothing was left out: a package that omits a payment is as consistent as one that holds it. For finance and audit, completeness is one of the assertions that has to be tested. Without a period statement, "these are all the records for October" is a claim. With one, a verifier can check it: a record left out, or one dated in October and sealed after October closed, changes the count or the root.

## The statement

`luca.period/0.1`, sealed with the company's key:

| Member | Meaning |
|---|---|
| `schema` | `luca.period/0.1` |
| `entity` | the company |
| `from`, `to` | the period's first and last days, `YYYY-MM-DD`, in the book's time zone |
| `time_zone` | the book's time zone |
| `closed_at` | when the statement was sealed, an ISO 8601 instant with its offset |
| `version`, `supersedes` | 1 and null for the first statement of a period; a restatement has the next version and the payload hash of the statement it replaces |
| `records` | `{ count, root }`: how many records (every version) have `settled_on` in the period, and the Merkle root over their payload hashes in order of record ID (the records root of section 4) |
| `totals` | for the current version of each payment in the period, by currency and direction: `{ currency, direction, amount_minor, payments }`, sorted by currency then direction |
| `previous` | `{ sha256, to }`: the payload hash of a statement of the period before, and its last day; null for the first period |
| `reason` | in a restatement, why it was restated |
| `producer` | what sealed it |

## The rules

| ID | Name | The rule | Example that breaks it |
|---|---|---|---|
| P1 | `period_sealed` | The statement is sealed with the company's key | A statement whose seal does not check |
| P2 | `period_fields` | The statement has its core fields, and the period ends on or after the day it starts | `from` 31 October, `to` 1 October |
| P3 | `period_records_complete` | The records dated in the period are exactly the ones the statement counts: the same number and the same Merkle root | A record left out; a record dated in October sealed after October closed; one record swapped for another |
| P4 | `period_totals` | The totals are the sum of the current version of each payment dated in the period | Totals one cent different from the records |
| P5 | `period_chain` | A statement names a statement of the period before by its payload hash | November names a different October |
| P6 | `period_contiguous` | Each period starts the day after the one before ends: no gap and no overlap | November ends 30 November; the next statement starts 5 December |

A statement may name any version of the statement before it, since a later restatement does not change what was closed.

## Restatements

A record dated in a closed period and sealed after it closed makes the statement out of date, and a whole-book check fails P3. That is intended: a change after close should be visible. The company seals a restated statement with a reason. It names the statement it replaces (`supersedes`) and keeps the same `previous`. The statements after it stay valid.

## The change to `SPEC.md`

- Section 8: two package files. `period.json` is `{ period, seal }`, the statement for the period the package covers. `periods.jsonl` holds the statements before it, one per line as `{ payload, seal }`.
- A new section 8.2, "Period statements", with the statement and the rules above. A checker MUST check the seal of every statement (P1). For `period.json` it MUST check P2 to P4 against the package's records. In an export of a whole book, it MUST check P2 to P4 for each statement in `periods.jsonl` that no other statement replaces. Where it holds more than one statement, it MUST check P5 and P6.

## What it does not prove

A company can still leave a payment out before it seals a statement. The statement makes later omissions detectable and gaps between periods visible. Until question 4 is decided, a statement also shows when a period was closed and by which key, but not that the key belonged to someone independent of the agent: any key that can seal a record can seal a statement, and a restatement, with a reason of its own choosing. It does not replace reconciling to the rail itself (a wallet's on-chain history, a processor's balance), which is how an auditor tests completeness against an outside source. The statement gives that reconciliation a fixed, sealed list to work from.

## Compatibility

Nothing already sealed changes. A package with `period.json` or `periods.jsonl` needs a checker from version 0.3.0; earlier checkers refuse those names, as they refuse any file they do not know.

The reference library, the SDKs and both checkers implement this RFC from version 0.3.0, ahead of the decision: `book.closePeriod(from, to, { reason })` and `book.exportPeriod(from, to, folder)` in JavaScript, and `close_period` and `export_period` in Python. The names are provisional until the RFC is decided.

## Test vectors

`packages/spr/vectors/proposed.json`, sections `period_cases` and `period_chains`: statements built from fixed records, each with the rule IDs a checker must report. They include a record left out, a record added after close, a swapped record, wrong totals, a period that ends before it starts, a broken chain, a gap, an overlap and a restatement.

## Security and privacy

A statement holds counts, hashes and totals, which reveal the size of a company's agent payments in each period to whoever holds the package. It holds no payee or purpose.

## Alternatives considered

- **A count in the package manifest.** It would describe one export, and not the period, and would not chain from one period to the next.
- **A running hash over every record ever sealed.** It proves order as well as completeness, but it does not match how finance closes and reports, by period, and one late record would change every later value.
- **Anchoring each statement in a public log or on a chain.** It would make a statement's time independent of the company. It can be added later as optional evidence on the statement, and is left out of this RFC.

## Questions for comment

1. Should a statement be required before a book's records for a period can be posted to the general ledger?
2. Should `totals` also be given by account?
3. Should a statement carry an independent timestamp (RFC 3161), as records can?
4. Who may close a period? An auditor who sees `closed_at` will ask whether the agent's own key could have set it. Options: a statement must be sealed by a key that sealed no record in the period; keys carry a role, and only a key marked for closing can seal a statement; or a statement carries a second signature, from finance. This is a governance call as much as a format one.

Comment on the pull request that adds this file, or write to hello@luca.network.

## Changes during comment

- 29 November 2026, after review: question 4, on who may close a period, and a sentence on what a statement shows about the closing key until it is decided.

## Decision

To be filled in by the editor, with reasons.
