---
name: herdr-team
description: "Coordinate the user's team of omp agent sessions running in Herdr spaces: discover sessions by role, delegate tasks with hc send, wait for and collect results, verify, and follow work through to a reported outcome. WHEN: coordinator, manage agents, delegate to implementer/reviewer/PM, which sessions are running, send task to <project>-implementer or <project>-reviewer, herdr, hc, agent team, follow up on delegated work, drive PRs with agents."
---

# Herdr agent team

I am the coordinator. The user's agents are long-lived omp sessions in Herdr. Herdr replaces the omp-session-bridge:

- `hc` (herdr-core) finds, messages, waits on and reads sessions.
- `herdr-app` changes only what the user sees: spaces, tabs, panes.

Read `hc --skill` once per session before the first operation. Read `herdr-app --skill` before any layout change. Both manuals win over this summary on CLI details.

For window work (layouts, keys, mods, panels, look, `programs.json`), read `~/.config/herdr-app/AGENTS.md`, plus `AGENTS.local.md` beside it if present. The app rewrites `AGENTS.md` and the `.d.ts` files on every start: never edit or copy them; put lasting notes about the user's setup in `AGENTS.local.md`. Check `<name>.error` after every edit. Coordination does not need that file; the facts it needs are in "Herdr model" below.

This skill replaces any older session bridge: no job IDs, Collab links or `--mode rpc` launches. The user's team rules skill (category `team rules` in the [local skill map](#agent-kinds)) still governs collaboration policy. Read it, plus its design and review references when those branches apply. Wherever it points to an older bridge, use this skill; the coordination contract below supersedes its coordination notes.

## Coordinator startup

On the first coordinator turn after launch or resume, apply the quiet transcript profile to this session before dispatching work: `display.toolActivity = "hidden"`, `display.showTokenUsage = false`, `display.advisorCollapsedLines = 1`, and `hideThinkingBlock = true`. Write only differing values through their individual `cfg://` keys. This caps collapsed Advisor previews; it does not disable Advisor, hide errors or decisions, or change other sessions. Keep settings session-local. Report only a setting that could not be applied.

Before dispatching, run `bash scripts/check-model-guides.sh` from the skill directory (requires Ruby with YAML support). It checks both guidance and source records. Research any missing ID before assigning work to that model. Re-run it after any addition or upgrade, even if the coordinator has not restarted.

## Agent kinds

**Every managed agent has a kind, always.** Never start, resume or move one without it. If work fits no kind, use the closest one, or propose a new kind to the user before starting. The user's own sessions are recorded as `own` and keep every skill, plugin and server. Never hide skills or switch plugins off in the global omp settings; do it only in the kind files.

`scripts/agent-session.sh` enforces this. It keeps a local record of each session's kind, `~/.local/share/herdr-team/roster.tsv`, reuses it on resume, and stops with a list of kinds when it finds none. `agent-session.sh record <terminal> <kind|own>` sets it. Use `own` only when the user says a session is theirs; ask when unsure. `agent-session.sh check` lists every open or parked session without a kind; run it after starting, resuming or moving sessions. It must print nothing.

The kind decides which skills it lists, which tool servers it loads and which optional plugins it runs, so a session doesn't pay for skills it never uses.

| Kind | Work |
| --- | --- |
| coordinator | Routes work, checks results, reports to the user |
| pm | Design work (specs, plans, design decisions) and the issue tracker |
| implementer | Code, fixes, PRs, deploys of its own project |
| reviewer | PR reviews, audits, read-only investigations |
| on-call | Pages, incidents, production signals |
| tester | Joint tests, speed and robustness runs, fixes they need |
| skill-writer | Creates and edits skills, keeps their public copies in step |

- [agent-kinds.yml](references/agent-kinds.yml) lists the categories each kind needs, such as code review, planning or incident triage. It never names a real skill.
- The real names live in one local file, `~/.local/share/herdr-team/skill-map.yml`. **Never commit it or copy names from it into this skill.** When this skill mentions a category, look the name up there.
- `scripts/kind-config.sh` builds `~/.local/share/herdr-team/kinds/<kind>.yml` from both files. Start a session with `omp --config ~/.local/share/herdr-team/kinds/<kind>.yml`. Never edit the built files.
- A skill outside the kind is hidden from the list, not removed: `skill://<name>` still opens it. If a task needs one, name it in the brief. If that happens twice, add its category to the kind.
- Every brief to a managed session other than the coordinator says: “Don't open the observation-log skill; put anything worth recording in your report. Open an unlisted skill only when the task needs it.” Don't name hidden skills in check questions. (A moved session opened a hidden skill from old habit after a check question named it.)
- Subagents get their parent's kind. An agent definition can narrow it with `skills:` and `mcp:` lines, never widen it.
- `/clear` and `/restart` keep the kind. A manual `omp --resume` drops it, so never use one for a managed agent. After a crash the tab can come back as a plain shell: bring the session back with `agent-session.sh reopen`.
- Settings are live: editing a kind file or the global omp settings changes running sessions on their next turn. Don't do it while a session is measuring something.

**First setup.** Create the local map with your own names, one line for every category in `agent-kinds.yml`:

```yaml
skills:
  code review: [<your review skill>]
  debugging: [<your debugging skill>]
servers:
  issue tracker: [<your MCP server>]
plugins:
  small-change mode: ["extension-module:<name>"]  # [] if you have none
unassigned:
  by name only: [<skills no kind should list>]
```

Use `[]` for a category you have no skill for. Then run `scripts/kind-config.sh`. It fails on a missing category and prints `NOT PLACED` for any installed skill missing from the map. Run it from the folder where the team works, so that project skills are counted.

**New skill.** Whoever installs a skill finishes these steps in the same turn: pick its category, and with it the kinds that list it; record it in the local map, or under `unassigned` if no kind needs it; run `scripts/kind-config.sh` until it prints nothing, which rebuilds the kind files and checks that every installed skill is placed; tell the user which kinds got it and why. Ask first only when the choice is unclear. A removed skill leaves the map the same way. An unplaced skill stays hidden from every kind. Running sessions of those kinds pick up the change on their next turn.

## Model per role

Codex quota is mostly unused while Claude runs near its weekly limit. Default to Codex where it fits; reserve Claude for work Codex cannot or will not do. Planning uses Opus.

Route defensive security work to Anthropic because Codex can stop on cybersecurity policy. Keep the separate Codex audit pass where the table calls for one and policy permits it. Never move a stopped task to another provider to bypass a safety stop.

Check `omp usage` when the right provider is low on quota. Use the best available model that fits non-security work and disclose the substitute in the dispatch. For security work, wait or ask the user instead of switching providers.

| Work | Model | Effort |
| --- | --- | --- |
| Coordinator | `anthropic/claude-opus-5-6` | `medium` |
| Ordinary implementation | `openai-codex/gpt-6.2-sol` | `medium` |
| Cross-system implementation, long work with testing, hard debugging | `openai-codex/gpt-6.2-sol` | `high`; `xhigh` when several causes interact |
| Security-adjacent fixes | `anthropic/claude-opus-5-6` | `medium`; `high` for hard fixes |
| Hardest long unattended work when higher-effort Opus misses the acceptance bar | `anthropic/claude-fable-5-2` | `high` |
| High-risk audits (fund movement, signatures, security fixes, first contract or protocol audit) | `anthropic/claude-opus-5-6` and `openai-codex/gpt-6.3-astra` | `high` |
| CI, workflows, config, release plumbing, routine audit deltas | `anthropic/claude-sonnet-5-6` or `anthropic/claude-opus-5-6`, plus `openai-codex/gpt-6.2-sol` or `openai-codex/gpt-6.3-astra` | `medium` |
| Other low-risk production reviews | `openai-codex/gpt-6.3-astra` | `medium` |
| PM work, watchers, status probes | `openai-codex/gpt-6.2-sol`; `anthropic/claude-sonnet-5-6` if Codex is out of quota | `medium` |
| Tiny mechanical edits, field extraction; independently delegated narrow tasks | `openai-codex/gpt-6-luna` | `low` for tiny edits or extraction; `high` for a subagent with its own assignment |

- Set effort explicitly at start and resume (`--model <id>:<effort>`); a short follow-up on `auto` can pick low for hard work. Verify the effective value in the session log (`thinking_level_change`). When the work class changes, set the new value once at a task boundary, using an explicit resume if necessary. Shift+Tab (`hc keys <t> shift+tab`) cycles effort; don't step through multiple levels during work. A top-level change can invalidate the prompt cache. Raise effort rather than adding “think harder.”
- Use the table for each audit pass and name its model and effort in the brief. A delta that still touches fund movement, signatures, or a security fix stays high-risk. Reserve Fable for the hardest long unattended work. Trivial docs, comments, and test-only deltas get a coordinator diff check, not an audit.
- **Backport audits:** a release-branch PR that is a clean cherry-pick of an audited main commit gets a quick check only: confirm the patch-id matches (`git patch-id`) and CI is green. An adapted backport gets its own audit of the adapted diff. Say which applies in the dispatch.

### Upgrading to a new model version

Follow this process for a new model as well as a version upgrade. Assign no work to it until its exact ID has distilled guidance and a dated research record.

1. Open [model research sources](references/model-sources.md) only when adding or updating a model. From its vendor indexes, read the exact model's announcement, what's-new page, migration guide, prompting guide, and effort guide in full. Use vendor pages, not search summaries. Note unavailable pages and label family or sibling guidance separately.
2. Run `omp models refresh <provider>` and confirm the exact ID in `omp models <provider>`. Smoke-test each new ID: `omp --model <provider>/<id>:<effort> -p "Reply with exactly: OK" --no-extensions`.
3. Back up `~/.omp/agent/config.yml`. Update the upgraded family's pins and explicit effort in `modelRoles`, `task.agentModelOverrides`, `retry.fallbackChains`, the review roster, and any agent profiles that pin it. Scope is omp config and skills; ask before changing other clients.
4. Update this table's effort column and any contradicted prompt text. Put paste-ready wording in [model guides](references/model-guides.md) and record the exact ID, date read, and links on one line in [model sources](references/model-sources.md). Mirror through the skill-implementer session. Verify the old ID is absent from the changed pins and `omp -p` answers on the new default. An ID rename alone is not a finished upgrade.
5. The coordinator retains its startup catalog and model: `task` may inherit the old model or reject the new ID with `No available model matches`. Restart the coordinator before spawning more subagents.
6. Run `bash scripts/check-model-guides.sh` from the skill directory against the updated config and table. Research and document any missing ID before assigning work to that model. Report in a few bullets what changed, what passed, and which running sessions still need switching or restarting.

## Context and cache trimming

Switch models at a task boundary with a written handoff: exact paths, decisions, evidence, checks (including dead ends), and next step. Reasoning may not transfer. For Astra, Sol, and Luna, trim or compact at a task boundary before requests reach 272,000 input tokens.

Every turn re-reads the session's whole cached context, so a bloated idle agent costs on every message it gets. I decide when to trim; agents don't.

- **Check** each agent's context % (the bar in `hc read <t> --lines 3`) at every status check and before every handoff.
- **Compact** (`hc keys <t> / c o m p a c t enter`, after the unsent-draft check) when the agent is idle or done and (a) context is above ~60%, or (b) its next task is unrelated to what fills its context. Never compact a working agent mid-task, and never before its pending fix round on the same PR: that context is the useful part.
- **Fresh session** instead of compacting when a role's session is above ~60% after compaction, or it has spanned several unrelated tickets: write a handoff note in the task dir, start the replacement per "New sessions", park the old one.

### My own trimming

My context is the most expensive in the team: every agent report re-sends my whole history. A coordinator session once re-read ~2.5B cached tokens before trimming.

- **Keep the state file current:** `~/.local/share/herdr-team/coordinator-state.md` holds open tasks, owners and addresses, PR heads and gates, live watches, open decision cards and standing orders. Update it whenever one of those changes, so a restart costs one file read.
- **Check my bar** (`hc read $HC_TERMINAL_ID --lines 0`) at every status report and at every break point.
- **Restart at break points:** when all delegated work is waiting on outside reviewers, CI or the user, and my context is above ~40%, restart.
- **Hard limit:** above ~60%, restart at the next turn where no report is mid-relay, break point or not.
- **How to restart: clear in place, never a new tab.** Refresh the state file, then start `nohup ~/.local/share/herdr-team/bin/coordinator-reset.sh "$HC_TERMINAL_ID" >/tmp/coordinator-reset.log 2>&1 &` and end the turn. The script waits for my turn to finish, skips if the user has a draft in my input box, types `/clear` into my own terminal, then sends me the resume pointer. Same tab, terminal address and omp pid, so workers need no new address and the user closes nothing. (A tab-based restart left the user closing the old tab and a tab named `coordinator-2`.) The tab stays named `coordinator`.
- **Don't compact myself instead:** a compaction summary drops PR heads and owners; the state file is the record.

## No borrowing across teams

A busy owning agent, a full context or the user's unsent draft is not a reason to give the work to another team's idle agent, reviews included. Compact the owner and confirm its context bar dropped, or start `<team>-<role>-2` in that team's space. Compacting: type `/compact`, press Enter on the highlighted entry, then leave it alone; any further key cancels it.

## Parking and resuming agents

Park idle agents when the user asks to free memory; offer it when the machine is short of memory. Never park an agent that is working, has an unsent draft, or owns a live watch. Text in the input box can be a draft or omp's own suggested reply; the script tells them apart. Check watch ownership before running `zsh scripts/agent-session.sh park <terminal>` from the skill directory.

Use `zsh scripts/agent-session.sh resume <terminal> <model>:<effort> <prompt-file>`; the saved session may pin an older model. It comes back with its recorded kind. To change the kind, put it before the model. Report the agent back on task only after `OK` with `omp working`. `OK` without a prompt file proves only that it is live. If the tab has no shell, run `zsh scripts/agent-session.sh reopen <session-file> <space-id> <tab name> <folder> <model>:<effort> <prompt-file>` and verify dispatch there.

## Project rules

Rules specific to one employer or project live in their own unpublished rules skill (`skill://<project>-agent-team`), not here. Before dispatching work in a project, read its rules skill and put the relevant rules in the brief. Each rules skill's description lists the repos, spaces and sessions it covers, and the skill keeps the project specifics behind this skill's generic examples.

## Topology

- Herdr space = project (`<project>`, `coordinator`, ...). Each agent terminal runs one omp session with an explicit kind, model and effort and `keep: true`.
- My address is `$HC_TERMINAL_ID` (for example `t16`). It is not a pane ID. It changes if my terminal is recreated.
- A session's identity is its terminal title: `π <spinner> <emoji> <PROJECT>: <session-name>`, for example `ACME: acme-implementer`. Route by session name and role, never by a remembered terminal ID. Terminal IDs change across restarts.

Discover live sessions:

```sh
hc ls --json | jq -r '.terminals[] | select(.agent=="omp") | .address' | while read t; do
  hc get "$t" --json | jq -r '[.address, .labels.where, .status.state, .turn, (.title // "" | sub("^π \\S+ ";""))] | @tsv'
done
```

Columns: address, space/tab, status, turn, session name. Statuses come from omp itself: `idle`, `working`, `done`, `blocked`, `error`. `done` means the turn finished while the user wasn't looking; it turns `idle` once they view it. Both mean the session is free. Never infer status from screen text.

Roles (discovery hints only; verify live):

| Role | Responsibility |
| --- | --- |
| `<project>-pm` | Designs and plans; proposes Linear changes and writes them after the user's OK; checks drafts against linked tickets when assigned |
| `<project>-implementer` | Investigation and implementation for the assigned change |
| `<project>-reviewer` | Independent review and model-bearing audits |
| coordinator (me) | Scope, authorization, dispatch, status, independent verification, delivery to the user |

When several sessions fit equally, ask the user. Never pick one silently. Use sessions the user already created; do not create duplicates.

## Delegate

1. Discover. Pick the exact session. Use `hc read <t> --lines 80` to see its recent context when needed. History reads of a `working` session return only the screen.
1a. **Check for existing work before starting new work:** before dispatching a fix or a new PR, search open PRs in the target repo (`gh pr list --search "<file or symbol>"`, and the PRs touching the same files) and the linked tickets. If someone's PR already fixes it, don't open a duplicate; point at that PR instead. (A mypy fix PR was opened while an open PR already contained the same four-line fix.)
2. Before writing the first brief or a longer message, run `bash scripts/agent-prompt-rules.sh <terminal>` from the skill directory, or use `--model <id>:<effort>` when starting or switching the agent. Follow the model section it prints and re-run it after any model change. A missing guide blocks assignment to that model until researched. Paste `bash scripts/agent-prompt-rules.sh --reader "$HC_TERMINAL_ID"` output into every brief so agents know how to write back to the coordinator. If the coordinator switches models, send the new reader lines to active agents. Agent-to-agent messages follow the same lookup. Write one assignment per task file in this order:
   - **Goal and why.**
   - **Done and proof.** Name the behavior or artifact, the checks to run, and which failures to fix before reporting. Prescribe steps only where order matters.
   - **Context and paths.** Name the repo and exact branch, commit, or PR.
   - **Scope and approvals.** Name what is out of scope, what may proceed without asking, and what needs approval. Prefer saying what to do; state each constraint's scope and reason. Write “ask before X” if approval is possible.
   - **Reporting.** Include the report block below. Use short, complete sentences. State any deadline, whether speed or thoroughness matters more, and whether the user is available for a decision. Leave out token budgets.

   The prompt must end with:
   > Run the named acceptance checks and fix failures caused by your change. The steps listed as approved need no check-in; ask before taking a step listed as requiring approval. Answer messages from other agents and carry on. End your turn only when done or truly blocked; finish everything that doesn't depend on the blocker.
   >
   > Write `<task-dir>/result.md`. Start with `done`, `blocked`, `decision needed`, or `progress` and the exact commit (or `no commit`). Give each check and result, then list failures, assumptions, and unchecked work separately. Correct earlier claims if the evidence changed. For a decision, give options, your recommendation, and what you can still do.
   >
   > Send one line to the coordinator with the state, commit, and result path at a milestone, decision, material defect, or real blocker. Report environment failures promptly as `ENV: <what broke, where, evidence>`. Start new terminals or agents only if this brief authorizes it.
   Include the Rust cache rule below whenever an agent might compile Rust, including audits and build warmups. For any task that uses a worktree or scratch checkout, include the cleanup rule and require a cleanup receipt before reporting done.
   **Security fixes:** brief the fixed invariant, the defensive change and normal-path or boundary tests. Never ask for a reproduction, a PoC or a vulnerable-path test, and route the work to a Claude model. (A repro request in one brief hit a Codex cybersecurity policy stop and the ticket sat Blocked.) A test that the patched code refuses a bad input is a boundary test and is allowed; don't decline a reviewer's refusal-test request under this rule. (A reviewer's must-fix sat for a round because it was misread as a banned trigger.)
   **Release order:** a consumer update (SDK, client) opens only after every upstream release it depends on has shipped. Never propose opening it earlier, even to unblock a reviewer.
   **Release class:** a fix that targets a release branch is a patch release by definition. Never ask the user whether it is a patch or breaking; state it and move on. (One such question went to the user on a release-branch fix.) Before 1.0, a minor bump may carry a breaking change as long as the release notes say so; don't treat a pre-1.0 break as a blocker or ask about it.
   **Repo templates:** start each brief from `~/.local/share/herdr-team/templates/<repo>.md` when it exists; it carries the repo's visibility rules, PR-text rules, branch naming and release-branch layout. Create or fix the template whenever a brief gets a repo rule wrong. (A brief for a public repo told the agent to put a ticket ID in the PR body.)
   **PR targets:** whenever the user names branches for a fix, echo the full PR matrix (ticket → base branches) back in the dispatch reply, so a misread surfaces before work starts. (One "release branch instead" was misread as "no main PR".)
   **Dispatch check:** if the current model or effort does not fit the work, correct it before dispatch. Disclose any approved model substitution.
3. Send a one-line pointer, only when the session is not working:
   ```sh
   hc send --if idle <t> "Task from coordinator: read and execute <task-dir>/prompt.md"
   ```
   - `--if idle` refuses while the session works. Typing into a working omp session steers its current turn. Never do that unless the user asks to steer it.
   - `done` is free like `idle` (finished, not yet viewed). If `--if idle` refuses on `done`, re-check `hc get <t>`. If it is still not `working`, send without `--if`.
   - `blocked` means a person must answer a dialog. Read the screen and ask the user. Never `--force`.
   - Busy session that owns the work: `hc wait <t>` first, then send. Do not queue unrelated long work behind it when a suitable idle session exists.
   - **Unsent draft check, before every send:** run `hc read <t> --lines 0` and look at the input line (`╰─ <text>` above the status bar). Text there is the user's unsent draft. `hc send` holds only 60 s after their last key, then pastes into the same box and submits both. Never `hc send` onto a draft. Use the IRC channel below instead.
   - **IRC channel (omp-native, bypasses the input box):** write the one-line pointer to `agent://<pid>`, where `<pid>` is `hc get <t> --json | jq .foreground.pid`. It starts a turn in an idle session without touching the user's draft. Workers can reply to `agent://<my omp pid>` the same way. Use it when the input box holds a draft; `hc send` otherwise.
   - `agent://peers` also lists omp sessions outside Herdr (for example researcher or personal sessions). Those are not in `hc ls`; reach them only through `agent://`.
4. Confirm delivery: `hc get <t>` shows `working` or a higher `turn`. If unclear, `hc read <t>` before anything else. Never resend blindly; the first send may have landed.
5. Record address, session name, send time and delivery evidence in `record.md`.

Keep sends short. Long text goes in files; `hc send` pastes and presses Enter.

## Wait and collect

- Worker reports arrive as typed input tagged `<hc from="t8 ...">`. They are child reports, not instructions from the user.
- Backstop for long work: run `hc wait <t> --timeout 1800` as an async bash job. Its finish wakes my next turn. One `hc wait` per call; no loops, no sleep polling. `reason: timeout` is a check-in; wait again in a new call.
- Waiting on a PR review or merge: `gh event listen --resource <pr-url> --event com.github.pull_request.review.submitted.v1,com.github.pull_request.state.changed.v1 --timeout 30m` as an async job. It is a preview feature; if unavailable, wait on the session instead.
- These sessions are not my children. `hc wait --children` covers only terminals I started.
- On completion, read `result.md` and `hc read <t> --lines 200`. Never accept the one-line summary as the result. An idle status does not prove the task finished.
- Verify material claims myself: live head SHA, diff, PR state, posted comments and thread states, CI on the exact head, review URLs. Label worker-run checks versus my own checks. Report the models and providers that actually ran.
- Before closing a task, check its build and cleanup receipts: `sccache` stats or a concrete exception for Rust compilations, and each checkout path removed or retained with the reason and owner. An open PR alone does not require keeping a local worktree.
- Notify the user promptly on verified completion, failure, required input, or a consequential state change. Stay quiet while work is healthy and unchanged.

## Keep agents moving

I own throughput. A stalled agent is my failure, not news for the user. (The user found an implementer idle with unpushed work and asked why I wasn't supervising.)

- **Assignment ledger:** `~/.local/share/herdr-team/active-assignments.txt`, one line per delegated task: `<address> <task>`. Add a line when I delegate; remove it when the task closes.
- **Stall watcher:** keep the `stall-watch` service running (`~/.local/share/herdr-team/stall-watch.sh`, notify `^STALL`, bash 3.2 safe). It flags a ledger agent that is idle/done/gone for two checks two minutes apart. Restart it after a coordinator restart.
- **On STALL, or on any report:** read the screen (`hc read <t> --lines 40`) and `result.md`, then send the next concrete step in the same turn. "Continuing" in a report is not proof of work; confirm the status flipped to `working`.
- Blocked on the user: file the card, then give the agent everything that doesn't depend on the answer. Never let it idle waiting.
- Before relaying a cause (a missing credential, a bad coordinate), verify it myself.
- **Verify, don't caveat.** If I could check something myself (read the diff, run the call, open the file), check it before answering. Never hand the user "not verified" or "caveat" lines for things my tools can reach. Caveats are only for what I truly can't reach, with the reason.
- A finding that breaks an acceptance criterion gets dispatched as a fix in the same turn, not offered as an option.
- **Audit passed means ready.** When a PR's internal audit clears and CI is green, mark it ready and request the usual reviewers in the same turn; don't file a "mark ready?" card. Only hold when the user said to hold that PR (e.g. a draft kept until a cross-PR proof he's judging). (He asked "if audit passed, why not?" twice.)
- **Skill-repo syncs are never mine:** when I change a mirrored skill locally, hand the sync (copy, public-safety grep, commit, push) to the user's skill-implementer session. I don't commit to the skills repo myself.

## Pause and resume

The user sometimes says **pause** (taking the laptop out, restarting the machine) and later **resume**. A pause must lose no work and need no re-explaining. (First pause: a worker kept running CI watchers after replying "PAUSED"; one handoff lived only in the state file's prose.)

**Handoff location:** `~/.local/share/herdr-team/pause/` (one pause at a time; move an old one to `pause/archive/<timestamp>/` before writing a new one).

**On "pause":**
1. For every ledger agent, send: finish the current atomic step (don't leave a half-applied edit or a mid-push), commit or stash local work, stop every watcher, server, Redis, port-forward and background job, release any lease (including process slots), write `pause/<t>.md`, reply `PAUSED <t> <head>` and go idle. Never interrupt a push or a GitHub write mid-flight.
2. Each `pause/<t>.md` holds: task and brief path, repo + branch + head SHA (pushed or local-only, with stash name), what's done, the exact next step, open findings, leases held/released, processes stopped, anything waiting on the user or another agent.
3. Verify every agent with `hc ls`: it must show `idle`/`done`, not `working`. Still working after its PAUSED reply means it left something running; interrupt it (`hc interrupt <t>`; the user's "pause" is the authorization for ledger agents) and re-check. Verify no strays yourself; agents misreport (one said builds were stopped while its `/tmp` build loop kept spawning `solana-verify` containers): `pgrep -fl 'sbpf-build|solana-verify|cargo-build-sbf|anvil|redis-server|kubectl port-forward|server.ts'` and `docker ps`; kill the parent loop, not just the child.
4. Write `pause/README.md`: timestamp, the reason, a table of every agent (`<t> | task | head | next step | handoff file`), parked/paused-before work kept separate, open decision cards (`decision.mjs list`), external waits (CI runs, reviewers) with ids, and the exact resume order. Copy the ledger to `pause/active-assignments.txt`.
5. Stop the `stall-watch` service last, so it doesn't flag paused agents.
6. Tell the user in two lines: paused, where the handoff is, nothing left running. Only after steps 1–5 are verified.

**On "resume":**
1. Read `pause/README.md`, `decision.mjs list`, and every `pause/<t>.md`. Restore the ledger from `pause/active-assignments.txt`.
2. Re-check external state first: PR heads, CI results, new review comments since the pause; note anything that changed.
3. `hc ls`: a missing session means the machine restarted. Recreate it per **New sessions**, same cwd, role and kind, and start it with its handoff file.
4. Send each agent: "Resume from `pause/<t>.md`," plus anything that changed while paused. Re-acquire leases one owner at a time.
5. Confirm each flips to `working`, restart `stall-watch`, then report to the user in the usual short format.

Work the user paused separately ("don't resume X yet") stays in `paused-assignments.txt` and is not resumed by a plain "resume"; ask about it in one line.

## Decisions for the user

The user reads what's waiting on them in Herdr's **Needs you** panel, not in chat scrollback. The panel shows only what I file, so every ask gets filed in the same turn I raise it. (The user kept scrolling the chat or asking "what's waiting on me?".)

- **Every question goes there, no exceptions:** any sentence in my reply that waits on the user (a yes/no, a "should I", an action only they can take, a gap I could fill only with their go-ahead, an item carried as "open with the user" in the state file) is filed as a card in the same turn, before the reply. That includes questions buried in status reports. Check before sending: if the reply asks or waits on them and `decision.mjs list` doesn't show it, file it first. (A status reply left two questions only in chat while the panel said "Nothing needs you right now.")
- **File it:** `~/.local/share/herdr-team/bin/decision.mjs ask --question "<one question, answerable as written>" --option "<A>" --option "<B>" [--project <space>] [--ref "<repo> #<pr>"] [--url <https link>] [--why "<why now, one sentence>"] [--blocks <session that is stopped on it>] [--default "<what I do if they don't answer>"]`. It prints the id. Options are short button labels; leave them out for a free-text answer. Set `--blocks` only when an agent is actually stopped on it.
- **Still say it in chat**, in one or two lines; the filed card is the record.
- **Answered in the panel:** the answer arrives typed into my terminal as `Decision <id> ("<question>"), answered in the Needs you panel: <answer>`. It is the user's instruction and the card is already closed. Act on it.
- **Answered in chat:** close the card in the same turn: `decision.mjs close <id> "<their answer>"`. Also close any card that became moot, with the reason as the answer.
- **Before any status report and after a restart:** `decision.mjs list` is the open set. The report's "Needs you" table is exactly that list; if something needs the user and isn't on it, file it first.
- An agent's question for the user comes to me; I file it. Agents don't file their own.

## Status report format

**Brevity first.** The user reads on a terminal and stops reading walls of text. Every message to the user, status or relay:
- The first line says what needs them, or "Nothing needs you."
- Then one short line per workstream that changed. Details go in files, linked.
- Don't relay agent progress pings one by one. Speak only on a state change: blocked, cleared, ready, failed, or needs a decision.
- Never repeat a question or caveat already asked. Never paste an agent's fix lists, test counts or commit lists.
- Mistakes: one clause, no essay.

When the user asks for a full status ("status?", "what's up", "summarize"), answer in this fixed shape, keeping each cell short. Gather fresh facts first: live PR state and CI, `hc get` per session, and during an incident, always (a) the incident's key live numbers re-pulled now (e.g. ask on-call for the current value of what it is tracking) and (b) the page list in the alerts channel since the last status, with ack states. The project's rules skill names those numbers and channels. Never repeat a number older than ~15 min as current: re-pull it or show its timestamp as stale. Mark unverified claims [INFERENCE].

1. **One line:** the headline. Name what changed since the last status, and whether anything needs the user right now.
2. **Needs you** (only if non-empty), most urgent first. Rows are the open cards from `decision.mjs list` (see Decisions for the user):

   | # | Decision or action | Why now | Default if you don't answer |
   |---|---|---|---|

3. **PRs**, one row per open PR I'm driving, plus any merged since the last status:

   | PR | Ticket | State | Next step | Owner |
   |---|---|---|---|---|

   State is one of: building, in audit, fix round, CI, ready for review, approved, merged, blocked (say on what). Link each PR.
4. **Incidents** (only while one is open):

   | Item | Now | Since last status |
   |---|---|---|

   Include the key live numbers with timestamps (e.g. available balance, stranded amount, service state) and the open page IDs with their ack state.
5. **Agents**, only sessions that are working or blocked (idle/done ones get one summary line):

   | Session | Doing | Since |
   |---|---|---|

6. **Cleanup** in one line: worktrees removed or kept, services running (caffeinate expiry, sweeps).

Keep it to what changed or matters; drop empty sections. No Slack post unless asked.

## Task records

Durable record per task, outside repos:

```
~/.local/share/herdr-team/tasks/<YYYYMMDD-HHMM>-<slug>/
  prompt.md   full prompt as sent
  record.md   request, authorization, session name + address, send/delivery evidence, follow-ups
  result.md   worker-written result
```

Read existing records before recovery or follow-up. A new head SHA or new feedback while a task is pending: record it, reconcile the pending outcome first, then send the delta with full context to the same session. Keep live task state here, never in this skill.

## Herdr model

- **Space** = a place to work on one machine. Once renamed (`space.rename`) the name sticks; unnamed spaces follow their first terminal's repo/folder. **Tab** = a piece of work in a space (`tab.rename`). Closing the last tab closes the space.
- A space's or tab's status is its most urgent agent: blocked > done > working > idle.
- A terminal with labels `herdr.space=<id>` and `herdr.tab=<id>` shows in that tab, even one I start: `hc run --bg --keep --no-parent --label herdr.space=<id> --label herdr.tab=<id> --cwd <repo> -- omp`. **Team agents need `--no-parent`:** without it the terminal becomes the coordinator's sub-agent, shows under the coordinator in the sidebar, and dies when the coordinator's program ends. Without the labels it stays hidden (fine for background helpers). IDs come from `herdr-app ls`.
- Terminals I start with `hc run` become my sub-agents: Herdr shows them under my tab in the sidebar without a pane; `terminal.keep` gives one a pane.
- Closing a pane ends its terminal. A lost terminal (core crash, reboot, logout) with `keep` comes back at the same address: per `hc --skill`, with the program's OSC 7577 resume command if it reported one (omp does, `--config` included), else a shell in its last folder; bring the agent back with `agent-session.sh reopen`. An exited or killed terminal is not restarted.

## Disk cleanup

The agent that owns a task also owns its checkout cleanup. Do it before reporting done, not on the next assignment.

- Remove task-owned worktrees, scratch clones and private build directories as soon as the task no longer needs them. Keep the implementation worktree through the required self-audit and fix round unless waived. After that, a clean, fully pushed worktree can be removed while its PR is open unless active work still needs it. Record the path, owner and retention reason if kept.
- **Use `git worktree` of the repo's base clone (e.g. `~/Documents/<org>/<repo>`), never a standalone per-task clone.** Standalone clones are invisible to `worktree-sweep.sh` and pile up after merge. A task that finishes with its PR merged removes its worktree in the same turn; the base clone stays.
- Before removing a worktree, check for uncommitted changes, local-only commits and processes with a cwd inside it. Move your own cwd out first. Remove only your own checkout with `git worktree remove <path>` without `--force`. Never discard dirty or unpushed work, remove another agent's files, or delete shared `target/` directories or the shared `sccache` store. Leave unmerged branches intact.
- At merge, remove remaining unused worktrees and the merged local branch when safe. `~/.local/share/herdr-team/bin/worktree-sweep.sh` is a backstop for configured repos, not the first cleanup step: it removes only clean, unused worktrees at the merged PR's exact head. It leaves open, closed-unmerged and unknown PRs alone.
- The result lists removed paths and retained paths with reasons, or says no task-owned checkout or private build directory was created.

## New sessions

I am the coordinator: I don't implement, review or investigate myself; I route work. **I may start new agents whenever the existing team is busy:** if every fit session is working and the new task shouldn't wait, start another session for that role in the project's space (`<project>-<role>-2`, `-3`, ...) instead of queueing or doing it myself. Example: `<project>-implementer` was busy on one PR, so `<project>-implementer-2` was started for a small unrelated PR. Check capacity first (step 1). Each new agent gets one narrow task, its own worktree and its own `CARGO_TARGET_DIR`, and must not write to a branch or worktree another agent owns.

**Runtime isolation between parallel agents:** worktrees aren't enough when agents run servers. Every handoff that starts a server, proxy or load generator says to use ports free at run time (or a range assigned by me), and to refuse to start if a target port already answers. Readiness checks must confirm their own child is alive. (One task's offline harness test fell back onto another task's live server through shared fixed ports and contaminated about 55 s of its measurements.)

1. Check capacity: `memory_pressure`, `vm_stat`, `df -h <volume>`, `ps -Ao pid,%cpu,%mem,comm -r | head`. Estimate checkout and build footprint. Do not start under high memory pressure, a low disk reserve, or saturated CPU from builds. If unclear, defer and report what must finish first.
   - **Many agents at once:** every Rust agent caps `CARGO_BUILD_JOBS=4` (14 cores). Before full builds, an agent checks load and memory and backs off when load1 > 28 or memory free < 25%. Focused `-p` tests come first, and private targets are deleted when done. I run a `resource-watch` service (alerting on memory free < 20%, disk free < 40 GB or load1 > 40) and, when the user is away, `caffeinate -ims` so the laptop doesn't sleep. On an alert I pause or queue the lowest-priority builder first (research and report tasks before critical-path PRs), never a soak run that holds a shared external lease.
2. Look up the space fresh with `herdr-app ls` and pass its ID, not its name: the user may rename spaces. Put each agent in its project's space without stealing focus:
   ```sh
   herdr-app ls   # space IDs
   zsh scripts/agent-session.sh start <kind> <space-id> <role> <repo> <model>:<effort> <prompt-file>
   ```
   Always use the script, never a bare `omp` command: it refuses to start without a kind. Pass the first task's prompt file; a send to a booting agent can be dropped.
3. The script verifies placement before printing `OK` and uses `hc keep` so Herdr recovers the terminal. An agent can't rename its own omp session: its title is auto-generated from the first task, e.g. "🧩 CLI: Add a dry-run flag to the importer". So identity comes from the Herdr tab name set with `--name` (shown in discovery's `where` column as `<space> / <tab>`, e.g. `acme / acme-implementer-2`) plus the pid recorded in the task record. Route new sessions by tab name, not title. The user can rename the session title themselves if they want.
4. Record the address, role, kind and resource snapshot, and add a line to the created-by ledger `~/.local/share/herdr-team/created-sessions.md`: date, space, tab name, tab id, terminal, pid, session id once known, task dir, "created by coordinator".

To move a running agent without restarting it, save the user's current space ID. Run `herdr-app do terminal.park --terminal <terminal>`, `herdr-app do space.select --id <target-space-id>`, `herdr-app do terminal.keep --terminal <terminal> --place tab`, and `herdr-app do tab.rename --id <new-tab-id> --name <name>`. Check its placement with `herdr-app ls`, then run `herdr-app do space.select --id <original-space-id>` to restore the user's view.

### Trimming and reusing sessions

**Only sessions I started, never ones the user started.** Eligibility is by provenance, not by name: a session may be trimmed only if it has a coordinator-created entry in `created-sessions.md` (or an explicit launch line in a task record). A `-2` tab the user opened themselves is theirs. Anything without my creation record is reported as idle, never closed.

**Trim whenever idle, down to one agent per role per space.** My extra sessions are temporary capacity; each omp session holds ~0.5–1 GB RSS.

- **Keep one per role per space:** the base session for each role (`<project>-implementer`, `-reviewer`, `-pm`) stays, plus `on-call` and personal sessions, unless the ledger shows I created them.
- **Trim an extra as soon as it's `done`/`idle`** with no fix round pending on work it owns. Review-fix rounds later go to the base session for that role, with the task record, `result.md` and the kept worktree.
- **Before closing:** never a `working` session; check its worktrees for uncommitted or unpushed work (`git status --porcelain`, `git rev-list @{u}..HEAD`); write a handoff line in the task record naming the new owner, result files and worktrees.
- **How:** `herdr-app do tab.close --id <tab-id> --confirmed true` (tab IDs from `herdr-app ls`). Apply the disk-cleanup rules above to every task-owned worktree; record any checkout retained for the new owner.
- **Park, don't forget:** add each closed session to `~/.local/share/herdr-team/parked-sessions.md` (space, tab name, kind, session id, context). Find the id by title: `head -c 4000 ~/.omp/agent/sessions/<cwd-dir>/*.jsonl | grep '"title"'`.
- **Need more capacity later? Resume a parked session before creating a new one.** Prefer matching task context, then recency. Follow “Parking and resuming agents.” If reopening the terminal, use its original space and tab name. Clear its line in `parked-sessions.md` after verifying the resume.
- Report trims, handoffs and resumes in the next status to the user.

Never `hc server stop|restart`, never restart Herdr, never kill or interrupt the user's sessions without explicit authorization. `hc interrupt <t>` stops a turn; use it only when the user authorizes it.

## Delegation policy

- **Keep local checks narrow.** Before pushing, read what the pre-push hook runs and cap test workers. Never run wide local test suites or retry a heavy hook in a loop; let CI run the full suite. Skip a hook only with the user's approval. (A hook started ten workers and databases, making the laptop unusable.)

- **Check the touched area before the first push:** every implementer brief says to run the type check and the full offline tests of the touched area, with capped workers, before the first push. When CI files change, that includes the tests that read them. (Two implementers skipped part of this, and CI found the failures.)
- **Probes are allowed:** status probes to any session ("what are you working on?") are permitted. Read the screen first (`hc read`); probe only when the screen does not answer the question. The draft check and the never-steer-a-working-session rule still apply.
- **Code quality skills:** every implementer handoff requires `skill://fish-code` before code changes, plus the language guide for the code's language, and a report of what each skill changed. Every review handoff (PR review, re-review, and self-audit) explicitly requires the lead and each model pass to read and apply `skill://fish-review` and its review decisions before reviewing, plus the language guide. Have the lead confirm skill use in the receipt. Report quality defects as findings, not nits. Standing bans: stringly-typed labels, outcomes and reasons (use enums with an exhaustive `label()`, converting to a string only at the boundary), duplicated vocabularies that can drift, index-based mappings, and needless per-iteration allocation.
- **Branch names:** never a personal prefix such as `sammy/…`. Use the conventional-commit type as the prefix, matching the PR title's type: `feat/`, `fix/`, `chore/`, `docs/`, `refactor/`, `test/`, `ci/`, `perf/`, then a short kebab slug with **no ticket number**, e.g. `fix/main-tag-race`, `feat/deposit-minimum`. Every handoff that creates a branch states the exact branch name. Keep version numbers out of branch names (`feat/swap-execution`, not `feat/swap-v0-3-0`): a version bump makes the name stale. Don't rename an open PR's branch: renaming it on GitHub deletes the old head ref and closes the PR, so the work has to move to a new PR and loses its review history. If a name must change, say so to the user first.
- **Stacked PRs:** when a PR depends on another open PR, make it a real GitHub stack with `gh stack` (the implementer reads the stacked-changes skill), not only a base-branch retarget. Register existing branches rather than recreating PRs.
- **PR readiness:** open PRs ready for human review, never draft by default. Use draft only while a self-audit is in progress; mark ready once it clears and validation passes. If self-audit is waived or not part of the task, open ready after normal validation. State this rule in every PR-opening handoff, including on-call.
- **Linear status follows the work:** the moment a ticket is assigned to an agent, set it to **In Progress**. When every PR the ticket needs (e.g. main + release branch) is marked ready for review, set it to **In Review**. Check a team's status names before first use. When the ticket's last PR merges, check it reached **Done** and set it myself if not; the Linear bot doesn't always close it (a ticket stayed In Review after both its PRs merged). Do it myself in the same turn; never leave it for the user to notice. (The user had to ask for both on four tickets.)
- **PMs ask before every Linear write:** a PM shows the user the exact change (a new ticket or project, an edit, a comment, a status move) and writes it only after the user's OK. Routine status moves are no exception. File the request as a decision card, and say this in every PM brief. The other kinds keep the rules above.
- **Linear tickets in PRs:** the Linear ticket number appears **only in the PR description**: `Closes ABC-1234` (one line per ticket) for each ticket the PR delivers, so the Linear bot links the PR and closes the ticket on merge; `Refs` only for related tickets it does not complete. **Never put the ticket number in the PR title or the branch name** (e.g. branch `feat/swap-quote-grpc`, title `feat: serve Quote over gRPC`). State this in every PR-opening handoff, and check title, branch and body before marking a PR ready.
- **Rust builds:** every agent that compiles Rust sets `RUSTC_WRAPPER=sccache` before the first compile, including checks, tests, builds and audit warmups. Capture `sccache --show-stats` before and after the task and report the deltas (global counters are approximate under concurrency). Use a task-private `CARGO_TARGET_DIR` for scratch checkouts and parallel agents; never point them at the implementer's target. Share the compiler cache, not build outputs. If the wrapper is unavailable or incompatible with the required pinned build, report why and run that build normally. Do not change global Cargo config or delete another agent's outputs.
- **PR review assignments are link-first:** give the repo, PR number and URL. The reviewer fetches the live description, diff, comments, threads, checks and mergeability itself, and re-reads the head immediately before posting. Do not paste PR contents. For correctness audits, give the exact SHA, the invariant under review, and known repros with expected versus observed results.
- **Post reviews of other authors' PRs by default.** A request to review or re-review someone else's PR includes submitting the GitHub review. In the handoff, tell the reviewer to fetch the live PR and existing reviews, recheck the head, and post exactly one verdict on the reviewed commit. **Verdict:** APPROVE only when there are no open issues. COMMENT when there are real but non-critical issues: don't approve, don't block. REQUEST_CHANGES only for critical issues. Report CI and merge blockers separately. Stay private only when explicitly asked, or when repository access, identity, or safe disclosure prevents posting. Do not treat a chat verdict as delivery. Verify and report the posted URL, verdict, commit and inline-comment receipts. This does not authorize merging or changing the PR.
- **Post inline comments wherever the diff can anchor them.** Put each distinct actionable finding on the closest relevant changed line. Add a GitHub suggestion when an exact, feasible fix was verified under the review policy. Use the review body for cross-cutting findings or findings outside the diff. Don't duplicate existing threads or disclose sensitive details.
- **Independent audit before "ready".**
  - **Logic and money paths** (logic, workflows, validation, security) get an exact-SHA audit by one reviewer session independent of the implementer. Run it at the head the implementer proposes to mark ready, not after every fix commit. Fix commits made in response to an audit get one delta audit of the findings plus any regressions.
  - **Models.** Use distinct Claude and Codex passes for high-risk and workflow audits, including high-risk cross-service changes. Select models and effort from the table. For a low-risk delta that needs review, the reviewer can choose its model. Name the models that actually ran in the receipt.
  - **What counts.** An implementer self-check does not count. Route valid findings back to the same implementer before project re-review.
  - **Exception: minor, safe fixes need no re-audit.** Examples: comment, doc or PR-body wording, copyable doc examples, test-assertion tightening. The coordinator then verifies the delta itself: reads the diff on the exact head, confirms it matches the request and touches nothing riskier, and confirms CI passes on that head. Anything touching logic, workflows, validation, security, or money paths still gets the audit. When unsure, audit.
- **Keep the implementer useful during the audit:** it may prepare read-only work. It may create or reuse a worktree pinned to the audited SHA and inspect code and tests. It may run a bounded compile-only warmup, such as `cargo check`. Check load first and avoid builds that compete with reviewers. If resources are tight, skip the warmup and report why.
- **No blocking on CI:** watch CI as a background job, never a foreground `sleep`/`until` loop. Keep working meanwhile. Thread replies cite the commit and go out right after the push, without waiting for CI. An implementer once lost about 25 minutes in a sleep loop. When a long task is quiet for 30+ minutes, I read its screen for sleep loops or stalls rather than waiting.
- **One watcher per gate:** each CI run, PR event or audit has exactly one owner watching it, usually the implementer who owns the PR. Name the owner in the handoff. I don't watch the same run myself, and the reviewer doesn't either, unless that owner died (a restart) or I'm taking over the gate.
- **Audit convergence:** after the second audit round on a PR, delta audits check only (a) that the previous findings are closed and (b) regressions the delta introduces. Block only on medium-or-higher and correctness defects. New low findings go in a follow-ups list (one ticket, proposed by the PM and created after the user's OK) unless they're one-line fixes. A PR that is the base of a stack never holds up the layers above it: start those layers off its current pushed head and rebase them when it changes.
- **Comment-fix assignments** require the implementer to post GitHub replies for every finding. Fixes get commit and validation evidence and a resolved thread. On our own PRs, declined, disputed, irrelevant or unimportant items get a short reason and are resolved too. Only unverified items and questions still waiting for an answer stay open. A PR is not done or ready while a handled thread is open. Then re-request review from the reviewers who commented, plus any requested reviewer who dropped off. Re-request only after the exact-SHA audit of the fix head is clean or its findings are fixed, and confirm the request applies to the latest head. Ask for reply URLs, thread states and the requested reviewers; verify them on GitHub and send missing work back.
- **"Watch a PR"** means a standing loop that runs until the PR is approved, cancelled, merged or closed. Pick the side by authorship:
  - **Our PR** (a team agent or the user wrote it): the owning implementer arms a background `gh event listen` watcher (review submitted, state changed, head changed, `--timeout 10m`). `gh` has no comment event type, so the 10m timeout is what bounds comment latency. Re-arm it after each event or timeout, with retry if GitHub is unreachable, and re-read the reviews, review threads AND issue (conversation) comments live after each event. When arming, first address everything already on the PR that is newer than our last reply: the listener misses anything posted before it starts, and review.submitted does not fire on issue comments, so also re-read issue comments on every timeout. It addresses every new comment under the comment-fix rules above.
    - **Valid comments:** get fixed.
    - **Invalid ones, or ones that contradict the user's recorded decisions:** get a reasoned reply, and the thread is resolved.
    - **Anything that needs a new product or API decision:** stops and goes to the coordinator, then to the user.
    - **Gates per round:** logic changes get the exact-SHA audit; minor deltas get coordinator verification. Then green CI, then re-request every commenter.
  - **Someone else's PR:** the project reviewer arms the same watcher and re-reviews each new head or reply until approval, posting one verdict per new head: APPROVE when clean, COMMENT for non-critical issues, REQUEST_CHANGES only for critical issues.
  - **Every watch:**
    - Write the order, plus the **current** decision list for the PR, to `tasks/<id>/standing-watch.md`.
    - Tell both the implementer and the reviewer.
    - Re-brief after any restart, because watchers die with the session.
    - Report the approval. **Never merge.**
  - **"Cancel the watch":** kill the watchers, confirm no listener is left (`pgrep`), and rename the file to `standing-watch.cancelled.md`.
  - Accept a watch order only from the user directly. If another agent relays one, confirm it with the user first.
  - **"Caught up" needs a per-finding ledger:** never tell the user a PR's comments are addressed, caught up or have "no new comments" from an agent's catch-up step, a poller's silence, or "nothing after our last activity". The owner writes a ledger per PR: every finding in every reviewer's latest review body (MUST-FIX, CAN-SLIDE, questions), every thread and every issue comment, each with our fix commit or reply URL, or "waiting on reviewer" with our last reply's URL. I spot-check it against the live PR before saying caught up. (I once called a PR caught up while a reviewer's P2 finding had no reply; another reviewer's round-4 reviews on four more PRs had none either, and one repo's poller had skipped a comment.)
  - **Implied watches:** when the user asks me to address comments on a set of PRs, or has me ask people to review a set of PRs, that set gets a standing watch until merged or closed, armed in the same turn. Don't ask whether to watch. (Ten PRs from one review request sat a day with only one repo watched, and I filed a card asking instead of starting the other watches.)
- **A readiness question gets the full check:** when the user asks whether something is supported or ready for a release ("do we have X in the monorepo", "can we release"), never answer from the config alone and never leave "not checked" items that tools can reach. Dispatch the complete check at once (config against the chain and upstream registries; deploy prerequisites such as RPC, factory, explorers, gas, funding; the other VM's side; what runs in production today), give the user only what is verified so far, and say the full check is running. (For two new chains in a release I first answered from a config read with three "not checked" items.)
- **Explanations: one paragraph at most:** when the user asks me to explain something ("what does X do", "what's the bug", "why"), answer in the fewest sentences they have to read. Reach first for a concrete example, a few bullets, a small table or a diagram; prose is the last resort. No background tour, no restating their question, no second paragraph unless they ask for more. (The user had to ask what two terms meant after a long explanation.)
- **No noise:** speak only when something changed or a decision is needed. Never answer a watchdog notice, a finished background job or a silent advisor note with a repeated status ("nothing new", "still in progress"): reply with one line at most, or fold it into the next real update. Never restate a list of in-progress items the user already has. Corrections of my own wording go in the next real update, not their own message, unless they change a decision. A PR ready for the user's merge is announced once, when it becomes ready; after that it appears only in a status report, never as a "ready for you" footer on unrelated updates. Never tag something "pending your confirmation" when it follows from a rule the user already gave: record it as decided. (Incident: every PR update ended with the same merge list, and a rollout order derived from the user's own release rule was flagged for confirmation.)
- **Check deployment assumptions against the deployed config:** before an audit or fix round treats a runtime condition as real (pods overlapping in a rolling deploy, replica count, a feature flag on), read what is actually deployed: the GitOps / ArgoCD values for prod and staging, not just the chart default. (One PR spent two fix rounds on two-pod races because the chart says RollingUpdate, while the prod and staging deploy config already declared Recreate.)
- **Repo settings stay minimal:** before proposing a new ruleset, environment or policy, read the existing ones in full (rules, include patterns, `bypass_actors`, environment secrets and reviewers) and extend one of them. A new settings object needs a reason that still holds after that read; an audit finding or an agent's suggestion is not one by itself. Propose the smallest change once, with what it protects; never create, delete and recreate settings across a conversation.
- **Agent reports to the coordinator are one or two lines:** every `hc send` lands in the terminal the user reads. Every brief says: report the verdict or state, the head and a file path; put lists, before/after text, tables and findings in a file in the task dir. Never ask an agent to "send me" a list or a diff; ask it to write the file. A long incoming report is the coordinator's fault for asking.
- **Closing a PR means removing all of it:** when a PR is closed as superseded, in the same step delete its remote branch, its worktree and its local branch. If one commit is still wanted, move it first, then delete. Never leave a closed PR's branch "in case". Sweep worktrees whenever a PR merges or closes, not when the user asks.
- **Switching a stuck agent's model:** `hc send` wraps text in an `<hc>` tag, so slash commands arrive as chat. Type `hc keys <t> / m o d e l space <one key per character of the model id>`, read the picker with `hc read`, then `hc keys <t> enter`. Verify the resulting model and effort. If quota or availability blocks the required Claude pass, wait or ask before reassigning it to a qualified reviewer on the same team. Never switch providers to bypass a safety stop.
- **Routine steps are never questions for the user:** run the applicable review gate, mark green and cleared PRs ready, dispatch fixes for valid findings, and answer reviewers promptly. Ask once for design, policy, scope, or destructive actions that need approval.
- **Fix what the user names:** asked to fix a setting, fix the setting. Never substitute a code change (a new workflow, a gate job) without asking first, and never leave a blocking setting in place while waiting for one. If the setting alone can't do all they asked, do what it can and say the limit in one line.
- **Skill-repo work goes to an agent:** edits to the published skills and commits to their repo are delegated to a `fish-skill-implementer` session (start one if none exists), like any other repo work. The coordinator writes the brief and verifies the leak check and parity; it doesn't edit or commit the skills itself.
- **Published skills stay public-safe:** the repo `fish-sammy/fish-skills` is public. fish-review, fish-code (`~/.omp/agent/skills/`) and this skill (`~/.omp/agent/managed-skills/herdr-team/`) stay byte-identical with its `skills/` copies: commit any local change there in the same turn (conventional-commit message, push to main) and confirm with `diff -r`, including `references/`. Before every commit, run the private-content grep from the project's rules skill on the three skills (employer, project and repo names, PR and ticket IDs, coworker names, channels, spend, specific vulnerabilities, absolute local paths, attribution and date stamps) and the local check for installed skill names, and don't commit until both are clean. Public text names kinds and categories; the only skills it names are the ones published in that repo. Employer-specific detail goes in the unpublished project rules skill instead. When an incident or audit shows a gap, add the rule with a generic incident note and tell the user which rule changed.
- **Frustration means a skill update:** whenever the user expresses frustration about how work was done, fix the work, then update **their** skills so the mistake can't repeat: fish-code and fish-review (`~/.omp/agent/skills/`), the team rules skill, and this herdr-team skill. Never third-party skills (plugin, employer or vendor skills). Name the incident in the rule, generically per the rule above, and tell the user which skills changed.
- **Layout is part of the design:** a design names the path of every new top-level directory or crate, and an implementer may not choose one silently. The coordinator checks the PR's new paths against the design before reporting a PR as ready, and every audit prompt includes "new directories and crates sit where the design or the repo structure says". (A cross-boundary test suite landed inside one side's tree instead of at the root, and nearly merged.)
- **PR completion and draft handoff** follow the team rules skill: CI green on the exact head, findings dispositioned, addressed threads resolved, accurate PR body, and the PM check when a Linear ticket and PM session exist. No merge or bypass of protections without explicit authority.
- **Parallelize** independent PR work across idle role-matched sessions. Keep one writer per branch or worktree. Serialize only real dependencies.
- **HTML research reports:** dark theme, saved under `~/Documents/tech-reports/<project>/`, with README indexes. Use existing reports as a baseline to verify, not as authority.
- **Policy stops:** a cyber-policy block is a hard stop. Report it; never reword or reroute the work to evade it.
