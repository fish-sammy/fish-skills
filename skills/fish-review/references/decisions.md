# Review decisions

Use this reference when deciding whether an observation deserves a finding, a clarification, or an optional style suggestion. Examples are invented illustrations, not historical code or quotations.

**Evidence labels:** **Repeated** means attributable reasoning appears in more than one sampled PR; **Direct** means explicit reasoning in a narrower case. Neither label measures prevalence or predicts what Fish would choose today. Correctness safeguards remain requirements even when historical evidence is narrow.

## 1. Ask what the return value proves

**Repeated:** Fish challenges branches that treat unlike outcomes as interchangeable: a known unsuccessful operation versus an inability to determine the outcome, a returned `false` versus an exception, or temporarily absent state versus completed work.

- **Inspect:** the result contract, every producer of that result, and the caller's decision—not just the error message.
- **Counterexample:** a stock check returns `false` for a confirmed shortage. A database timeout is not another confirmed shortage. Mapping both to `false` can make the caller reject an order for a reason it never established.
- **Finding:** “A timeout reaches this branch and becomes a confirmed shortage. Preserve the storage error so the caller does not report an unverified business outcome.”
- **Boundary:** an API may deliberately expose a coarse result. Require that contract before asking for a new error hierarchy; a documented lossy boundary is not automatically a defect.

## 2. Establish which component owns the decision

**Repeated:** Fish distinguishes domain errors from API-specific presentation and checks whether infrastructure operations receive their required context.

- **Inspect:** domain policy, transport error conversion, transaction lifetime, and the code that acquires and releases resources.
- **Counterexample:** a transport-independent service returns a domain rejection. Its HTTP adapter converts that rejection to the established status; a second adapter can map it differently. Moving HTTP status construction into the service removes that reuse.
- **Clarification:** “Does this service have non-HTTP callers? If so, keep the domain result here and translate it in the adapter.”
- **Boundary:** a deliberately transport-specific handler need not acquire a new abstraction. Centralized business policy does not remove authorization or validation at independent trust boundaries.

## 3. Verify the library's actual contract

**Repeated:** Fish follows seemingly ordinary calls into repository and schema behavior: predicate shape, transaction attachment, numeric acceptance, and match cardinality.

- **Inspect:** the invoked method signature and implementation, the schema or index, and the caller's exact argument shape.
- **Counterexample:** `remove({ accountId })` looks filtered, but the verified implementation reads only `options.where`; without it, the implementation removes every row.
- **Finding:** “This call supplies no `where` option. The repository therefore removes all rows. Pass `{ where: { accountId } }` using the supported options shape.”
- **Boundary:** this is not a claim about every ORM. Without the method's behavior, ask for context instead of reporting certain data loss. A multi-row query is valid when the operation intentionally acts on a set.

## 4. Keep execution failure and final state separate

**Direct:** detailed asynchronous review reasoning treats first-task failure, producer completion, and recoverable final state as separate obligations.

- **Inspect:** what cancellation actually signals, which tasks must finish, how errors are combined or preserved, and who persists the latest state.
- **Counterexample:** a worker fails after updating progress. Returning its error immediately discards progress; returning only progress conceals failure. The caller needs both according to the shutdown contract.
- **Finding:** “The failure path loses the latest progress before persistence. Retain the execution error while returning or persisting the final state.”
- **Boundary:** cancellation alone is not a join. A nonblocking channel read proving that no value exists now does not prove the producer has terminated. A stateless task does not need an invented persistence layer.

## 5. Challenge the domain classification before polishing the syntax

**Direct:** a detailed status review questions retrying a conclusively failed operation as though its outcome were still unknown. It also favors putting a meaningful status predicate on the enum.

- **Inspect:** all named states and transitions, including unsuccessful terminal outcomes.
- **Counterexample:** `Pending`, `Succeeded`, and `Rejected` are not three levels of success. If only pending work may run, `status != Succeeded` incorrectly re-runs rejected work.
- **Clarification:** “Is rejection terminal, or can this operation legitimately be retried after inputs change?”
- **Boundary:** report a retry defect only after establishing that contract. If retries are valid, preserve them. A named predicate should explain domain meaning, not merely conceal an arbitrary comparison.

## 6. Separate a proven bug from a personal preference

**Repeated:** Fish explicitly accepts small duplication when it makes initialization clearer, accepts an alternative conversion interface, and keeps a bug fix consistent while deferring a wider refactor.

- **Inspect:** whether the requested change alters behavior or only expression shape.
- **Optional suggestion:** “A named predicate would make this domain rule easier to recognize. The current form is equivalent; this need not block the fix.”
- **No finding:** two simple repeated assignments that keep distinct branches obvious, a valid loop instead of a pipeline, or an equally idiomatic conversion interface.
- **Boundary:** duplicated authorization or state-transition logic can drift and cause a real defect. Establish that risk from the actual change rather than treating every duplication as defective.

## Report with the certainty the evidence supports

For a proven defect, identify the location, reachable trigger, observable consequence, and smallest sufficient correction. Use a question when the contract is unresolved. Label equivalent-shape preferences optional. Severity follows impact, not how strongly a historical preference was expressed.

The illustrative review wording above is newly written. Historical questions are not proof that the suspected defect existed, and multiple comments on one PR are not independent recurrence.
