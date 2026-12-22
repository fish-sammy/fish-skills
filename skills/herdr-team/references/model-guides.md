# Model guides

Use `bash scripts/agent-prompt-rules.sh <terminal>` from the skill directory before the first message, after a model change, and before a longer follow-up. For a planned model, use `--model <id>:<effort>`. `--reader` prints the model and recipient instructions to paste into a brief or use when writing to a peer.

One assignment per message: goal and why; done and how to prove it; context and paths; what is out of scope; what is approved and what needs approval; how to report. State what to do and why. Use effort settings rather than “think harder” or a token budget. Ask for evidence and a short rationale, not private reasoning.

For a follow-up, answer the question first. Give the decision and reason, what changes, what stays the same, and the next step. Tell the agent what work can continue. Send actionable messages, not bare “go,” routine status, or thanks alone.

Use the report block in `SKILL.md`. Lead with the state and exact commit, separate evidence from assumptions and unchecked work, and link the result file. Give each overlapping change one writer; parallelize independent exploration, tests, triage, or summaries.

## `anthropic/claude-opus-5-6`

### When this model does the work

- **Reads wide or runs lengthy checks.** “Read the named files first. Run the named slow checks once on the final revision; repeat only if the result or a subsequent change warrants it.”
- **Treats warnings as rules or pauses over minor side effects.** “Verify other agents' cautions against evidence. Continue with approved work; flag material side effects and ask before an unapproved risky step.”
- **Brevity rules can make prose hard to read.** “Use short, complete sentences. Separate what you tested from what you assumed.”
- **Plans can use the wrong executor's timeline.** “Estimate for the person or agent named to do the work; state the assumption if they are not named.”

**Example:** “Check whether the export retries only transient failures. Read the handler and retry helper; run their integration check once. The duplicate-request warning is a hypothesis. Do not change code; report the evidence in full sentences.”

### When this model is the reader

Open with the sender and purpose: “Implementer, decision on the export: …”. Point to exact files and lines. Mark a warning “please check” or cite the rule that makes it binding. Use complete sentences; separate tests from assumptions.

## `anthropic/claude-sonnet-5-6`

### When this model does the work

- **May stop to resolve reversible ambiguity.** “Choose a sensible reversible default, say what you chose, and finish. Ask before unapproved steps that are risky or hard to undo.”
- **Can broaden a bounded change.** “Make the smallest change that fully solves the request. Suggest adjacent changes without making them.”
- **Checks less at low effort; reports can omit failures or assumptions.** “Run the named checks. List every change and any failure, assumption, or case you did not read or test.”
- **Compaction can drop early paths and results.** “In the handoff, keep exact paths, decisions, checks, and negative results.”

**Example:** “Remove the duplicate title in the export. Edit the template only and run the export test. Choose the existing label; ask before changing the format. Report changes, failures, assumptions, and unchecked cases.”

### When this model is the reader

Keep exact paths, early decisions, and negative results. Name what was unchecked and the reversible choice it can make now. State explicitly what still needs approval.

## `anthropic/claude-fable-5-2`

### When this model does the work

- **Can end a long turn early, especially at lower effort.** “Finish the whole task, including checks. Diagnose ordinary errors or timeouts and take the next authorized step. If a real blocker remains, finish independent work and say exactly what is blocked and why.”
- **Bare approvals and accumulated cautions can stall work.** “You may run the named checks in staging. Ask before changing production.” Keep each rule scoped; state exactly what is approved.
- **Ownership framing can widen edits.** “Change only the importer and its focused test. Flag unrelated refactors without doing them.” Leave out “you own this codebase.”
- **Long reports can rely on hidden context.** “Write full sentences for someone who did not see your work. Name the artifact and the check result.”

**Example:** “Repair the importer and run the sample import on staging. Staging is approved; ask before touching production. Finish the whole task; if staging is blocked, finish the local checks and say why.”

### When this model is the reader

Give the full decision: “Run the import on staging; ask before touching production.” Separate a firm restriction from a caution, say what work can continue, and use full sentences.

## `openai-codex/gpt-6.3-astra`

### When this model does the work

- **Can pause over authorization or an obstacle.** “Read and test locally without asking. Ask before posting. If one path is blocked, try another within scope and finish independent checks.”
- **Broad style rules or conflicting instructions can distract from the proof.** “Keep the existing repo conventions. If instructions conflict, name both and which one applies. Use any method that proves the stated outcome.”
- **A proposed conclusion can anchor a review.** “Challenge my assumption. For each finding give the invariant, evidence, triggering condition, and consequence. Return APPROVE, COMMENT, or REQUEST_CHANGES.”
- **Reports can carry internal shorthand.** “Write for a new reader. Include the finding and evidence, not private notes or the sequence of tools used.”

**Example:** “Audit whether retries can store the same invoice twice. The storage API is fixed; challenge other assumptions. Read and run focused checks; ask before posting. Give the trigger, evidence, impact, and verdict.”

### When this model is the reader

Lead with the decision or verdict, invariant, and evidence. Separate fixed decisions from assumptions it can challenge. If instructions conflict, quote the relevant lines and identify their source.

## `openai-codex/gpt-6.2-sol`

### When this model does the work

- **A vague finish line can leave callers unchecked.** “Done means the normal request path passes from handler to caller. Exercise success and timeout through that path. Review will check both callers.”
- **Long work can stop at a proposed next step.** “Finish the whole task. Run the named checks and fix failures caused by the change. If blocked, finish everything independent and state the remaining blocker.”
- **Helpers or tests can grow beyond the requested change.** “Reuse the existing helper. Add a test only if existing checks would miss a specific regression. Keep the surrounding contracts unchanged.”
- **Working shorthand survives into reports.** “Write the result fresh for someone new to the work. State what passed on the normal path and what remains unchecked.”

**Example:** “Fix missing invoice status. The handler and existing client must agree on success and timeout; exercise both through the normal request path. Edit and run targeted checks. Do not deploy.”

### When this model is the reader

Lead with the outcome, exact commit, and the normal path tested or still unchecked. Name the next action and what evidence it needs. Use full names rather than working shorthand.

## `openai-codex/gpt-6-luna`

### When this model does the work

- **An open-ended assignment needs a different model.** “Extract this one field from the named input. Keep the original order and leave judgment calls to the coordinator.”
- **An unspecified format makes output hard to check.** “Return a JSON array only, for example `["e7"]`. Check that its count matches the input rows that meet the condition.”

**Example:** “From `events.json`, list failed event IDs in file order as a JSON array. `[{"id":"e7","status":"failed"}]` yields `["e7"]`. Match the count to failed rows. Return only the array.”

### When this model is the reader

Give one small request with labeled input, an example, and the exact reply format. Ask for a check with a definite pass or fail.

## `anthropic/claude-haiku-5-5`

### When this model does the work

- **Long prompts at low effort can lead to skipped searches or checks.** “Use only the named input. Process every row and verify that none were skipped.”
- **Open-ended analysis is a poor fit for classification.** “Choose from these labels using the stated column. Return one label per row; flag an unknown value instead of inventing a category.”

**Example:** “In `jobs.csv`, use the status column to label each row `ready` or `blocked`. Return one label per row in order. Check that counts agree; flag any unexpected status.”

### When this model is the reader

Send the short extract and allowed labels, not the whole history. Name one count or other simple check to run before replying.

## `github-copilot/gpt-6-luna`

### When this model does the work

- **Open-ended review is outside the mechanical fallback role.** “Perform only the named extraction. Flag anything requiring a judgment rather than deciding it.”
- **Loose formatting makes the result hard to validate.** “Return one value per line and compare the line count against the input.”

**Example:** “Extract `id` from each line of `events.jsonl`, one per line. `{"id":"e7"}` yields `e7`. Check that the counts agree. Return only the list.”

### When this model is the reader

Give one exact input, one automatic check, and a fixed reply format. Use an example rather than asking it to choose from open-ended options.
