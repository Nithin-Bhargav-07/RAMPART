---
name: flagsmith-safe-release
description: >-
  Ship a change behind a Flagsmith flag and take it to everyone gradually: create
  the flag, wire the code, roll out by percentage with a kill switch ready at
  every rung, then remove the rollout scaffolding. Use when releasing a feature
  behind a flag, raising or lowering a rollout percentage, rolling back a
  flagsmithed feature, or finishing a rollout and cleaning up its flag.
license: MIT
compatibility: Requires the Flagsmith CLI v2+ (flagsmith init / FLAGSMITH_API_KEY), git, and jq (state script + widening the rules file).
metadata:
  author: rampart
  version: "1.0"
---

# Flagsmith safe release

Drive one feature through its whole life in Flagsmith: flag created → code
guarded → exposed to 5% → monitored → widened → promoted to the default →
scaffolding deleted. Every rung is one mutation, one verification, one human
decision.

## Shape of the job

```
plan → create flag → guard code → bind % override → 5% → 25% → 50% → 100% → promote → clean up
                                     └──────────── kill switch ready at every rung ───────────┘
```

## Non-negotiables

1. **Confirm the target before the first mutation.** `flagsmith config` shows which
   project and environment this directory resolves to, and where each value came
   from. If it is not the environment you intend, stop and fix the binding — a
   flag write lands in exactly one environment and there is no undo prompt.
2. **Ask in chat before every mutating command on a shared environment**, naming
   the command and the flag. `--yes` only answers the CLI's own confirmation
   prompt; it is never a substitute for the human's approval. Agent shells should
   use `flagsmith` mutations only after that approval.
3. **Never delete a feature during or after a rollout.** `feature delete` drops
   the flag's whole configuration; `feature update --archive` is the retirement
   path.
4. **Never delete and recreate the rollout segment mid-rollout.** Buckets are
   derived from the segment id, so a new id re-buckets every user. To widen,
   `segment update` the existing segment's split value.
5. **A rung is not done until it is verified** with `flag get` *and* whatever
   health signal the repo actually has. Do not report "healthy" from a flag read
   alone, and never invent metrics.

## Phase 0 — Ground (read-only, cheap)

```bash
flagsmith config                        # project, environment, api/sdk url, and where each came from
git branch --show-current && git status --porcelain
<skill>/scripts/release-state.sh <flag>          # after the flag exists (this skill's directory)
```

Missing CLI: `curl -fsSL https://get.flagsmith.com | sh` (or
`brew install Flagsmith/tap/flagsmith`). No `flagsmith.json`: run
`flagsmith init` once and commit it — it holds no secrets.

## Phase 1 — Plan in one message

Decide and state: flag name, target environment, the rungs and percentages,
success criteria, abort criteria, and the exact kill-switch command. Get a yes.

- Flag name: lowercase kebab, describes the capability (`checkout-v2`), not the
  ticket. Reuse is a bug — check first:
  `flagsmith feature list --json --jq '[.[].name] | index("checkout-v2")'` → `null` means free.
- Type: standard unless the rungs need different *values* rather than on/off.
- Success criteria must be measurable in this repo (error rate, p95, a smoke
  test, a queue depth) — not "looks fine".

## Phase 2 — Create the flag and keep it dark

```bash
flagsmith feature create checkout-v2 --description "New checkout flow; owner @team, retire after 2027-Q1"
flagsmith flag get checkout-v2 --jq '{enabled,value,segment_overrides}'
```

`feature create` makes the feature project-wide and **off** in every environment.
Never pass `--enabled` here: the point is that the code can ship before anyone
sees it.

## Phase 3 — Guard the code

One read of the flag, at one place, old path as the default:

```python
flags = flagsmith.get_environment_flags()        # or get_identity_flags(identifier)
if flags.is_feature_enabled("checkout-v2"):
    return new_checkout(...)
return old_checkout(...)
```

Absent / unevaluable / erroring flag must fall through to the old path. Every
entry point the feature touches needs the guard (HTTP handler *and* worker *and*
cron) — a flag only kills code that checks it.

With the flag still dark, prove the fallback without a deploy: every read must
take the old path.

```bash
flagsmith eval checkout-v2 --identity probe-1 --jq '.flags | to_entries[0].value.enabled'   # false
```

Percentage splits apply only to **identified** identities, and only once a
segment override matches them — with no override bound there is nothing to probe
for, so the in/out probes are picked in Phase 4, not here.

## Phase 4 — Bind the percentage override

`assets/percent-split.rules.json` is the rule tree (`--rules` takes one rule
object, nested at most two levels):

```json
{"type":"ALL","rules":[{"type":"ANY","conditions":[{"operator":"PERCENTAGE_SPLIT","value":"5"}]}]}
```

Create the segment (`rollout:<flag>`), then bind it to the feature — a segment on
its own changes nothing until a segment override exists:

```bash
mkdir -p .flagsmith   # <skill> = this skill's directory
cp <skill>/assets/percent-split.rules.json .flagsmith/rollout.checkout-v2.json
flagsmith segment create rollout:checkout-v2 --rules @.flagsmith/rollout.checkout-v2.json \
  --description "5% rollout of checkout-v2"
flagsmith flag update checkout-v2 --enable --segment rollout:checkout-v2
flagsmith flag get checkout-v2 --segment rollout:checkout-v2 --jq '{enabled,priority,segment}'
```

Commit `.flagsmith/rollout.checkout-v2.json` beside `flagsmith.json`: it is the
reviewable record of what was deployed at 5%.

Pick the two standing probes now, while the split is narrowest — at 5% roughly
one identity in twenty falls inside:

```bash
in=""; out=""
for i in $(seq 1 200); do
  v=$(flagsmith eval checkout-v2 --identity "probe-$i" --jq '.flags | to_entries[0].value.enabled')
  if [ "$v" = "true" ]; then in=${in:-probe-$i}; else out=${out:-probe-$i}; fi
  [ -n "$in" ] && [ -n "$out" ] && break
done
echo "in=$in out=$out"
```

Those two ids are the probes for every later rung: `in` must resolve `true`,
`out` must stay `false` until 100%. Do not re-pick them mid-rollout — a probe
that changes bucket is evidence something re-bucketed users, not a healthy rung.
Leave either empty only if the loop hit its cap and say so.

## Phase 5 — Widen, one rung at a time

Each rung is the same three steps. Never skip the middle one, and never move two
rungs in one command.

1. **Mutate** (keeps the segment id, so buckets stay stable) — edit the committed
   rules file and deploy it, rather than typing a second copy of the JSON:

```bash
jq --arg p 25 '.rules[0].conditions[0].value = $p' .flagsmith/rollout.checkout-v2.json > .flagsmith/r.json \
  && mv .flagsmith/r.json .flagsmith/rollout.checkout-v2.json
flagsmith segment update rollout:checkout-v2 --rules @.flagsmith/rollout.checkout-v2.json
```

   `segment update --rules` replaces the whole tree, so the file in the PR is
exactly what is live. Widening never deletes the segment.

2. **Verify the config**, not the intention:

```bash
flagsmith flag get checkout-v2 --segment rollout:checkout-v2 --jq '"override=\(.enabled) priority=\(.priority)"'
flagsmith segment get rollout:checkout-v2 --jq '[.. | select(.operator=="PERCENTAGE_SPLIT") | .value] | join(",")'
```

3. **Verify behaviour**: the `in` probe resolves `true`, the `out` probe stays
   `false` until 100%. Then compare the rung's health window
   against the Phase-1 criteria using the repo's own telemetry (dashboards, CI,
   or a Guard-style assessment API if this repo has one). Report the numbers you
   actually read, with their window.

Ladder: 5 → 25 → 50 → 100. Widening is not automatic: pause on any criterion
breach and go to Rollback.

## Phase 6 — Promote, then remove the scaffolding

A percentage split only reaches identified users, so 100% is not "done":

```bash
flagsmith flag update checkout-v2 --enable                              # environment default on for everyone
flagsmith flag delete checkout-v2 --segment rollout:checkout-v2 --yes    # override gone
flagsmith segment delete rollout:checkout-v2 --yes                       # segment gone
flagsmith flag get checkout-v2 --jq '{enabled,segment_overrides,identity_overrides}'   # 0/0
```

Keep the flag itself until the code no longer references it, then retire it:
delete the guarded branch in a follow-up PR, confirm with
`flagsmith flag list --json --jq '.[] | select(.feature=="checkout-v2") | .code_references'`
and only then `flagsmith feature update checkout-v2 --archive`. Leave a
one-line note in the PR: flag name, final state, date.

## Rollback

**Kill switch = disable the segment override, not the environment default.**
Flagsmith resolves identity overrides → segment overrides (by priority) →
environment default. A `flag disable` on the default does *nothing* while an
enabled segment override matches, so this is the command that actually stops a
rollout:

```bash
flagsmith flag update checkout-v2 --disable --segment rollout:checkout-v2
flagsmith flag get checkout-v2 --segment rollout:checkout-v2 --jq '.enabled'   # false
flagsmith eval checkout-v2 --identity <probe-in> --jq '.flags | to_entries[0].value.enabled'   # false
```

Escalation, in order:

1. Disable the segment override (above). Exposure stops within one SDK refresh.
2. Also disable the environment default, in case anything else turned it on.
3. Clear stray identity overrides the rollout added — list them, then remove each:
   `flagsmith flag list --feature checkout-v2 --identities` and
   `flagsmith flag delete checkout-v2 --identifier <id>`.
4. Only if the code itself misbehaves: revert the commit. A flag cannot stop
   work already queued in a worker, nor code paths that never read the flag.
5. Fix forward, don't re-widen. The segment and its now-disabled override still
   exist, so re-enable that override instead of creating a second one:
   `flagsmith flag update checkout-v2 --enable --segment rollout:checkout-v2`.
   Only recreate the segment if you deleted it — that re-buckets everyone — and
   re-pick the probes if you do.

Record the rollback as a comment or incident note: flag, segment id, percentage
at the moment of rollback, probe ids, timestamp. Write the note even when the
rollback worked — that record is what later tells a cleanup pass that the flag
survived an incident.

## Token discipline

Mutating one rung costs three small commands. Keep it that way:

- `--jq` (or `--json | jq`) on every read; never dump a bare `--json` list.
  `flag list --json` on a 200-flag project is thousands of tokens for one bit.
- `flag get` for one flag; `flag list --json --jq '.[].feature' | ...` only to
  answer "does it exist".
- Don't re-read the flag list every rung. One `flag get`, one `segment get`.
- Measured: this file is ~11.5 KB (~2.9k tokens); one
  `scripts/release-state.sh` report is 163 bytes (~41 tokens) for four lines of
  state; each probe step prints one line, not a table.

## Reference

- `references/cli-reference.md` — every command, flag, output shape, and exit
  code this skill relies on, verified against flagsmith-cli v2.0.0.
- `references/rollout-mechanics.md` — bucketing, precedence, segment scope, and
  the failure modes each step above is defending against.
