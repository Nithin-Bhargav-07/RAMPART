# Rollout mechanics

Why each step of the skill exists. Get these five rules right and a Flagsmith
rollout behaves predictably; get one wrong and the flag looks like it works while
traffic flows somewhere else.

## 1. Precedence decides what "off" means

```
identity override  >  segment overrides (by priority, first match wins)  >  environment default
```

Consequences:

- Disabling the environment default does **not** stop a rollout that is driven by
  an enabled segment override. The kill switch is the segment override.
- Turning the environment default on at 100% is what removes the dependency on
  identification — but only after the override is gone does the default actually
  decide anything for that cohort.
- A stale identity override (from a manual test weeks ago) silently outranks
  every rollout decision. Check `flag list --feature <f> --identities` before
  blaming the split.

## 2. Percentage split is per identity, and deterministic

- The `PERCENTAGE_SPLIT` condition is the only operator that needs no trait: the
  engine hashes `(segment id, identity key)` into `0.0–1.0` and compares against
  `value / 100`.
- Because the segment id is an input, **deleting and recreating the rollout
  segment re-buckets everyone**. Widening means editing the value on the same
  segment (same id), which is why a 10% user stays in at 25% and some users drop
  out if you narrow.
- Because the identity key is the other input, **unidentified reads never enter
  the split**. Server-side calls without an identity, cron jobs, and health checks
  all see the environment default. If those paths must stay off, keep the default
  off until the end.
- Buckets are consistent across environments and SDKs — the same user is in the
  same bucket in staging and production for that segment.
- Values are integers 1–100. `0` is not a pause; disable the override instead.

## 3. Segments are project-level, overrides are environment-level

| Thing | Scope | Implication |
| --- | --- | --- |
| Feature | Project | created/archived/deleted once, for all environments |
| Segment + rules | Project | one `rollout:<flag>` segment is shared by staging and production |
| Segment override (state, priority) | Environment | staging can be at 100% while production sits at 5% |
| Identity | Environment | test identities do not exist in production |

This is why the skill binds the same segment separately per environment and why
"enable it in production" is a `flag update --segment` in the production context,
not a new segment.

## 4. Rule order inside a segment, and override order on a feature

- Conditions inside one rule group are OR'd for `ANY`, AND'd for `ALL`; groups
  are AND'd in order.
- A feature with several segment overrides evaluates them by priority — the first
  matching override decides. A 5% cohort override placed above a "beta testers"
  override will hide the beta override from anyone who matches both.
- `--priority` only applies together with `--segment`, so it is available when you
  need to slot the rollout below a targeted override.

## 5. A flag only kills code that reads it

A rollout's blast radius is the set of code paths that evaluate the flag:

- Anything not behind the flag keeps running at 100% regardless of percentage.
- Work already queued (jobs, retries, webhooks) is not recalled by a flag change.
- Local-evaluation SDKs cache the environment document; exposure stops on their
  next refresh, not instantly. Know the poll interval before declaring a rollback
  complete.
- Client-side SDKs expose flags to end users; a kill switch hides the UI but does
  not undo a write the feature already performed.

## Why the rails exist

The five rules in `SKILL.md` are each one failure that is silent rather than loud:

| Rail | What goes wrong without it |
| --- | --- |
| Confirm the environment first | The write succeeds in the wrong environment; there is no undo prompt and no audit trail pointing at you |
| Human approval before every mutation | An agent with `--yes` can widen a rollout or delete an override in one turn, faster than a human can read the plan |
| Never `feature delete` | It takes variants, overrides and history with it; `--archive` retires the flag and keeps the record |
| Never recreate the segment | New segment id → new hashes → every user moves, so a "5% → 25%" looks like a broken deploy |
| No rung without verification | The flag read says the config is right; it says nothing about error rate, so "healthy" becomes a guess |

The recurring theme: Flagsmith will accept almost any write, and the failure shows
up as traffic going somewhere unexpected rather than as an error.

## Defaults and limits worth knowing

- 500 segments per project, 2000 segment overrides per environment, 100 rules per
  segment override, 1000 bytes per rule value.
- Segment rule operators must be supported by the SDK's version in local
  evaluation mode; an unrecognised operator evaluates to `false` silently, which
  looks exactly like "0% rollout".
- `PERCENTAGE_SPLIT` is available in every Flagsmith SDK; `MODULO` and `IN` need
  reasonably recent ones.
