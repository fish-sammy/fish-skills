#!/bin/zsh
# Start, park and resume omp agents. Every managed session has a kind; the user's own sessions are "own".
#   agent-session.sh start <kind|own> <space id> <tab name> <folder> <model> [task prompt file]
#   agent-session.sh reopen <session file> [kind|own] <space id> <tab name> <folder> <model> [task prompt file]
#   agent-session.sh park <terminal>...
#   agent-session.sh resume <terminal> [kind|own] <model> [task prompt file]
#   agent-session.sh record <terminal|session file> <kind|own>
#   agent-session.sh check
# A kind is a file in kinds/ (built by kind-config.sh). Without one, reopen and resume use the recorded kind, or stop.
# reopen opens a new tab; resume uses the tab the agent was parked in.
# park refuses a working agent and one with unsent text in its input box.
# resume exits 0 only when omp is live, and working on the task when one is given.
# check prints every open or parked session without a kind. No output means all have one.
set -u
M=~/.local/share/herdr-team/parked-agents.tsv
K=~/.local/share/herdr-team/kinds
R=~/.local/share/herdr-team/roster.tsv   # session id, kind or "own", name
is_kind() { [ "$1" = own ] || { [[ "$1" == [a-z]* && "$1" != */* ]] && [ -s "$K/$1.yml" ]; }; }
no_kind() { echo "STOPPED $1: $2. Pass a kind: $(cd "$K" && print -r -- *.yml(:r)). Pass own only for the user's own session." >&2; return 1; }
session_id() { local n=${1:t:r}; print -r -- "${n##*_}"; }
recorded() { [ ! -f "$R" ] || awk -F'\t' -v id="$(session_id "$1")" '$1==id {k=$2} END {print k}' "$R"; }
record() { # <session file> <kind|own> <name>
  touch "$R" && awk -F'\t' -v id="$(session_id "$1")" '$1 != id' "$R" > "$R.tmp" && printf '%s\t%s\t%s\n' "$(session_id "$1")" "$2" "$3" >> "$R.tmp" && mv "$R.tmp" "$R"
}
# From hc get --json: the kind on the command line, the session name, the session file.
running_kind() { jq -r '[.foreground.argv[]? | capture("/kinds/(?<k>[^/]+)[.]yml$").k][0] // empty' <<<"$1"; }
session_name() { jq -r '.title // "" | sub("^π \\S+ "; "") | gsub("\t"; " ")' <<<"$1"; }
session_file() {
  local f
  # A forked session names its source on the command line, not its own file.
  f=$(jq -r '.foreground.argv // [] | if index("--fork") then empty else [.[] | select(endswith(".jsonl"))][0] // empty end' <<<"$1")
  [ -n "$f" ] || f=$(lsof -p "$(jq -r '.foreground.pid // 0' <<<"$1")" -Fn 2>/dev/null | sed -n 's/^n\(.*\/agent\/sessions\/[^/]*\/[^/]*\.jsonl\)$/\1/p' | head -1)
  print -r -- "$f"
}
# Text in the input box, without spaces.
typed() { hc read "$1" --lines 0 | grep '╰─' | tail -1 | sed 's/.*╰─//; s/[[:space:]]//g'; }
state() { hc get "$1" --json | jq -r '[.foreground.name // "none", .status.state // "none"] | join(" ")'; }

park() {
  local t=$1 j pid file kind screen left
  j=$(hc get "$t" --json) || return 1
  t=$(jq -er '.address | select(test("^t[[:alnum:]]+$"))' <<<"$j") || return 1
  case "$(state "$t")" in "omp idle"|"omp done") ;; *) echo "SKIPPED $t: not idle"; return 1;; esac
  [ "$t" != "${HC_TERMINAL_ID:-}" ] || { echo "SKIPPED $t: this is the caller"; return 1; }
  screen=$(hc read "$t" --lines 0) || return 1
  grep -q '╰─' <<<"$screen" || { echo "SKIPPED $t: cannot verify input box"; return 1; }
  if [ -n "$(typed "$t")" ]; then
    # omp shows a suggested reply there too. Typing a space hides a suggestion but keeps real text.
    hc keys "$t" space >/dev/null || return 1
    sleep 1; left=$(typed "$t")
    hc keys "$t" backspace >/dev/null || return 1
    [ -z "$left" ] || { echo "SKIPPED $t: unsent text in its input box"; return 1; }
  fi
  pid=$(jq -er '.foreground.pid | select(type == "number" and . > 1 and floor == .)' <<<"$j") || return 1
  file=$(session_file "$j")
  [ -s "$file" ] || { echo "SKIPPED $t: no saved session found"; return 1; }
  kind=$(running_kind "$j"); [ -n "$kind" ] || kind=$(recorded "$file")
  [ -n "$kind" ] || { no_kind "$t" "it has no kind yet; run record first"; return 1; }
  record "$file" "$kind" "$(session_name "$j")" || return 1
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
  local t=$1 kind= model task file s r
  local -a config=() run
  shift
  file=$(awk -F'\t' -v t="$t" '$1==t {print $5}' "$M" | tail -1)
  [ -s "$file" ] || { echo "FAILED $t: no saved session in $M"; return 1; }
  # Without a kind, only a model and maybe a task file follow.
  if is_kind "$1"; then kind=$1; shift
  elif [ $# -gt 2 ] || { [ $# -eq 2 ] && [ ! -s "$2" ]; }; then no_kind "$t" "\"$1\" is not a kind"; return 1
  else kind=$(recorded "$file"); is_kind "$kind" || { no_kind "$t" "no kind recorded"; return 1; }
  fi
  model=${1:-} task=${2:-}
  [ -n "$model" ] || { echo "FAILED $t: no model"; return 1; }
  [ -z "$task" ] || [ -s "$task" ] || { echo "FAILED $t: no task file $task"; return 1; }
  [ "$kind" = own ] || config=(--config "$K/$kind.yml")
  # The shell needs a moment after omp has stopped.
  for i in {1..10}; do [ "${$(state "$t")%% *}" = zsh ] && break; sleep 1; done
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
  record "$file" "$kind" "$(session_name "$(hc get "$t" --json)")" || return 1
  awk -F'\t' -v t="$t" '$1 != t' "$M" > "$M.tmp" && mv "$M.tmp" "$M" || return 1
  echo "OK $t: $r, $(hc get "$t" --json | jq -r '.title // ""')"
}

# Open a tab for a new session, or for a saved one when $1 is its file.
open_tab() {
  local file=$1 kind= space name folder model task out new layout actual
  local -a run=(omp)
  shift
  if is_kind "$1"; then
    kind=$1
    shift
  elif [ -z "$file" ] || [ $# -gt 5 ]; then
    no_kind "new session" "\"$1\" is not a kind"
    return 1
  fi
  [ $# -ge 4 ] || { echo "FAILED: need space id, tab name, folder and model"; return 2; }
  space=$1 name=$2 folder=$3 model=$4 task=${5:-}

  if ! layout=$(herdr-app ls) || ! jq -e '.spaces | type == "array"' <<<"$layout" >/dev/null; then
    echo "FAILED $name: cannot list current Herdr spaces; no tab opened" >&2
    return 1
  fi
  if [ -z "$space" ] || ! jq -e --arg id "$space" 'any(.spaces[]; .id == $id)' <<<"$layout" >/dev/null; then
    if [ -n "$space" ]; then
      echo "FAILED $name: unknown space ID '$space'" >&2
    else
      echo "FAILED $name: missing space ID" >&2
    fi
    echo "Current spaces (ID and name):" >&2
    jq -r '.spaces[] | [.id, .name] | @tsv' <<<"$layout" >&2
    return 1
  fi

  if [ -z "$kind" ]; then
    kind=$(recorded "$file")
    is_kind "$kind" || { no_kind "$file" "no kind recorded"; return 1; }
  fi
  [ -z "$task" ] || [ -s "$task" ] || { echo "FAILED $name: no task file $task"; return 1; }
  [ -z "$file" ] || run+=(--resume "$file")
  [ "$kind" = own ] || run+=(--config "$K/$kind.yml")
  run+=(--model "$model")
  local -a args=(--space "$space" --name "$name" --folder "$folder" --argv "$(jq -cn '$ARGS.positional' --args -- "${run[@]}")" --focus false)
  [ -z "$task" ] || args+=(--task "Task from coordinator: read and execute $task")
  out=$(herdr-app do tab.new "${args[@]}") || { print -r -- "$out"; return 1; }
  new=$(jq -r '[.. | .terminal? // empty | strings][0] // empty' <<<"$out")
  [ -n "$new" ] || { echo "FAILED $name: no terminal in: $out"; return 1; }

  if ! layout=$(herdr-app ls) || ! actual=$(jq -er --arg terminal "$new" '.spaces[] | select(any(.tabs[]?.terminals[]?; .terminal == $terminal)) | .id' <<<"$layout"); then
    echo "FAILED $new: cannot verify placement in requested space '$space'" >&2
    return 1
  fi
  if [ "$actual" != "$space" ]; then
    echo "FAILED $new: found in space '$actual', expected '$space'" >&2
    return 1
  fi

  if [ -n "$file" ]; then
    record "$file" "$kind" "$name" || return 1
    [ ! -f "$M" ] || { awk -F'\t' -v f="$file" '$5 != f' "$M" > "$M.tmp" && mv "$M.tmp" "$M"; } || return 1
  fi
  hc keep "$new" >/dev/null || return 1
  echo "OK $new: $name, $kind, in space $space"
}

record_one() {
  local file=$1 name= j
  is_kind "$2" || { no_kind "$1" "\"$2\" is not a kind"; return 1; }
  if [ ! -s "$file" ]; then j=$(hc get "$1" --json) || return 1; file=$(session_file "$j"); name=$(session_name "$j"); fi
  [ -s "$file" ] || { echo "FAILED $1: no saved session found"; return 1; }
  record "$file" "$2" "$name" && echo "RECORDED $1: $2"
}

check() {
  local t j file have want rc=0
  for t in $(hc ls --json | jq -r '.terminals[] | select(.agent == "omp") | .address'); do
    j=$(hc get "$t" --json); file=$(session_file "$j"); have=$(running_kind "$j"); want=$(recorded "$file")
    [ -z "$have" ] && [ "$want" != own ] || continue
    echo "OPEN $t ($(session_name "$j")): ${want:-no kind recorded}${want:+ is recorded, but it runs without it}"; rc=1
  done
  for file in $({ cut -f5 "$M"; grep -oE '[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}' "${M:h}/parked-sessions.md"; } 2>/dev/null | sort -u); do
    is_kind "$(recorded "$file")" || { echo "PARKED ${file:t}: no kind recorded"; rc=1; }
  done
  return $rc
}

case "${1:-}" in
  start) shift; [ $# -ge 1 ] || exit 2; open_tab "" "$@";;
  reopen) shift; [ $# -ge 2 ] && [ -s "$1" ] || { echo "FAILED: need a session file"; exit 2; }; open_tab "$@";;
  record) shift; [ $# -eq 2 ] || exit 2; record_one "$@";;
  check) check;;
  park) shift; [ $# -gt 0 ] || exit 2; rc=0; for t in "$@"; do park "$t" || rc=1; done; exit $rc;;
  resume) shift; [ $# -ge 2 ] || exit 2; resume "$@";;
  *) sed -n '2,14p' "$0"; exit 2;;
esac
