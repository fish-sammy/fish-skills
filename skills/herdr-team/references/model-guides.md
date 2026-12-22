# Model guides

Use the section for the agent's exact model before writing a brief or a longer message. Starting efforts and dispatch rules here are team defaults, not API defaults unless stated.

## Assignments, follow-ups, and reports

One assignment per message: goal and why; done and how to check it; context and paths; out of scope; what is already approved and what needs approval; how and when to report. Use plain, complete sentences. State why each constraint exists. Keep skills short and link to details. Set effort in the harness, not with “think harder” or token budgets. Ask for evidence and a short rationale, not a Claude model's private reasoning trace ([Anthropic guidance](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/reference/categories#reasoning-extraction); [OpenAI reasoning best practices](https://developers.openai.com/api/docs/guides/reasoning-best-practices)).

Before the first message to an agent, after any model change, or before a longer follow-up, run `bash scripts/agent-prompt-rules.sh <terminal>` from the skill directory; for a planned model use `--model <id>:<effort>`. Use `--reader` for paste-ready recipient guidance, including for coordinator and peer messages. In a follow-up, answer the question first. Give the decision and reason, then the next step. Name what changes, what stays the same, and what should continue meanwhile. Send a decision or next step rather than bare “go,” status, or thanks.

Parallelize independent reading, tests, triage, or summarization; assign one writer per shared change to avoid conflicts ([OpenAI subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)). Say what to do rather than what to avoid where possible ([Claude prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)).

Switch models at a task boundary with a written handoff. Opus 5.6 reasoning does not transfer to another model; of the other models in this skill, Opus 5.6 alone can read reasoning from Sonnet 5.6 or Fable 5.2. OpenAI can drop reasoning when leaving a model family or downgrading within one. For [Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra), [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol), and [Luna](https://developers.openai.com/api/docs/models/gpt-6-luna), OpenAI API input and cache rates double for the full request above 272,000 input tokens; trim or compact at a task boundary before then. Keep startup effort fixed unless the work changes: [Claude per-message effort](https://platform.claude.com/docs/en/build-with-claude/effort#change-effort-mid-conversation) preserves the cache, unlike a top-level change that can invalidate it. Check client and model support before relying on that distinction.

Use the report block in [Delegate](../SKILL.md#delegate) for every brief. Write for a reader who hasn't seen the work: name things in full, skip tool narration, and put evidence in the result file. Mark the exact commit or say `no commit`. Send only for a milestone, a decision, a defect others need to know about, or a real blocker.

## `anthropic/claude-opus-5-6`

Guides read: Dec 23, 2026 · [What's new](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6) · [Migration](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide) · [Prompting](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6) · [Effort](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels-for-claude-opus-5-6)

### When this model does the work

Use for coordination, long coding work, and demanding reviews. Start at the API default `medium`; use `high` for high-risk audits. The same effort label is not equivalent to Opus 5.5. Give a goal and a check; leave the method open. Name where to read and which slow checks to run and how often. Present another agent's warning as a claim to check, not a rule. Ask for short, grammatical reports rather than fragments. Opus can miss system messages right after tool results; open an in-flight decision with “Coordinator, decision on your question about X:”. For time estimates, name who will do the work; the model otherwise tends to assume it will.

**Example:** “Review the invoice timeout fix. Prove that only retryable failures retry; read the changed service and its caller, and run the targeted integration check once on the final revision. Treat the duplicate-charge warning as a hypothesis. Read and test locally; ask before changing code. Report findings with evidence.”

### When this model is the reader

Open with who is writing and what this is: “Implementer, decision on the export format: …”. Mark an uncertain warning “please check” or cite the source of a firm rule. Point to exact files and lines. Use complete sentences, and separate tests from assumptions.

## `anthropic/claude-sonnet-5-6`

Guides read: Dec 23, 2026 · [What's new](https://platform.claude.com/docs/en/models/sonnet-5-6/whats-new-sonnet-5-6) · [Migration](https://platform.claude.com/docs/en/models/sonnet-5-6/migration-guide) · [Prompting](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-6) · [Effort](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels-for-claude-sonnet-5-6)

### When this model does the work

Use for routine reviews and bounded changes. The API default moved from `high` to `medium`; at `low` it checks its work less. Ask for the smallest complete change. Say where it may make a reversible choice and where it must ask. Require every change, failure, assumption, and untested part. In handoffs and compaction notes, preserve exact paths, earlier decisions, and negative results; summaries can drop them.

**Example:** “Fix the duplicate heading in the export. Change only the export template and run the export test. Choose a label consistent with nearby entries; ask before changing the file format. List all changes, failures, assumptions, and unchecked cases.”

### When this model is the reader

In a follow-up, keep exact paths and early decisions even if they were mentioned before. List what failed or was unchecked; distinguish a reversible choice it can make now from an approval it needs.

## `anthropic/claude-fable-5-2`

Guides read: Dec 23, 2026 · [What's new](https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2) · [Prompting](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2) · [Effort](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels-for-claude-fable-5-2)

### When this model does the work

Start with the latest Opus; reserve Fable for the hardest long unattended work where higher-effort Opus misses the acceptance bar. Start at the API default `high`; early stopping is more common at `low` and `medium`. Give the whole task up front and use the finish-the-task block. Name exactly what is approved. It reads “never” literally; scope rules and remove stale cautions. Leave out “you own this codebase” when the diff must stay small. Ask for plain full sentences in reports.

**Example:** “Repair the importer and verify it on staging using the sample archive. You may run the staging import and read logs. Ask before modifying production. Finish the whole task; if staging is blocked, finish the local checks and say what remains. Report outcomes in plain sentences.”

### When this model is the reader

Give the decision in full: “Yes, run the import on staging; ask before touching production.” Separate a real blocker from a caution. Say what independent work can continue. Write in complete sentences.

## `openai-codex/gpt-6.3-astra`

Guides read: Dec 23, 2026 · [GPT-6.3 Astra prompting and migration](https://developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra) · [GPT-6 Astra family guidance on conflicting instructions](https://developers.openai.com/api/docs/guides/latest-model/gpt-6-astra#instruction-following) · [Reasoning effort](https://developers.openai.com/api/docs/guides/reasoning#reasoning-effort)

### When this model does the work

Use for independent judgment and difficult reviews. Start at `medium` for routine reviews and `high` for high-risk audits. Try `xhigh` for security or code review only if evaluations show a gain. OpenAI offers [persistent reasoning](https://developers.openai.com/api/docs/guides/persistent-reasoning) for many rounds of testing; it is not the default. Specify outcome, verification, and what the agent may do alone; leave the method open. Strip broad style rules and reconcile conflicts between skills and repository instructions such as `AGENTS.md`. Name the invariant, decided points, per-finding evidence, and verdict words. Invite disagreement backed by evidence. Require a fresh report without working shorthand.

**Example:** “Audit whether two retries can store the same invoice on this head. The storage API is fixed; challenge other assumptions. Read code and run focused checks without asking; ask before posting. Give the triggering condition, evidence, and effect for each finding. Return APPROVE, COMMENT, or REQUEST_CHANGES, with a report a new reader can follow.”

### When this model is the reader

Lead with the requested decision or verdict, the invariant, and the evidence. In a follow-up, say which decisions are fixed and where independent judgment is welcome. Name any conflicting instruction precisely instead of implying that it blocks the work.

## `openai-codex/gpt-6.2-sol`

Guides read: Dec 23, 2026 · [GPT-6.2 Sol model](https://developers.openai.com/api/docs/models/gpt-6.2-sol) · [OpenAI reasoning best practices](https://developers.openai.com/api/docs/guides/reasoning-best-practices) · [GPT-6.2 Astra sibling guidance on verification and coding scope](https://developers.openai.com/api/docs/guides/latest-model/gpt-6.2-astra)

### When this model does the work

Use for everyday implementation and cross-system debugging. Start at `medium`; choose `high` for long or cross-system work and `xhigh` when causes interact. Write as to a colleague who knows the project. State the finish line, what review will inspect, and where to be exhaustive. Reuse what exists; avoid needless helpers. Add a test only for a regression existing checks would miss. Exercise the production call path in a test environment, not just the edited function. On long work use the finish-the-task block. Write the result afresh, without working shorthand.

**Example:** “Fix missing invoice status in the API. Done means the handler and existing client agree for success and timeout; exercise both through the normal request path in tests. Review will check both callers. Edit and run targeted checks without asking; do not deploy. Keep going until both cases pass or a real blocker remains.”

### When this model is the reader

Lead with the outcome, exact commit, and the production path that passed or remains unchecked. In a follow-up, state the next action and the evidence it needs. Write a fresh handoff without working shorthand.

## `openai-codex/gpt-6-luna`

Guides read: Dec 23, 2026 · [GPT-6 Luna model](https://developers.openai.com/api/docs/models/gpt-6-luna) · [Model selection](https://learn.chatgpt.com/docs/model-selection) · [Subagent effort](https://learn.chatgpt.com/docs/agent-configuration/subagents)

### When this model does the work

Use for one small repeatable edit or extraction, not judgment calls. Start at `low` for a tiny edit or extraction; start at `high` for a subagent with its own assignment. Give exact input, output format, one example, and an automatic check. Return only the requested format.

**Example:** “From `events.json`, return a JSON array of failed event IDs in file order, for example `["e7"]`. Compare the output count to the number of `failed` records. Return JSON only; make no edits.”

### When this model is the reader

Send one bounded request with labeled input and the exact reply format. Give a small example rather than open-ended choices.

## `anthropic/claude-haiku-5-5`

Guides read: Dec 23, 2026 · [Model](https://platform.claude.com/docs/en/models/haiku-5-5/overview) · [Effort](https://platform.claude.com/docs/en/build-with-claude/effort#recommended-effort-levels-for-claude-haiku-5-5)

### When this model does the work

Use as a fallback for classification, extraction, and short tool tasks. Start at `medium`; at `low` it can skip a search or check in long prompts. Give one small input, label set, and count check; ask for no extra prose.

**Example:** “Label each row in `jobs.csv` as `ready` or `blocked` from its status column. Return one label per row and verify the count.”

### When this model is the reader

Give it the short extract and labels to check rather than a long history. Include a count or other quick check it can run before replying.

## `github-copilot/gpt-6-luna`

Guides read: Dec 23, 2026 · [GitHub Copilot model availability and reasoning](https://docs.github.com/en/copilot/reference/ai-models/supported-models) · [GPT-6 Luna model](https://developers.openai.com/api/docs/models/gpt-6-luna)

### When this model does the work

Use the [Luna brief, effort, and report format](#openai-codexgpt-6-luna) for mechanical fallback work. Check that the selected client supports the requested effort rather than assuming API settings transfer. This fallback does not replace a judgment-heavy review pass.

**Example:** “Extract the `id` field from each line of `events.jsonl` into a newline-delimited list. For `{"id":"e7"}`, return `e7`. Check that the line counts agree. Return only the list.”

### When this model is the reader

Give one exact input, one check, and a fixed reply format. Use an example rather than asking it to choose from open-ended options.
