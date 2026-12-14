#!/usr/bin/env bash
# Restart the SoloCorp MCP generation cleanly.
#
# Problem this solves: an MCP server loads its modules once at startup, so
# every edit after that is invisible to the process. Restarting by asking the
# host to reconnect is not enough when old generations are still running —
# on 2026-11-02 six generations were alive at once (one from the previous
# day) and which one answered depended on luck.
#
# This script finds every `python3 -m axis_mcp.*` process, shows its start
# time and whether it is older than the newest source file **in that
# process's own location** (its cwd — `python -m` imports `axis_mcp` from
# cwd), and only kills when asked. The host respawns a fresh generation on
# the next tool call.
#
# OpenCode keys MCP processes by the literal directory string, so the same
# repo opened through a symlink alias (`~/projects/...` vs `/data/projects/...`)
# gets two independent generation sets for one realpath. This script groups by
# realpath and reports a DUPLICATE for every server module that runs more than
# once for one realpath; `--kill-pids` or `--kill-dupe-sets` clean up only the
# targeted set.
#
# Usage:
#   scripts/restart-mcp.sh                      # report only (safe, default)
#   scripts/restart-mcp.sh --yes                # kill every axis_mcp process
#   scripts/restart-mcp.sh --yes --stale-only   # kill only stale (per-location source)
#   scripts/restart-mcp.sh --kill-pids 123,456  # kill exactly these axis_mcp pids (targeted, no --yes)
#   scripts/restart-mcp.sh --kill-dupe-sets     # same realpath + same server module running twice:
#                                               # kill the older instance(s), keep newest (targeted, no --yes)
#
# After a kill the host marks every killed server as failed and does NOT
# reconnect on its own. Reconnect each one (else the session has no MCP tools):
#   D=$PWD
#   for s in cto departments axis-status central-bus content-creator; do
#     opencode api post "/api/experimental/mcp/$s/connect?location[directory]=$D"
#   done
#   opencode api get "/api/mcp?location[directory]=$D"
#
# Never touches: busd (uvicorn central_bus.main:app), the shell, or this file.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DO_KILL=0
STALE_ONLY=0
KILL_PIDS=""
KILL_DUPE_SETS=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --yes|-y) DO_KILL=1 ;;
    --stale-only) STALE_ONLY=1 ;;
    --kill-pids)
      [[ $# -ge 2 ]] || { echo "--kill-pids needs a value: --kill-pids 123,456" >&2; exit 2; }
      KILL_PIDS="$2"
      shift
      ;;
    --kill-pids=*) KILL_PIDS="${1#*=}" ;;
    --kill-dupe-sets) KILL_DUPE_SETS=1 ;;
    --help|-h)
      sed -n '2,35p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "unknown option: $1 (try --help)" >&2
      exit 2
      ;;
  esac
  shift
done

command -v ps >/dev/null || { echo "ps not available" >&2; exit 1; }

HEAD_SHORT="$(git rev-parse --short HEAD 2>/dev/null || echo 'no-git')"
CALLER_REAL="$(readlink -f "$ROOT" 2>/dev/null || echo "$ROOT")"

# Newest source mtime under one location's own axis_mcp/ tree.
# Prints "<epoch> <path>", or nothing when the location has no axis_mcp/.
newest_source_for() {
  local loc="$1"
  [[ -d "$loc/axis_mcp" ]] || return 0
  # Single awk pass (no sort|head) — head closing the pipe raises SIGPIPE,
  # which `set -o pipefail` turns into exit 141.
  find "$loc/axis_mcp" -name '*.py' -not -path '*/__pycache__/*' \
    -printf '%T@ %p\n' 2>/dev/null \
    | awk '{ if (!have || $1 + 0 > max) { max = $1 + 0; line = $0; have = 1 } }
           END { if (have) print line }'
  return 0
}

# true when source epoch is newer than process start (+1s tolerance,
# same as axis_mcp/runtime_freshness.py STARTUP_TOLERANCE_SECONDS)
is_stale() {
  awk -v s="$1" -v n="$2" 'BEGIN{exit !(n > s + 1)}'
}

CALLER_SRC="$(newest_source_for "$CALLER_REAL")"
CALLER_SRC_EPOCH="${CALLER_SRC%% *}"
CALLER_SRC_PATH="${CALLER_SRC#* }"
if [[ -z "${CALLER_SRC_EPOCH:-}" ]]; then
  CALLER_SRC_EPOCH=0
  CALLER_SRC_PATH="none"
fi

fmt_epoch() { date -d "@$1" '+%m-%d %H:%M:%S' 2>/dev/null || echo "?"; }

# alive = /proc/<pid> exists and is not a zombie (Z). A killed child whose
# parent has not reaped it yet still shows up in /proc.
proc_alive() {
  local pid="$1" st
  [[ -d "/proc/$pid" ]] || return 1
  # field 3 is state; strip "pid (comm) " first — comm may contain spaces
  st="$(sed 's/.*) //' "/proc/$pid/stat" 2>/dev/null | awk '{print $1}' || true)"
  [[ "$st" == "Z" ]] && return 1
  return 0
}

echo "SoloCorp MCP restart check"
echo "  repo HEAD        : $HEAD_SHORT"
echo "  caller location  : $CALLER_REAL"
echo "  newest source    : $(fmt_epoch "$CALLER_SRC_EPOCH")  ${CALLER_SRC_PATH:-none}"
echo

# pid|start|cmd|realpath cwd for every axis_mcp server process.
# start = now - ps etimes (process age); /proc/<pid> mtime is not reliable —
# the kernel bumps it while the process runs (seen 8s after spawn).
NOW_EPOCH="$(date +%s)"
mapfile -t ROWS < <(
  ps -eo pid=,etimes=,args= \
    | grep -E -- '-m axis_mcp\.' \
    | grep -v -E 'grep|restart-mcp' \
    | while read -r pid etimes rest; do
        [[ -d "/proc/$pid" ]] || continue
        [[ "$etimes" =~ ^[0-9]+$ ]] || continue
        start=$(( NOW_EPOCH - etimes ))
        cmd="$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | sed 's|.*python3\{0,1\} ||' | cut -c1-44)"
        real="$(readlink -f "/proc/$pid/cwd" 2>/dev/null || readlink "/proc/$pid/cwd" 2>/dev/null || echo '?')"
        echo "$pid|$start|$cmd|$real"
      done | sort -t'|' -k4,4 -k2,2n
)

if [[ ${#ROWS[@]} -eq 0 ]]; then
  echo "No axis_mcp process is running."
  echo "The host will start one on the next tool call."
  exit 0
fi

# --- report -----------------------------------------------------------------

echo "Processes (STALE = this process's own cwd source tree is newer than it):"
printf '%-7s %-15s %-8s %-8s %-46s %s\n' PID STARTED AGE STATE LOCATION COMMAND

STALE=0
UNKNOWN=0
TOTAL=${#ROWS[@]}
LOC_COUNT=0
DUP_COUNT=0
CUR_LOC=""
CUR_NEWEST=0
CUR_NEWEST_PATH=""
CUR_PROCS=0
CUR_STALE=0
SEEN_ROWS=()

flush_location() {
  [[ -z "$CUR_LOC" ]] && return 0
  LOC_COUNT=$((LOC_COUNT + 1))
  echo "  location $CUR_LOC — generations: $CUR_PROCS  stale: $CUR_STALE"
  if [[ "$CUR_NEWEST" == "-1" ]]; then
    echo "    newest source: none (no axis_mcp/ in this location — STATE unknown)"
  else
    echo "    newest source: $(fmt_epoch "$CUR_NEWEST")  $CUR_NEWEST_PATH"
  fi
}

setup_location() {
  CUR_LOC="$1"
  local src
  src="$(newest_source_for "$CUR_LOC")"
  CUR_NEWEST="${src%% *}"
  CUR_NEWEST_PATH="${src#* }"
  if [[ -z "${CUR_NEWEST:-}" ]]; then
    CUR_NEWEST="-1"
    CUR_NEWEST_PATH=""
  fi
  CUR_PROCS=0
  CUR_STALE=0
}

for row in "${ROWS[@]}"; do
  IFS='|' read -r pid start cmd real <<< "$row"
  if [[ "$real" != "$CUR_LOC" ]]; then
    flush_location
    setup_location "$real"
  fi
  age_s=$(( $(date +%s) - start ))
  age_h=$(( age_s / 3600 ))
  age_m=$(( (age_s % 3600) / 60 ))
  age="${age_h}h${age_m}m"
  if [[ "$CUR_NEWEST" == "-1" ]]; then
    state="unknown"
    UNKNOWN=$((UNKNOWN + 1))
  elif is_stale "$start" "$CUR_NEWEST"; then
    state="STALE"
    STALE=$((STALE + 1))
    CUR_STALE=$((CUR_STALE + 1))
  else
    state="current"
  fi
  CUR_PROCS=$((CUR_PROCS + 1))
  printf '%-7s %-15s %-8s %-8s %-46s %s\n' "$pid" "$(fmt_epoch "$start")" "$age" "$state" "$real" "$cmd"
  SEEN_ROWS+=("$row")
done
flush_location

# A duplicate = the SAME server module running more than once for the SAME
# realpath (e.g. the repo opened via a symlink alias spawned a second set).
# Two different modules or one module in two different checkouts is normal.
LOCS=()
for row in "${SEEN_ROWS[@]}"; do
  IFS='|' read -r _p _s _c real <<< "$row"
  seen=0
  for existing in ${LOCS[@]+"${LOCS[@]}"}; do
    [[ "$existing" == "$real" ]] && { seen=1; break; }
  done
  [[ "$seen" -eq 0 ]] && LOCS+=("$real")
done

DUP_LINES=()
for loc in ${LOCS[@]+"${LOCS[@]}"}; do
  MOD_NAMES=()
  MOD_INST=()
  for row in "${SEEN_ROWS[@]}"; do
    IFS='|' read -r pid start cmd real <<< "$row"
    [[ "$real" != "$loc" ]] && continue
    idx=-1
    for ((j = 0; j < ${#MOD_NAMES[@]}; j++)); do
      [[ "${MOD_NAMES[$j]}" == "$cmd" ]] && { idx=$j; break; }
    done
    if [[ "$idx" -eq -1 ]]; then
      MOD_NAMES+=("$cmd")
      MOD_INST+=("$pid:$start")
    else
      MOD_INST[$idx]="${MOD_INST[$idx]} $pid:$start"
    fi
  done
  for ((j = 0; j < ${#MOD_NAMES[@]}; j++)); do
    n_inst="$(printf '%s\n' ${MOD_INST[$j]} | wc -l)"
    if [[ "$n_inst" -gt 1 ]]; then
      DUP_COUNT=$((DUP_COUNT + 1))
      pids_only="$(printf '%s' "${MOD_INST[$j]}" | tr ' ' '\n' | cut -d: -f1 | tr '\n' ' ' | sed 's/ $//')"
      DUP_LINES+=("$loc :: ${MOD_NAMES[$j]} ×$n_inst (pids $pids_only)")
    fi
  done
done

echo
echo "generations: $TOTAL   stale: $STALE   unknown: $UNKNOWN   locations: $LOC_COUNT   duplicate modules: $DUP_COUNT"
if [[ "$DUP_COUNT" -gt 0 ]]; then
  for line in "${DUP_LINES[@]}"; do
    echo "  ⚠️  DUPLICATE: $line"
  done
fi

# --- target selection -------------------------------------------------------

TARGETS=()
if [[ -n "$KILL_PIDS" ]]; then
  # Validate every pid before touching anything: must be a running axis_mcp
  # process. One bad pid aborts the whole list (fail closed).
  BAD=()
  for p in ${KILL_PIDS//,/ }; do
    [[ "$p" =~ ^[0-9]+$ ]] || { echo "invalid pid in --kill-pids: $p" >&2; exit 2; }
    found=0
    for row in "${SEEN_ROWS[@]}"; do
      IFS='|' read -r pid _rest <<< "$row"
      [[ "$pid" == "$p" ]] && { found=1; break; }
    done
    if [[ "$found" -eq 1 ]]; then TARGETS+=("$p"); else BAD+=("$p"); fi
  done
  if [[ ${#BAD[@]} -gt 0 ]]; then
    echo "refusing --kill-pids: not a running axis_mcp process: ${BAD[*]}" >&2
    exit 2
  fi
  if [[ "$KILL_DUPE_SETS" -eq 1 ]]; then
    echo "--kill-dupe-sets cannot be combined with --kill-pids" >&2
    exit 2
  fi
elif [[ "$KILL_DUPE_SETS" -eq 1 ]]; then
  # For every (realpath, module) running more than once, keep the newest
  # instance and kill the older duplicate instance(s). A module running once
  # per location is never touched; the host respawns the killed instance on
  # that location's next call.
  for line in ${DUP_LINES[@]+"${DUP_LINES[@]}"}; do
    loc="${line%% :: *}"
    mod_rest="${line#* :: }"
    mod="${mod_rest% ×*}"
    INST=()
    for row in "${SEEN_ROWS[@]}"; do
      IFS='|' read -r pid start cmd real <<< "$row"
      if [[ "$real" == "$loc" && "$cmd" == "$mod" ]]; then
        INST+=("$start:$pid")
      fi
    done
    newest="$(printf '%s\n' "${INST[@]}" | sort -t: -k1,1n | tail -1)"
    for inst in "${INST[@]}"; do
      [[ "$inst" == "$newest" ]] && continue
      TARGETS+=("${inst#*:}")
    done
  done
  if [[ ${#TARGETS[@]} -eq 0 ]]; then
    echo "no duplicate module instance to clean (every module runs once per location)."
  else
    echo "duplicate-set targets (older instances only; newest instance per module is kept): ${TARGETS[*]}"
  fi
elif [[ "$DO_KILL" -eq 1 && "$STALE_ONLY" -eq 0 ]]; then
  for row in "${SEEN_ROWS[@]}"; do
    IFS='|' read -r pid _start _cmd _real <<< "$row"
    TARGETS+=("$pid")
  done
elif [[ "$DO_KILL" -eq 1 && "$STALE_ONLY" -eq 1 ]]; then
  CUR_LOC=""
  CUR_NEWEST=0
  for row in "${SEEN_ROWS[@]}"; do
    IFS='|' read -r pid start _cmd real <<< "$row"
    if [[ "$real" != "$CUR_LOC" ]]; then
      CUR_LOC="$real"
      src="$(newest_source_for "$CUR_LOC")"
      CUR_NEWEST="${src%% *}"
      [[ -z "${CUR_NEWEST:-}" ]] && CUR_NEWEST="-1"
    fi
    [[ "$CUR_NEWEST" == "-1" ]] && continue
    if is_stale "$start" "$CUR_NEWEST"; then TARGETS+=("$pid"); fi
  done
fi

BUSDS="$(ps -eo pid=,args= | grep -E 'uvicorn central_bus\.main:app' | grep -v grep || true)"
if [[ -n "$BUSDS" ]]; then
  echo "busd (not touched) :"
  echo "$BUSDS" | awk '{printf "  pid %s\n", $1}'
fi

# --kill-pids / --kill-dupe-sets are themselves explicit targeted requests:
# they act without --yes. Dry-run only when neither they nor --yes were given.
ACTING=0
if [[ "$DO_KILL" -eq 1 || -n "$KILL_PIDS" || "$KILL_DUPE_SETS" -eq 1 ]]; then
  ACTING=1
fi

if [[ "$ACTING" -ne 1 ]]; then
  echo
  echo "DRY RUN — nothing killed. Re-run with --yes to restart cleanly,"
  echo "or target one set: --kill-pids <csv> | --kill-dupe-sets"
  exit 0
fi

if [[ ${#TARGETS[@]} -eq 0 ]]; then
  echo
  echo "Nothing to kill."
  exit 0
fi

echo
echo "Sending TERM to: ${TARGETS[*]}"
for pid in "${TARGETS[@]}"; do
  kill -TERM "$pid" 2>/dev/null || true
done

# Give them up to 5s to exit, then insist.
for _ in 1 2 3 4 5; do
  alive=0
  for pid in "${TARGETS[@]}"; do
    proc_alive "$pid" && alive=1
  done
  [[ "$alive" -eq 0 ]] && break
  sleep 1
done

for pid in "${TARGETS[@]}"; do
  if proc_alive "$pid"; then
    echo "  pid $pid ignored TERM -> KILL"
    kill -KILL "$pid" 2>/dev/null || true
  fi
done
sleep 1

LEFT=0
for pid in "${TARGETS[@]}"; do
  proc_alive "$pid" && { echo "  still alive: $pid" >&2; LEFT=1; }
done

if [[ "$LEFT" -ne 0 ]]; then
  echo "Some processes survived the restart." >&2
  exit 1
fi

echo "All targeted generations are gone."
echo "Next tool call starts a fresh generation, which will then report"
echo "  runtime.status = current   (process newer than every source file)"
