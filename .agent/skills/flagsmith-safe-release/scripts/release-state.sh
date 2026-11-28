#!/usr/bin/env bash
# release-state.sh <flag> — compact release state for an agent, in ~120 tokens.
# Read-only. Exit 0 when it reported, 2 on usage, 3 when the CLI is missing, 4
# when the flag cannot be read (auth/context), 5 when jq is missing.
set -uo pipefail

flag=${1:-}
if [ -z "$flag" ]; then
  echo "usage: release-state.sh <flag-name>" >&2
  exit 2
fi

if ! command -v flagsmith >/dev/null 2>&1; then
  echo "cli=missing (curl -fsSL https://get.flagsmith.com | sh)"
  exit 3
fi

seg="rollout:$flag"
branch=$(git branch --show-current 2>/dev/null || echo "-")
dirty=n
if [ -n "$(git status --porcelain 2>/dev/null)" ]; then dirty=y; fi
echo "branch=$branch dirty=$dirty"

state=$(flagsmith flag get "$flag" \
  --jq '"flag=\(.feature) enabled=\(.enabled) type=\(.type) overrides=seg:\(.segment_overrides)/id:\(.identity_overrides) refs=\(.code_references) lifecycle=\(.lifecycle_stage)"' 2>/dev/null)
if [ -z "$state" ]; then
  echo "flag=unreadable (run: flagsmith config)"
  exit 4
fi
echo "$state"

override=$(flagsmith flag get "$flag" --segment "$seg" \
  --jq '"override=priority=\(.priority) enabled=\(.enabled)"' 2>/dev/null)
if [ -n "$override" ]; then
  echo "$override"
else
  echo "override=absent (segment $seg not bound)"
fi

if command -v jq >/dev/null 2>&1; then
  # Recursive descent, so a flat rule tree and a nested one both report correctly.
  split=$(flagsmith segment list --json 2>/dev/null | jq -r --arg n "$seg" '
    [.[] | select(.name == $n)] as $s
    | if ($s | length) == 0 then "split=none (segment missing)"
      else $s[0] as $seg
        | ([$seg.rules | .. | select(type == "object" and .operator == "PERCENTAGE_SPLIT") | .value]
           | join(",")) as $v
        | "split=" + (if $v == "" then "none" else $v + "%" end)
          + " segment_id=\($seg.id)"
      end' 2>/dev/null)
  if [ -n "$split" ]; then echo "$split"; else echo "split=unknown"; fi
else
  echo "split=unknown (jq not installed)"
  exit 5
fi
