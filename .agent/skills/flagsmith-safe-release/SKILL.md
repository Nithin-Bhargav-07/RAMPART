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

One feature through its whole life: flag created → code guarded → 5% → monitored
→ widened → promoted to the default → scaffolding deleted. Every rung is one
mutation, one verification, one human decision.

## Safety rails (every phase)

1. **Confirm the target before the first mutation.** `flagsmith config` shows the
   project, environment and where each value came from. Wrong environment → stop
   and fix the binding; a write lands in exactly one environment, with no undo.
2. **Get human approval in chat before every mutating command on a shared
   environment**, naming the command and the flag. `--yes` answers the CLI's own
   prompt, never the human's.
3. **Never `feature delete`.** It drops the flag's whole configuration;
   `feature update --archive` is the retirement path.
4. **Never delete and recreate the rollout segment mid-rollout.** Buckets hash the
   segment id, so a new id re-buckets every user. Widen by editing the existing
   segment's value.
5. **A rung is not done until verified** — a config read *and* the repo's own
   health signal. Never report "healthy" from a flag read, never invent metrics.

## Phase 0 — Ground (read-only)

```bash
flagsmith config
git branch --show-current && git status --porcelain
<skill>/scripts/release-state.sh <flag>     # after the flag exists; <skill> = this directory
```

CLI missing or no `flagsmith.json` → `references/cli-reference.md#install--context`.

## Phase 1 — Plan in one message, then wait for a yes

State: flag name, target environment, rungs and percentages, success criteria,
abort criteria, and the exact kill-switch command.

- [ ] Name: lowercase kebab, names the capability (`checkout-v2`), not the
      ticket. Check reuse first:
      `flagsmith feature list --json --jq '[.[].name] | index("checkout-v2")'` → `null` = free.
- [ ] Type: standard unless the rungs need different *values*, not on/off.
- [ ] Success criteria measurable in this repo (error rate, p95, a smoke test, a
      queue depth) — not "looks fine".

## Phase 2 — Create the flag and keep it dark

```bash
flagsmith feature create checkout-v2 --description "New checkout flow; owner @team, retire after 2027-Q1"
flagsmith flag get checkout-v2 --jq '{enabled,value,segment_overrides}'
```

`feature create` is project-wide and **off** in every environment. Never pass
`--enabled` here — the code ships before anyone sees it. Expect `enabled:false`.

## Phase 3 — Guard the code

```python
flags = flagsmith.get_environment_flags()        # or get_identity_flags(identifier)
if flags.is_feature_enabled("checkout-v2"):
    return new_checkout(...)
return old_checkout(...)
```

- [ ] Absent / unevaluable / erroring flag falls through to the old path.
- [ ] Guard every entry point the feature touches (handler *and* worker *and*
      cron) — a flag only kills code that reads it.
- [ ] Prove the fallback while dark:
      `flagsmith eval checkout-v2 --identity probe-1 --jq '.flags | to_entries[0].value.enabled'` → `false`.

A percentage split needs an *identified* identity and a bound override, so the
`in`/`out` probes are picked in Phase 4, not here.

## Phase 4 — Bind the percentage override

The tree is `assets/percent-split.rules.json` —
`{"type":"ALL","rules":[{"type":"ANY","conditions":[{"operator":"PERCENTAGE_SPLIT","value":"5"}]}]}`.
`--rules` takes one rule object, nested at most two levels.

```bash
mkdir -p .flagsmith
cp <skill>/assets/percent-split.rules.json .flagsmith/rollout.checkout-v2.json
flagsmith segment create rollout:checkout-v2 --rules @.flagsmith/rollout.checkout-v2.json \
  --description "5% rollout of checkout-v2"
flagsmith flag update checkout-v2 --enable --segment rollout:checkout-v2   # a segment alone changes nothing
flagsmith flag get checkout-v2 --segment rollout:checkout-v2 --jq '{enabled,priority,segment}'
```

Commit `.flagsmith/rollout.checkout-v2.json` beside `flagsmith.json`: it is the
reviewable record of what is live.

Pick the two standing probes now, at the narrowest rung (~1 identity in 20 at 5%):

```bash
flagsmith eval checkout-v2 --identity probe-7 --jq '.flags | to_entries[0].value.enabled'
```

Sweep `probe-1…probe-200` until one resolves `true` (`in`) and one `false`
(`out`); loop in `references/cli-reference.md#run-recipes`. Those ids stay for
every later rung: `in` must resolve `true` at every rung and must never fall out.
An `out` probe turning `true` as the split widens is arithmetic, not a fault —
an `in` probe turning `false`, or the segment id changing, is the evidence that
users were re-bucketed. Leave one empty only if the sweep hit its cap, and say so.

## Phase 5 — Widen, one rung at a time

Ladder 5 → 25 → 50 → 100. Three steps per rung: never skip step 2, never move two
rungs in one command.

1. **Mutate** — edit the committed file so the segment id survives:

```bash
jq --arg p 25 '.rules[0].conditions[0].value = $p' .flagsmith/rollout.checkout-v2.json > .flagsmith/r.json \
  && mv .flagsmith/r.json .flagsmith/rollout.checkout-v2.json
flagsmith segment update rollout:checkout-v2 --rules @.flagsmith/rollout.checkout-v2.json
```

   `segment update --rules` replaces the whole tree, so the PR shows exactly what
   is live. Widening never deletes the segment.

2. **Verify the config**, not the intention:

```bash
flagsmith flag get checkout-v2 --segment rollout:checkout-v2 --jq '"override=\(.enabled) priority=\(.priority)"'
flagsmith segment get rollout:checkout-v2 --jq '[.. | select(type=="object" and .operator=="PERCENTAGE_SPLIT") | .value] | join(",")'
```

3. **Verify behaviour**: `in` → `true`, and any probe still outside the split →
   `false`. Then compare the rung's health window against the Phase-1 criteria
   using the repo's own telemetry. Report the numbers you read and their window.

Widening is not automatic: pause on any criterion breach and go to Rollback.

## Phase 6 — Promote, then remove the scaffolding

A split only reaches identified users, so 100% is not done:

```bash
flagsmith flag update checkout-v2 --enable                            # default on for everyone
flagsmith flag delete checkout-v2 --segment rollout:checkout-v2 --yes # override gone
flagsmith segment delete rollout:checkout-v2 --yes                    # segment gone
flagsmith flag get checkout-v2 --jq '{enabled,segment_overrides,identity_overrides}'   # 0/0
```

Keep the flag until the code stops referencing it: delete the guarded branch in a
follow-up PR, confirm
`flagsmith flag list --json --jq '.[] | select(.feature=="checkout-v2") | .code_references'`,
then `flagsmith feature update checkout-v2 --archive`. One-line note in the PR:
flag name, final state, date.

## Rollback

**Kill switch = disable the segment override, not the environment default.**
Precedence is identity → segment (by priority) → default, so `flag disable` on the
default does *nothing* while an enabled override matches.

```bash
flagsmith flag update checkout-v2 --disable --segment rollout:checkout-v2
flagsmith flag get checkout-v2 --segment rollout:checkout-v2 --jq '.enabled'                   # false
flagsmith eval checkout-v2 --identity <probe-in> --jq '.flags | to_entries[0].value.enabled'  # false
```

Exposure stops within one SDK refresh. Then, in order:

1. Disable the environment default as well, in case anything else enabled it:
   `flagsmith flag disable checkout-v2`.
2. Clear stray identity overrides: `flagsmith flag list --feature checkout-v2 --identities`,
   then `flagsmith flag delete checkout-v2 --identifier <id>` for each.
3. Revert the commit only if the code itself misbehaves — a flag cannot recall
   queued work or paths that never read it.
4. Fix forward: re-enable the existing override rather than building a second one —
   `flagsmith flag update checkout-v2 --enable --segment rollout:checkout-v2`.
   Recreate the segment only if you deleted it, and re-pick the probes if you do.
5. Record flag, segment id, percentage at rollback, probe ids and timestamp — as a
   comment or incident note, even when the rollback worked.

## Token discipline

- `--jq` (or `--json | jq`) on every read; never a bare `--json` list.
- `flag get` for one flag; a list projection only to answer "does it exist".
- One `flag get` + one `segment get` per rung; never re-read the flag list.
- `scripts/release-state.sh` is four lines of state; each probe step prints one line.

## Reference

- `references/cli-reference.md` — commands, flags, output shapes, exit codes, and
  run recipes (probe sweep, widening variants, rollback escalation).
- `references/rollout-mechanics.md` — bucketing, precedence, segment scope, and
  why each rail exists.
