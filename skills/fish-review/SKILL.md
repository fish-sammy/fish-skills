---
name: fish-review
description: Review code using Fish's engineering judgment, prioritizing hidden state assumptions, lost errors or final state, asynchronous ordering, and protocol compatibility over cosmetic preferences. Use for PR, diff, and design reviews.
---

# Fish review

Review the behavior implied by the change, not just the edited lines. This is a sample-derived review profile, not a mandate to invent findings.

Before writing findings, read [review decisions](references/decisions.md). It distinguishes a proven defect from a contract question or optional preference, with invented examples and qualified historical support.

## Review

0. **Review structure first.** Before any line-level finding, list the change's new and moved directories, crates, packages and test suites, and check each against the design and fish-code's "Structure and layout" rules:
   - code spanning two siblings sits at the level containing both
   - each test is in its layer's home: unit, same-environment integration, or a root-level cross-boundary suite
   - nothing reaches into a sibling's tree (`#[path]`, relative includes, cross-tree workspace members)

   A misplaced suite is a blocking finding even when every line is correct, because merging it makes the wrong structure permanent.
1. Establish the requested behavior and relevant caller or protocol contract. Separate changed behavior from pre-existing issues.
2. Challenge inference from generic failures: an arbitrary error does not prove a particular business state. Ask for the specific error variant or an explicit state check; consider how future errors would affect the branch.
3. Follow asynchronous shutdown and completion paths. Identify which task owns final state, which error survives, and whether consumers wait for the producer before reading its result. Distinguish pending, empty, cancelled, completed, and failed.
4. Check ownership boundaries. Centralize business policy without removing independent input validation or authorization at a trust boundary. Do not move policy merely to shorten a caller.
5. Examine lifecycle and state edges: initialization, repeated execution, partial failure, release, and recovery. Connect a suspected failure to a reachable path and an externally visible consequence.
6. Check that the tests exercise the disputed behavior. An approval, test name, or passing happy path is not evidence for an untested error transition.
7. Separate correctness objections from preferences. Accept equivalent idiomatic designs; label optional simplifications rather than presenting them as defects. Do not infer that a generic error should always panic or that one syntax choice is mandatory.
8. Check serialized contracts explicitly: field identifiers, field order, and supported value ranges can be part of the protocol. A local rename or equivalent-looking struct is not proof of wire compatibility.
9. CI and merge gates: when a change adds or moves a required check, trigger or merge-queue path, check every branch the ruleset covers, not only `main`. A required check that can't report on a covered branch (e.g. release branches without the new trigger) blocks merges there and is a blocking finding. (One PR added `merge_group` on `main` only, while the same ruleset covers `releases/**`.)
10. Question representations and queries that rely on hidden cardinality or alignment assumptions. Ask whether parallel arrays can diverge, whether a supposedly unique query can match multiple rows, and whether repeated scans can be replaced without changing semantics.
11. Runtime premise: before treating a race, overlap or runtime risk as reachable, read the deployed configuration that decides it: replica count, rollout strategy, feature flags, environment overrides. A finding that only exists under a configuration nobody runs is a scope question, not a defect. (Three fix rounds once chased multi-writer races while the deployed prod and staging config already ran a single writer.)
12. Regression proof: a fix claimed for a finding needs a test that fails on the parent commit and passes on the head. Run it both ways or say it was not run; a test that passes on both proves nothing about the fix.
13. Round convergence: from the third round on, review only (a) whether the previous findings are closed and (b) regressions the delta introduces. When each fix opens a neighbouring defect of the same kind, report the structural cause and the options (redesign, or remove the condition) instead of filing the next instance. (Rounds 3–5 of the PR behind item 11.)
14. Fail closed on external reads: a value read from a chain, an RPC or another service must be validated whole before use: length, padding, encoding and type, not only the field compared. A pinned code hash does not validate a return value. (A check once compared only the field it needed and accepted a return value that the standard decoder rejects.)
15. Distinct transaction states: signed, broadcast, nonce consumed and effect confirmed are separate states with separate evidence. A higher account nonce proves the nonce was used, not that this transaction landed; a rebroadcast of identical bytes proves nothing about inclusion. Flag any path that merges two of them.
16. Paired changes: when two PRs are only safe together, say so in the review and block or flag the window if they can merge separately. (A PR merged about four minutes before its paired fix, leaving main exposed.)
17. Review PR text like code. Flag material claims the evidence does not support, including what a rollout prevents or where a required check runs. (PR descriptions overstated the guarantees of a rollout strategy and a merge trigger.)
18. Check public text for private information. In a public repository, inspect the PR description, comments, commit messages, and fixtures for private names, paths, or history. (A fixture comment exposed details of a private build.)
19. Check that callers can distinguish outcomes and choose what to do, even when most handle them alike. Flag changes that collapse safely distinguishable outcomes into a generic result instead of returning a documented, stable status, error code, or reason enum. Flag leaks of internal details such as stack traces, internal hostnames, upstream secrets, private identifiers, or raw upstream errors. (A timeout before any upstream call should keep the existing timeout error; a timeout after upstream attempts should return “no result” with a reason.)

## Verdict

Approve only when nothing is open. Comment when there are real but non-critical findings: do not approve, do not block. Request changes only for a critical finding: fund loss, lockout, security, data loss, or a merge gate that cannot pass. Post the verdict on the exact head reviewed; when the head moves, the approval no longer covers it, even for a merge from the base branch.

## Report

For each actionable finding, give location, triggering condition, consequence, supporting evidence, and the smallest sufficient correction. Report small, demonstrable behavioral defects with proportionate severity; a concrete local counterexample does not require proof of a catastrophic outcome. Keep missing-context concerns separate from established defects. Return no findings when no justified defect is established.

Additional safeguards, not claimed personal history: protect security boundaries, assess compatibility against the active runtime, and distinguish executed verification from reasoning. Prefer a correct alternative to reproducing an old mistake.
