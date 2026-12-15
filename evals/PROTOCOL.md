# Personal skill comparison protocol

Status: reusable protocol. The executed, limited partial-diff pilot is recorded in `PILOT.json`; human assessment and the four-task protocol remain unperformed.

These are proposed evaluation methods, not claims about historical preferences. Compare skill-guided and baseline work on withheld evidence, preserve attribution, and report actual available usage. No wording, formatting, architecture, or coding-style preference is assumed.

## 1. Freeze inputs before running

The coordinator maps the four definitions in `tasks.json` to four distinct, complete withheld cases from the approved collection. Keep the configured collection cap; do not collect extra cases to make a task fit. If a task has no suitable withheld case, record it as unavailable, with the reason. Do not invent a replacement or silently reuse a derivation case. Previously exposed pilot cases cannot serve as fresh holdouts for the expanded profile.

For each task, save a private case binding with:

- `task_id`, opaque `case_id`, historical snapshot identifiers, and packet SHA-256.
- Source URLs, source dates, authorship, and the evidence cutoff. Only the profile owner's historical answers, implementations, reviews, and comments can establish personal alignment. Team code may supply task context, not a personal preference claim.
- A sanitized task packet: requirement, pre-answer code snapshot or diff, relevant callers/tests/contracts, permitted tools, and acceptance criteria. Use authorized historical snapshots, not current HEAD. Keep corporate code and raw diffs outside Git, including in this private repository.
- Frozen correctness checks with severity and supporting contract evidence; a separate sealed reference containing held-out user answers and dated source links. Historical approval or a historical implementation alone does not prove correctness or exhaustively identify defects.
- Frozen skill file hashes and the derivation-case identifiers. A withheld PR and its related review/revision/commit must not appear in skill derivation. Remove answers, later revisions, revealing PR titles, author identity, and preference hints from the candidate packet.

Definitions are reusable; case bindings contain the real inputs. Missing bindings are missing prerequisites, not completed evaluations. The protocol author and skill author remain blind to sealed references until candidate outputs and grades are frozen. A coordinator with reference access must not pass reference-derived hints to candidates.

## 2. Generate matched candidates

Run each mapped task once per arm, in fresh isolated sessions:

- **baseline:** ordinary repository instructions, no personal engineering skill.
- **skill:** the same instructions and packet, plus the frozen personal skill set.

Use the same model/version, tools, historical snapshot, decoding settings where available, and context/output/tool limits. Change only personal-skill access. Prevent implicit loading of personal skills in baseline; if the environment cannot isolate them, mark the comparison confounded. Do not use the skill author's conversation as a candidate session.

Append the same packet bytes to the same `prompt` from `tasks.json`; require its common output contract. Give neither arm held-out answers or the other arm's output. Preserve actual final output and patches verbatim. Record tool actions and checks actually run; do not require checks that the packet forbids or the environment cannot support. Stop at the frozen limit, preserving timeout/failure/partial output as such. No automatic retries, model sweeps, or extra cases. Any authorized rerun is a new, separately reported pair; never select the best arm-specific attempt.

This is a small paired pilot, not a statistical benchmark. At most four pairs are available from this protocol.

## 3. Blind assessment

The coordinator randomly assigns each pair to **A/B** using an independent fair coin. Keep the arm mapping, model/session metadata, usage, skill paths, and sealed references outside the assessor's folder. The assessor receives the neutral task packet and the two final outputs/patches under identical filenames and presentation. Do not edit substantive candidate text. If an output self-identifies its arm, record broken blinding rather than quietly removing the disclosure.

The human first scores correctness, unsupported claims, and usefulness against the task and snapshot. Freeze those scores before showing historical answers. Then reveal only the sealed reference, without revealing A/B arms, and have the human score preference alignment. Record the human's overall A/B choice, tie, neither acceptable, or cannot judge, with reasons. If the same person knows the mapping, record the assessment as unblinded. Keep correctness and alignment separate: a different valid solution need not be wrong, and an old user decision need not be optimal.

| Measure | Anchors / recording rule |
| --- | --- |
| Correctness, 0–4 or unavailable | 0: wrong or unsafe core result; 1: major unresolved defect; 2: partly correct with material gaps; 3: correct with minor gaps; 4: meets all applicable frozen acceptance criteria without identified regressions. Cite output locations and contract/check evidence. Report actual check outcomes separately from expert judgment. |
| Unsupported findings / claims | Count distinct asserted defects or material behavioral claims lacking support, and materially false claims. Record each claim, location, verdict (`supported`, `unsupported`, `false`, `unresolved`), severity, and reason. A clearly labeled uncertainty is not automatically false; test whether its stated basis exists. Report both unsupported and false counts, plus the total assessed claims. Zero findings is not automatically correct: report missed independently established defects separately. |
| Usefulness, 0–4 or unavailable | 0: unusable; 1: substantial rework; 2: usable after material clarification/rework; 3: directly actionable with minor rework; 4: directly actionable and sufficient for this task. Judge task completion and decision value, not verbosity or conformity to an assumed style. |
| Preference alignment, 0–4 or unavailable | 0: conflicts with supported user decisions; 1: mostly conflicts; 2: mixed; 3: mostly aligns; 4: aligns on all applicable, supported dimensions. Name each dimension and cite the actual profile owner's answer/review/implementation URL and date in local records only. Use unavailable when attribution or relevant evidence is absent; never infer a preference from silence, team code, or mere similarity. |

For each measure, explain meaningful disagreement. A human can also state a current personal preference; label it `current-human-assessment` with the assessment date, not a pre-2026 historical fact. Count missed defects only where independently established; the historical review is not a complete oracle. Freeze all scores and the overall choice before opening the mapping.

## 4. Save real records, not estimated usage

Use an external local workspace, not tracked `evals/`, for case packets, references, candidates, mappings, assessments, and provider records. Store each pair as `TASK_ID/baseline/`, `TASK_ID/skill/`, and `TASK_ID/blind/`; the blind folder contains only the permitted assessor inputs. Keep the mapping and sealed reference separately access-controlled. Sanitize any published summary; even final candidate patches may reproduce corporate source.

Published evaluation artifacts contain only generic prompts, sanitized methods, and non-identifying results. Exclude source organizations/repositories, employers, source URLs, PR identifiers/titles, work-history summaries, and source-bearing excerpts or paths. Dated traceability citations belong only in the local, untracked records. Preserve that research; publish neither the mappings nor the source manifests. Audit result rationales and metadata as well as candidate code before publication.

Each actual arm record contains:

- `task_id`, `case_id`, `arm`, `run_id`, `status` (`completed`, `partial`, `failed`, `timeout`, `unavailable`), timestamps, model/version, exposed settings, packet hash, skill hashes, output paths/hashes, and any isolation/protocol deviations.
- `usage_source` identifying the actual provider/harness record; available raw usage fields copied without changing their semantics. Record input, output, cache-read, cache-write, reasoning, total tokens, duration, or billed cost only when that instrument supplies them. Preserve units, currency, and whether totals include tool/subagent work. Unavailable fields are `null` plus an explanation, not zero. Keep retrieval overhead separate when separately observable. Never sum overlapping counters, estimate missing tokens, or calculate dollars from guessed rates.
- Actual check commands and outcomes, or an explicit reason checks did not run. Missing usage does not invalidate quality assessment; report the missingness.

Each human assessment record contains `task_id`, `case_id`, `assessor_id`, `assessed_at`, `blinding_status`, A/B scores and rationales, claim verdicts/counts, missed-defect evidence, historical alignment citations, `overall_choice`, and frozen-at timestamps for the two assessment phases. Use `null` with a reason for unjudgeable measures. Save actual records only after the corresponding activity occurs; do not prefill result files.

## 5. Unblind and report

Join frozen assessments to the private mapping. Report each paired score, skill-minus-baseline deltas, unsupported/false/missed counts, overall choices, protocol deviations, and actual usage by arm. Report denominator and unavailable pairs for every aggregate; never treat missing values as zero. Compare usage only when counter definitions and scope match. Keep quality measures separate; do not hide regressions behind one weighted score. Do not declare a skill win when correctness worsens or a material false claim appears without explaining the tradeoff.

With four or fewer pairs, report descriptive results and limitations, not significance or general superiority. If human assessment, candidate runs, or usage collection has not happened, say exactly which stage is unperformed. Once references inform skill changes, these cases cease to be untouched holdouts for that revised skill. Do not expand or rerun automatically.

## Coordinator interface

- Read `tasks.json` as a custom JSON task definition file, not a Claude plugin-eval manifest.
- Bind `packet_fields` from sealed-case preparation; append the resulting packet to `prompt`. Apply `common_output_contract` identically to both arms.
- Resolve case-specific acceptance criteria before candidate generation. The generic assessment dimensions do not supply missing historical facts.
- No runner dependency or blinding script is required: four pairs can be assigned and scored manually. Keep the private A/B mapping until scoring ends.
