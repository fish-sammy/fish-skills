#!/bin/zsh
# Park idle omp agents to free memory, and bring them back in the same tab.
#   agent-session.sh park <terminal>...
#   agent-session.sh resume <terminal> [kind|none] <model> [task prompt file]
# park refuses a working agent and one with unsent text in its input box.
# resume exits 0 only when omp is live, and working on the task when one is given.
# <kind> picks the skill set from kinds/<kind>.yml (built by kind-config.sh); none or no kind = every skill.
set -u
M=~/.local/share/herdr-team/parked-agents.tsv
K=~/.local/share/herdr-team/kinds
state() { hc get "$1" --json | jq -r '[.foreground.name // "none", .status.state // "none"] | join(" ")'; }

park() {
  local t=$1 j pid file draft screen
  j=$(hc get "$t" --json) || return 1
  t=$(jq -er '.address | select(test("^t[[:alnum:]]+$"))' <<<"$j") || return 1
  case "$(state "$t")" in "omp idle"|"omp done") ;; *) echo "SKIPPED $t: not idle"; return 1;; esac
  [ "$t" != "${HC_TERMINAL_ID:-}" ] || { echo "SKIPPED $t: this is the caller"; return 1; }
  screen=$(hc read "$t" --lines 0) || return 1
  draft=$(printf '%s\n' "$screen" | grep '╰─' | tail -1)
  [ -n "$draft" ] || { echo "SKIPPED $t: cannot verify input box"; return 1; }
  draft=$(sed 's/.*╰─//; s/[[:space:]]//g' <<<"$draft")
  [ -z "$draft" ] || { echo "SKIPPED $t: unsent text in its input box"; return 1; }
  pid=$(jq -er '.foreground.pid | select(type == "number" and . > 1 and floor == .)' <<<"$j") || return 1
  # A forked session names its source on the command line, not its own file.
  file=$(jq -r '.foreground.argv // [] | if index("--fork") then empty else [.[] | select(endswith(".jsonl"))][0] // empty end' <<<"$j")
  [ -n "$file" ] || file=$(lsof -p "$pid" -Fn 2>/dev/null | sed -n 's/^n\(.*\/agent\/sessions\/[^/]*\/[^/]*\.jsonl\)$/\1/p' | head -1)
  [ -s "$file" ] || { echo "SKIPPED $t: no saved session found"; return 1; }
  touch "$M" || return 1
  awk -F'\t' -v t="$t" '$1 != t' "$M" > "$M.tmp" || return 1
  jq -r --arg f "$file" '[.address, (.title // "" | sub("^π \\S+ "; "")), .cwd, .foreground.pid, $f] | @tsv' <<<"$j" >> "$M.tmp" || return 1
  mv "$M.tmp" "$M" || return 1
  j=$(hc get "$t" --json) || return 1
  jq -e --argjson pid "$pid" '.foreground.pid == $pid and .foreground.name == "omp" and (.status.state == "idle" or .status.state == "done")' <<<"$j" >/dev/null || return 1
  kill -TERM "$pid" || return 1
  for i in {1..10}; do sleep 1; ps -p "$pid" >/dev/null || { echo "PARKED $t"; return 0; }; done
  echo "FAILED $t: pid $pid still running"; return 1
}

resume() {
  local t=$1 kind=none model task file s r
  local -a config=() run
  shift
  # Without a kind, only a model and maybe a task file follow. Anything else is a kind, so a typo still fails.
  if [ "$1" = none ] || [ -s "$K/$1.yml" ] || [ $# -gt 2 ] || { [ $# -eq 2 ] && [ ! -s "$2" ]; }; then
    kind=$1; shift
  else
    echo "No kind set for $t: it lists every skill"
  fi
  model=${1:-} task=${2:-}
  file=$(awk -F'\t' -v t="$t" '$1==t {print $5}' "$M" | tail -1)
  [ -n "$model" ] && [ -s "$file" ] || { echo "FAILED $t: need a model and a saved session in $M"; return 1; }
  [ -z "$task" ] || [ -s "$task" ] || { echo "FAILED $t: no task file $task"; return 1; }
  if [ "$kind" != none ]; then
    [ -s "$K/$kind.yml" ] || { echo "FAILED $t: no kind file $K/$kind.yml"; return 1; }
    config=(--config "$K/$kind.yml")
  fi
  [ "$(hc get "$t" --json | jq -r .foreground.name)" = zsh ] || { echo "FAILED $t: no shell in the tab ($(state "$t")); start it in a new one"; return 1; }
  run=(omp --resume "$file" "${config[@]}" --model "$model")
  s=$(mktemp /tmp/ra-XXXXXXXX) || return 1
  if ! { print -r -- $'#!/bin/zsh\nexec' "${(@q)run}" > "$s" && chmod +x "$s"; }; then
    rm -f -- "$s"
    return 1
  fi
  # Type keys: hc send wraps text in an <hc> tag, which a shell cannot run.
  if ! hc keys "$t" ctrl+u "${(s::)s}" enter >/dev/null; then
    rm -f -- "$s"
    return 1
  fi
  for i in {1..20}; do sleep 2; r=$(state "$t"); case "$r" in "omp idle"|"omp done") break;; esac; done
  rm -f -- "$s"
  case "$r" in "omp idle"|"omp done") ;; *) echo "FAILED $t: $r"; hc read "$t" --lines 8; return 1;; esac
  if [ -n "$task" ]; then
    hc send --if idle "$t" "Task from coordinator: read and execute $task" >/dev/null || return 1
    for i in {1..10}; do sleep 1; r=$(state "$t"); [ "$r" = "omp working" ] && break; done
    [ "$r" = "omp working" ] || { echo "FAILED $t: live but not working on the task ($r)"; hc read "$t" --lines 8; return 1; }
  fi
  awk -F'\t' -v t="$t" '$1 != t' "$M" > "$M.tmp" && mv "$M.tmp" "$M" || return 1
  echo "OK $t: $r, $(hc get "$t" --json | jq -r '.title // ""')"
}

case "${1:-}" in
  park) shift; [ $# -gt 0 ] || exit 2; rc=0; for t in "$@"; do park "$t" || rc=1; done; exit $rc;;
  resume) shift; [ $# -ge 2 ] || exit 2; resume "$@";;
  *) sed -n '2,7p' "$0"; exit 2;;
esac
