# Companion Agent Skill — `flagsmith-safe-release`

**Location:** [`.agent/skills/flagsmith-safe-release/`](../.agent/skills/flagsmith-safe-release/SKILL.md)

`flagsmith-safe-release` is a standalone, independently evaluable Agent Skill shipped alongside RAMPART. It teaches coding agents how to execute a complete, operator-approved feature rollout lifecycle using the **Flagsmith CLI (`v2+`)**, `git`, and `jq`.

---

## 1. Overview

Shipping a feature behind a flag involves far more than toggling a boolean in a dashboard. Teams must create the flag dark, guard all entry points with a safe fallback, bind a deterministic percentage split, pick stable probe identities, widen one rung at a time while checking telemetry, keep a working kill switch ready at every rung, promote to the environment default, and clean up dead scaffolding.

`flagsmith-safe-release` codifies that entire lifecycle into structured instructions, deterministic helper scripts, rule templates, and reference guides so an AI coding agent can assist engineers safely without improvising Flagsmith semantics.

---

## 2. Motivation

A skill covering a single CLI command (such as `flagsmith flag update`) leaves the hardest operational failure modes unsolved:
- **Broken Kill Switches:** In Flagsmith, disabling the environment default does **nothing** while an enabled segment override matches. The real kill switch is disabling the segment override.
- **User Re-Bucketing:** Deleting and recreating a percentage-split segment changes the segment ID, which re-hashes and re-buckets every user mid-rollout.
- **Unidentified Code Paths:** Percentage splits only apply to **identified** identities; unidentified server-side calls, cron jobs, and health checks read the environment default.
- **Token Bloat:** Dumping `flag list --json` on large projects wastes thousands of context tokens when the agent only needs four lines of rollout state.

By encoding the complete release workflow and Flagsmith's precedence rules, the skill prevents these mistakes before they happen.

---

## 3. Architecture

The skill is packaged under `.agent/skills/flagsmith-safe-release/`:

| File | Role |
| :--- | :--- |
| [`SKILL.md`](../.agent/skills/flagsmith-safe-release/SKILL.md) | Core workflow instructions (Phases 0–6, Rollback, Safety rails, Token discipline) — 2,345 tokens |
| [`scripts/release-state.sh`](../.agent/skills/flagsmith-safe-release/scripts/release-state.sh) | Read-only Bash helper that summarizes git branch/dirty state, flag overrides, and segment split in 4 compact lines |
| [`assets/percent-split.rules.json`](../.agent/skills/flagsmith-safe-release/assets/percent-split.rules.json) | Canonical 2-level Flagsmith rule tree (`ALL` → `ANY` → `PERCENTAGE_SPLIT` = `5%`) |
| [`references/cli-reference.md`](../.agent/skills/flagsmith-safe-release/references/cli-reference.md) | Verified `flagsmith-cli` v2.0.0 commands, JSON shapes, `--jq` usage, and exit codes |
| [`references/rollout-mechanics.md`](../.agent/skills/flagsmith-safe-release/references/rollout-mechanics.md) | Flagsmith evaluation precedence, deterministic bucketing, segment vs. override scoping, and blast-radius rules |

---

## 4. End-to-End Workflow

`SKILL.md` structures every release into seven explicit phases plus an escalation rollback path:

```text
plan → create flag → guard code → bind % override → 5% → 25% → 50% → 100% → promote → clean up
                                    └──────────── kill switch ready at every rung ───────────┘
```

1. **Phase 0 — Ground (Read-Only):** Run `flagsmith config`, check `git branch --show-current && git status --porcelain`, and run `scripts/release-state.sh <flag>` if the flag already exists.
2. **Phase 1 — Plan:** Propose flag name (kebab-case, checked for uniqueness), target environment, percentage rungs, measurable success/abort criteria, and the exact kill-switch command. Wait for human confirmation.
3. **Phase 2 — Create Dark:** Create the feature (`flagsmith feature create <name>`) without `--enabled`, so it starts off across all environments.
4. **Phase 3 — Guard Code:** Wrap the new behavior in a single flag check defaulting to the old path on absent/erroring evaluations, covering every entry point (HTTP handlers, workers, cron). Verify fallback with `flagsmith eval`.
5. **Phase 4 — Bind Percentage Override:** Copy `assets/percent-split.rules.json` to `.flagsmith/rollout.<flag>.json`, create segment `rollout:<flag>`, bind it via `flagsmith flag update <flag> --enable --segment rollout:<flag>`, commit the rules JSON, and select two standing probe identities (`in` and `out`).
6. **Phase 5 — Widen One Rung at a Time (5 → 25 → 50 → 100):** Update the committed `.flagsmith/rollout.<flag>.json` with `jq` and run `flagsmith segment update` (preserving the segment ID so buckets never shift). Verify config (`flag get`, `segment get`), probe stability, and repository telemetry/Guard metrics before advancing.
7. **Phase 6 — Promote & Clean Up:** Enable the environment default (`flagsmith flag update <flag> --enable`), delete the segment override and rollout segment, remove the guarded code branch in a follow-up PR, verify `code_references` is empty, and archive (never delete) the feature (`flagsmith feature update <flag> --archive`).
8. **Rollback:** Disable the segment override (`flagsmith flag update <flag> --disable --segment rollout:<flag>`), verify `enabled == false` and probe evaluation, escalate to disabling the environment default or clearing identity overrides if needed, and record an incident note.

---

## 5. Flagsmith CLI Integration

The skill is built around `flagsmith-cli` (`v2.0.0`+, with Flagsmith server `>= 2.263.0` for writes):
- Uses `flagsmith.json` (project/environment binding) and `FLAGSMITH_API_KEY` / `flagsmith login`.
- Passes `--jq` (or pipes `--json | jq`) on read commands to extract only the required fields.
- Uses `@path` rule files (`.flagsmith/rollout.<flag>.json`) so the exact deployed rule tree is tracked in Git alongside application code.
- `scripts/release-state.sh` combines `git`, `flagsmith flag get`, `flagsmith flag get --segment`, and `flagsmith segment list --json | jq` into a single 4-line status check with explicit exit codes (`0` OK, `2` usage, `3` CLI missing, `4` unreadable/auth, `5` `jq` missing).

---

## 6. Safety Guarantees & Boundaries

- **Target Verification:** Requires `flagsmith config` before the first mutation so writes never land in the wrong environment.
- **Explicit Human Approval:** The agent must ask in chat before every mutating command on a shared environment, naming the command and flag (`--yes` only satisfies the CLI prompt, never human approval).
- **No Feature Deletion or Segment Recreation:** Uses `--archive` for retirement and `segment update` for widening to prevent losing config or re-bucketing users.
- **No Fabricated Health:** A rung is never reported healthy from a flag read alone; the agent must check actual repo telemetry or Guard assessments.

---

## 7. Installation & Invocation

### Prerequisites
- `flagsmith` CLI v2+ (`brew install Flagsmith/tap/flagsmith` or `curl -fsSL https://get.flagsmith.com | sh`)
- `jq` and `git`
- Authenticated Flagsmith context (`flagsmith login` or `FLAGSMITH_API_KEY`, plus `flagsmith init` in the repo)

### Skill Discovery & Usage
The skill is already placed in the workspace at `.agent/skills/flagsmith-safe-release/`. Compatible coding agents automatically discover skills under `.agent/skills/` from the YAML frontmatter (`name: flagsmith-safe-release`) in `SKILL.md`.

---

## 8. Example Prompt

> *"Use the `flagsmith-safe-release` skill to put the new `checkout-v2` flow behind a Flagsmith feature flag in our development environment. Start with a plan, create the flag dark, guard the checkout handler, and set up a 5% rollout with standing probes."*

---

## 9. Token Efficiency

Measured with the `cl100k_base` tokenizer:
- `SKILL.md` is **2,345 tokens / 9,288 B** — down from 2,889 tokens / 11,583 B, a **18.8% reduction**. It is written as checklists for Phases 0–6 so every command, sequencing step and verification stays inline; a routine 5% → 100% run needs no reference file at all.
- `references/cli-reference.md` (2,937 tokens) holds the multi-command run recipes — probe sweep, widening variants, promote/clean-up, rollback escalation — plus install/auth detail. `references/rollout-mechanics.md` (1,176 tokens) holds the reasoning behind each safety rail. Both load only when a step points at them.
- Every read command uses `--jq` filtering instead of dumping raw `flag list --json` payloads.
- `scripts/release-state.sh` compresses git + flag + override + segment split state into 4 lines (~56 tokens for a sample report).

---

## 10. Testing & Limitations

- **Verified Artifacts:** The skill's CLI commands, JSON schemas, exit codes, and precedence rules were verified against `flagsmith-cli` v2.0.0 documentation and Flagsmith rollout mechanics (`references/cli-reference.md`, `references/rollout-mechanics.md`).
- **No Automated Live CLI Suite in `tests/`:** Because executing `flagsmith-safe-release` mutates a live Flagsmith project/environment and requires `flagsmith` CLI authentication (`FLAGSMITH_API_KEY`), there are no automated pytest runs in `tests/` executing live `flagsmith` CLI mutations.
- **Offline Workflow Validation:** The exact commands `SKILL.md` prescribes were executed in order against an offline stub of the CLI that models feature defaults, segment overrides and `PERCENTAGE_SPLIT` bucketing: dark create → guarded read → 5% bind → probe sweep → 25/50/100 rungs → promote → override/segment cleanup → archive, plus the rollback path (kill switch, escalation, fix-forward) and the script's exit codes 0/2/3/4/5. 37/37 assertions passed. This proves sequencing and verification logic, not live Flagsmith API compatibility.
- **Independent Companion Tool:** Unlike RAMPART's Guard/Gate/Chronicle web application (which is read-only toward Flagsmith), this skill is an operator-driven CLI workflow for coding agents.
