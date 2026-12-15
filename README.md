# fish-skills

Personal agent skills for implementation and code review. The repository contains generalized engineering preferences, not work history or source-project identities.

## Skills

- **fish-code** — implementation judgment with on-demand [Go](skills/fish-code/references/go.md), [Rust](skills/fish-code/references/rust.md), and [JavaScript](skills/fish-code/references/javascript.md) decision references.
- **fish-review** — contract, state, and lifecycle review with [decision examples](skills/fish-review/references/decisions.md) separating defects, questions, and optional preferences.
- **herdr-team** — how the coordinator runs Sammy's omp agent team in Herdr: delegation, audits, PR watches, decision cards and trimming.

Each directory under `skills/` is a self-contained Agent Skill with `SKILL.md`. Copy the complete directory, including `references/`, into your agent's supported skills directory, or use a compatible repository skill installer. Language references load only when relevant. Local instructions and current correctness requirements still apply.

## Evidence and selection

The expanded collection contains **100 authored PRs and 100 PRs with substantive review feedback**, all under the pre-2026 cutoff. Reviewed cases belong to other authors; approval-only responses, bot commands, and empty templates do not qualify as substantive feedback.

Repository priority uses indexed authored-commit counts, weighted by `sqrt(1 + commits)`, with a cap of forty cases per repository per role. Unavailable quotas are reassigned in repository-rank order. Within repositories, deterministic scoring favors dated feedback, substantive explanations, behavioral/interface changes, and changed tests. Small bonuses encourage topic and year diversity. Diff size and popularity are not quality scores.

The final selector screened **452 candidates**, found 290 eligible, and selected 200. This is bounded lexical ranking, not proof of the globally best PRs. Three large PRs were excluded because complete REST diff snapshots exceeded the API file limit; that is an availability constraint, not a judgment of quality.

**180 cases inform derivation; twenty fresh whole-PR cases remain held out**, ten per role. Previously inspected pilot cases cannot enter the fresh holdout. The frozen earlier pilot remains separate. Collection never silently replaces rejected cases or expands configured counts.

The first derivation pass used six compact analysis batches. Support quotes were checked against their supplied excerpts; mismatched attribution was excluded. A deeper pass inspects selected cached discussion and diff contexts for language-specific decisions and counterexamples; it does not claim exhaustive rereading of every implementation. Team code, project conventions, and missing rationale do not establish personal preferences. Historical review bodies lack complete edit history, so submitted dates cannot prove every word is unchanged.

## Calibration

These are sample-derived preferences, not universal rules. Pipelines, helper extraction, and explicit test setup are tools rather than goals. Favor clear control flow, preserve independent trust-boundary validation, and report small proven defects proportionately. Safety and verification refinements remain distinct from historical observations.

References qualify each observed decision and explain when another choice fits better. Explicit rationale has more weight than syntax in an authored diff; multiple comments on one PR do not establish recurrence. Examples are newly invented illustrations, not historical code, quotations, or benchmark tasks. TypeScript transfer is distinguished from directly observed JavaScript. Context-specific recursion preferences or decisions to postpone error handling do not become universal guidance.

Fish's directly stated formatting preferences are recorded separately from historical evidence in `fish-code`: use readable line breaks and blank lines between logical blocks, including a blank line before conditionals, loops and match/switch blocks when they follow another statement. Do not insert a leading blank line inside a function or any other block. Mandatory repository formatting still takes precedence.

Explicit control-flow preferences also favor early returns, flat loop bodies with `continue`/`break`/`return`, avoiding nested conditionals and unnecessary `else`, extracting remaining nested logic into focused functions, and verb-based function names. Necessary expression branches, including Rust `if`/`else`, remain valid.

## Evaluation

`evals/PILOT.json` records the earlier frozen-skill pilot, not an evaluation of this expanded profile. Only one original holdout supplied a usable partial-diff packet. In that pair the baseline found an issue missed by the skill-guided output; a separate runtime check confirmed the behavior. No superiority claim follows.

Earlier synthetic coding/review smoke checks are not a historical benchmark. The new twenty holdouts remain sealed and unscored. Human preference assessment and historical project test suites remain unperformed. Per-call analysis tokens/cost were not exposed by the completion interface; worker counters and API receipts, where available, remain local and are not complete billing.

An expanded-profile synthetic smoke check verified a keyed join's order, duplicate preservation, missing-owner behavior, special string keys, and a single scan of the owner input. The review identified an explicitly specified wire-order incompatibility. These checks exercise the guidance; they do not measure personal alignment or comparative quality.

The deeper reference pass exercised nine invented language examples: three JavaScript programs, three Go behavioral checks, and three Rust test fragments. Checks cover ordering and multiplicity, typed-key boundaries, traversal differences, preserved errors and state, and all four execution/persistence outcome combinations. Four synthetic design/review scenarios also passed with both the old profile and the refined references. That comparison establishes no improvement or personal-alignment advantage; the added value remains more explicit, qualified guidance for inspection.

## Local research tools

Optional research uses Python 3.10+ standard library and an authenticated `gh` CLI. Private inputs are deliberately not published:

```sh
python3 scripts/rank_prs.py --metadata-index .cache/evidence-expanded/metadata-index.json --prior-selection .cache/evidence-pilot/selection.json
python3 scripts/collect_evidence.py --config .cache/evidence-expanded/config.json
python3 scripts/check_evidence.py --config .cache/evidence-expanded/config.json
python3 -m unittest discover -s scripts -p 'test_*.py'
```

The configuration supplies `account`, `cutoff`, `sampleLimit`, `expectedCounts`, `holdoutPerKind`, `holdoutExcluded`, `metadata_index`, `cacheDir`, `rawCacheDir`, and explicit `cases` (`repository`, `number`, `kind`). The sample limit cannot exceed 200. Role counts, distinct PRs, dates, attribution, substantive feedback, and holdout exclusions are validated. Manifests and corpora live under the configured ignored cache directory; cached responses are reused.

## Privacy

Raw source, diffs, discussion bodies, source identities, rankings, case mappings, and credentials stay local and untracked. `.cache/`, `scope.json`, and `evidence/` are ignored. Published rules and examples must not reveal source organizations, repositories, or identifying historical details. Keep this boundary if repository visibility changes.
