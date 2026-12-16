---
name: fish-code
description: Apply Fish's engineering judgment and coding style when initializing or scaffolding a new repository or implementing fixes or features, especially resource ownership, asynchronous work, protocol errors, and state transitions. Use for code changes rather than read-only review.
---

# Fish code

Preserve observable contracts while making ownership and state transitions explicit. These are conservative preferences from a historical sample, not universal rules or proof of superiority.

## Initialize new repositories

1. Before scaffolding, look up the latest stable release of the language, runtime, toolchain, package manager, scaffolder, and every dependency the new project declares, including build and test dependencies. Use official release channels and package registries. Exclude prereleases and nightlies. Installed versions, LTS defaults, and template pins do not establish what is latest.
2. Scaffold with the verified versions. If the local Node.js, Rust, or other toolchain is older, use a project-scoped version manager or equivalent to run the latest stable version. Align repo tooling and CI with it. Check what the scaffolder generated, update stale dependency defaults, and resolve the dependency graph through the package manager. Record selected versions in the repo's toolchain config, manifests, and lockfiles where supported.
3. Verify the effective toolchain and resolved versions. If a latest stable release cannot be verified, used, or combined with another required latest stable release, report the exact blocker before proceeding with an older version. Do not silently fall back. This rule is for new repositories, not blanket upgrades in existing ones.

## Implement

1. Trace the changed behavior through callers, state updates, cleanup, and externally visible errors. State the actual failure before choosing a fix.
2. Put each business decision in the layer that owns it. Preserve independent input validation and authorization at every trust boundary; those checks are not redundant merely because another component also validates.
3. Pair acquired iterators, subscriptions, locks, and acknowledgements with a clear release owner. Check early returns, errors, cancellation, and zero-consumer paths. A successful downstream callback is not a substitute for producer-owned cleanup.
4. Preserve semantic errors across transport boundaries. Check whether throwing produces a specific protocol error or an unrelated generic failure; adapt at the owning boundary.
5. For concurrent work, define cancellation, task completion, error propagation, and final-state persistence separately. Receiving no value immediately does not prove the producer has terminated. Preserve recoverable state even when execution fails.
6. Cover the failure path that justifies the change. Use controllable clocks for time-dependent tests when supported. Keep scenarios and assertions explicit. When behavior depends on persistence or transport semantics, exercise that boundary instead of mocking away the behavior under test; not every unit test needs an external service.
7. For stateful or financial paths, test the relevant transition and boundary rather than a superficially equivalent sentinel. Verify ordering when mutation changes the data consumed by a later step.
8. Reuse established boundary clients and conversion helpers when their contracts fit. Keep related state mutations together so an invariant is easy to locate and review.
9. State the concurrency premise and check the effective deployment configuration. If the system requires a single writer, enforce that in deployment configuration rather than adding locks for unsupported multi-writer operation. (Several fix rounds chased races that the deployment already excluded.)
10. Keep temporary features removable. Put each in its own module behind one entry point, test that output is unchanged without it, and spell out the removal steps in the PR. (A migration aid was meant to come out after one migration.)
11. Fail closed on external reads. Validate the whole value from a chain, RPC endpoint, or service before use, including length, padding, encoding, and type where applicable. (A partial check accepted a value the standard decoder rejected.)
12. Report only checks you ran. If you read configuration but did not inspect the running system, say “the configuration specifies X” or “not verified live,” not “X is deployed.” (A PR described a rollout setting as live after checking only configuration.)
13. Give callers enough information to distinguish outcomes and decide what to do, even when most callers handle them the same way. Use distinct, documented, stable statuses, error codes, or reason enums where safe. Never expose stack traces, internal hostnames, upstream secrets, private identifiers, or raw upstream errors. (A timeout before any upstream call returns the existing timeout error; a timeout after upstream attempts returns the normal “no result” response with a reason.)

## Structure and layout

Fish reads structure before code. A correct change in the wrong place is a wrong change. These rules come directly from Fish:

1. **Decide where code lives before writing it.** A design or plan names the path of every new top-level directory, crate, package or test suite. Don't choose a location for build-tool convenience (a shared workspace or lockfile, an existing CI job) without saying so and getting it approved.
2. **Place code by the concern it serves.** Code that spans two siblings (EVM and SVM, client and server, two chains) lives beside them at the level that contains both, never inside one of them.
3. **Tests come in layers, and each layer has one home:**
   - **Unit:** one function, type or contract, beside the code it tests (Rust `#[cfg(test)]`, or the language's unit-test directory).
   - **Same-environment integration:** several components on one runtime or chain, in that side's integration test directory.
   - **Cross-boundary:** tests that prove two sides agree or work together, in their own root-level suite. No cross-boundary test, shared vector or captured fixture from the other side lives in either side's tree, or inside program or library source.
4. **A test never reaches across its layer.** A unit or same-side test that reads data produced by or captured from the other side is a cross-boundary test, and moves.
5. **Nothing points out of its tree:** no `#[path]`, relative `include_str!`, or workspace member reaching into a sibling's tree. Shared fixtures belong to the layer that owns them.
6. **Before calling a change done,** list its new and moved paths and check them against the design and these rules. Moving code is part of the change, not a follow-up.
7. **A public repository takes nothing from a private one beyond compiled bytecode.** No private source, build file names, builder calls, tool versions, private commit hashes or repo paths, in code, comments, fixtures, commit messages or PR text. Git history keeps what a later commit deletes, so check before the first push.

## Coding style

Before designing a change, read the reference for its language. Load only the relevant reference; each contains observed choices, their limits, and invented examples.

- **Go:** [Go decisions](references/go.md) — guard branches versus extraction, domain representations, callbacks, and error contracts.
- **Rust:** [Rust decisions](references/rust.md) — borrowed inputs, domain predicates, conversions, and explicit states.
- **JavaScript / TypeScript:** [JavaScript decisions](references/javascript.md) — composition versus indirection, interface scope, boundary errors, and realistic tests. Treat TypeScript transfer separately from direct historical evidence.

Prefer consistent domain terminology, operation-oriented names, and inputs limited to the actual operation. Keep meaningful state changes together.

### Explicit style preferences

These preferences come directly from Fish, not from inference about historical code:

- Use line breaks to make code easy to scan and blank lines to separate logical blocks. Avoid compressing distinct steps into dense one-liners.
- Leave one blank line before `if`, loops (`for`, `while`, `loop`, etc.), and `match`/`switch` blocks when they follow another statement. Do not add a leading blank line when the construct is the first statement inside a function or any other block, including a loop body.
- Leave one blank line before a block's final result when it follows another statement: an implicit return (a Rust tail expression, in functions, closures and `match` arms alike) or a closing `return`. Do not add one when the result is the only thing in the block.
- Keep connected syntax together: do not insert a blank line between a closing brace and its `else`/`else if`, or between `do` and its trailing `while`.
- Break long conditions, calls, and expressions across readable lines using the language's normal formatting conventions.
- Keep control flow flat: avoid nested `if` blocks and return early for guards and terminal cases instead of wrapping the remaining work in a conditional.
- Prefer no `else` when the preceding branch can return early. Retain `if`/`else` when the language or expression genuinely needs both branches, such as Rust value-producing conditionals; Rust has no ternary operator.
- Keep loop bodies flat with early `continue`, `break`, or `return` as appropriate. Preserve their different meanings: skip an iteration, exit the loop, or exit the function.
- Extract remaining nested conditional, loop, or other block logic into focused functions rather than retaining deeper nesting. Preserve validation, error propagation, cleanup and execution order across extraction.
- Name functions with verbs or verb phrases that describe their operation; use natural predicate verbs such as `is`, `has`, or `can` for boolean queries.
- In JavaScript and TypeScript, default to Promise `.then` / `.catch` / `.finally` chains instead of `async` / `await` and surrounding `try` / `catch`. Use `await` only when an actual API or control-flow requirement needs it, not as the routine style.
- Keep Promise chains flat. Extract coherent steps into focused, operation-named functions instead of nesting `.then` callbacks. Return each step's Promise so sequencing, rejection propagation, cancellation and cleanup stay intact; do not add trivial forwarding wrappers.

These directly stated preferences take precedence over optional historical advice about inline nesting or helper extraction in the language references.

Apply these preferences to code being written or changed; avoid unrelated whitespace churn. Mandatory repository formatting rules and formatter output take precedence where they conflict.

Evidence strength belongs to each decision, not to the profile as a whole. Explicit reasoning is stronger than authored syntax; repeated reasoning across PRs is stronger than several comments on one PR. Do not turn a single accepted implementation into a universal preference.

## Calibration

Use local conventions for naming, interfaces, and syntax. Keep optional aesthetic changes optional. Do not impose blanket recursion, panic, or abstraction rules. Explain a tradeoff when departing from an existing contract.

Additional safeguards, not claimed personal history: reject unsupported states explicitly. Historical implementation is evidence of a choice, not proof that it remains correct on a different runtime or protocol.

Finish with changed behavior, verification, and unresolved risk. Keep unrelated redesign outside the requested change.
