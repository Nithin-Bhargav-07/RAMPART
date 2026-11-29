# Flagsmith CLI reference (v2.0.0)

Everything here was checked against `flagsmith-cli` v2.0.0 (`flagsmith --version`)
and the published command reference at https://flagsmith.github.io/flagsmith-cli/.
Flag *writes* need Flagsmith **2.263.0 or newer** on the server; reads work
against any instance.

## Install & context

```bash
brew install Flagsmith/tap/flagsmith
curl -fsSL https://get.flagsmith.com | sh      # → $HOME/.local/bin
npm install -g @flagsmith/cli
```

| Need | How |
| --- | --- |
| Bind this directory | `flagsmith init` → writes `flagsmith.json` (project + environment, no secrets) |
| Show resolved context | `flagsmith config` (each value and where it came from) |
| Auth | `flagsmith login` (OAuth PKCE) or `FLAGSMITH_API_KEY` (Management API) |
| SDK-only auth | `FLAGSMITH_ENVIRONMENT_KEY` |
| Self-hosted | `--api-url` / `FLAGSMITH_API_URL`; key var is mangled: `https://flagsmith-staging.com:8000` → `FLAGSMITH_API_KEY_flagsmith__staging_com_8000` |
| Environment select | `-e/--environment` (a client-side SDK key) or the `flagsmith.json` binding |
| Never prompt | `--no-input` (fails instead of prompting/opening a browser) |

Global flags available on every command: `--json`, `--jq <expr>` (implies
`--json`), `--yes`, `--no-input`, `--project`, `--organisation`, `--api-url`,
`--sdk-api-url`, `--config-path`.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | success |
| 1 | runtime/API/auth failure (a hint line on stderr explains the fix) |
| 2 | usage error — bad flags/args, or `--rules` nesting deeper than 2 levels |

`flagsmith eval <feature> --test` exits **non-zero when the flag is disabled** —
use it to gate a script or a CI step; do not use it as a health check.

## Commands used by this skill

### Features (project-level)

```bash
flagsmith feature list [--include-archived]
flagsmith feature get <feature>                     # + variants
flagsmith feature create <name> [--description D] [--value V] [--enabled] [--variants @f]
flagsmith feature update <feature> [--description D] [--archive | --unarchive]
flagsmith feature delete <feature>
flagsmith feature variant list|add|update|delete <feature>
```

JSON (`feature list --json`): array of
`{"id","name","description?","type","default_value","enabled","variants"?}`.
`type` is `STANDARD` / `MULTIVARIATE`.

### Flags (environment-level state)

```bash
flagsmith flag list                                   # every flag in this environment
flagsmith flag list --segment <id|name>                # only that segment's overrides
flagsmith flag list --feature <f>                      # that feature's overrides, by priority
flagsmith flag list --feature <f> --identities         # its identity overrides instead
flagsmith flag get <feature> [--segment <id|name>] [--identifier <id>]
flagsmith flag update <feature> [--enable|--disable] [--value V] [--type string|integer|boolean] \
    [--weight key=PCT ...] [--segment <id|name>] [--identifier <id>] [--priority N]
flagsmith flag enable|disable <feature> [--segment ...] [--identifier ...]
flagsmith flag delete <feature> --segment <id>|--identifier <id>   # deletes an override only
flagsmith flag reorder <feature>
```

`flag update --segment` **creates the override if it does not exist yet**, using
the next free priority; `--priority` may only be used with `--segment`.
`flag delete` refuses to run without `--segment` or `--identifier` — it can never
delete the feature.

JSON (`flag get --json`):

```json
{"feature":"checkout-v2","type":"STANDARD","description":"...","enabled":true,
 "value":null,"segment_overrides":1,"identity_overrides":0,
 "code_references":2,"lifecycle_stage":"new"}
```

With `--segment` it returns the segment view instead:

```json
{"feature":"checkout-v2","type":"STANDARD",
 "segment":{"id":42,"name":"rollout:checkout-v2"},
 "priority":0,"enabled":true,"value":null}
```

`flag list --json` is an array of the first shape. `code_references` is the
count Flagsmith knows about — useful when deciding a flag is dead.

### Segments (project-level, shared by all environments)

```bash
flagsmith segment list [--include-feature-specific]
flagsmith segment get <id|name>                 # rule tree
flagsmith segment create <name> --rules @rules.json [--description D] [--feature <f>]
flagsmith segment update <id|name> --rules @rules.json | --description D | --feature <f>
flagsmith segment delete <id|name> --yes
```

`--rules` accepts `@path`, `-` (stdin), or an inline JSON string. It takes **one
rule object**, which the CLI wraps in the API's array — not an array:

```json
{"type":"ALL","rules":[{"type":"ANY","conditions":[{"operator":"PERCENTAGE_SPLIT","value":"5"}]}]}
```

Constraints: nesting is capped at two levels (`ALL` of `ANY` groups of
conditions); `type` is `ALL` / `ANY` / `NONE`; `segment update --rules`
**replaces the whole tree**; project segments are shared across every
environment, feature-specific ones are not (`--feature`).

Operators: `EQUAL`, `NOT_EQUAL`, `GREATER_THAN`, `GREATER_THAN_INCLUSIVE`,
`LESS_THAN`, `LESS_THAN_INCLUSIVE`, `CONTAINS`, `NOT_CONTAINS`, `REGEX`,
`PERCENTAGE_SPLIT`, `MODULO` (`divisor|remainder`), `IS_SET`, `IS_NOT_SET`, `IN`.
All case-sensitive; `IN` accepts a JSON array on input.

JSON (`segment list --json`): array of
`{"id","name","description?","feature?","rules":{"type","conditions?","rules?":[...]}}`.

### Evaluate (an SDK's view)

`eval` is an alias of `evaluate`; both are shown below as `eval`.

```bash
flagsmith eval [feature] [--identity <id>] [--trait k=v ...] [--persist] [--js] [--test]
```

JSON: `{"$schema":"...","flags":{"<name>":{"name","enabled","value","reason?","variant?"}}}`.
`--identity` is what makes segment overrides and percentage splits apply;
without it you get environment defaults. `--persist` writes the identity (and
traits) to Flagsmith — omit it for probes.

### Raw escape hatch

`flagsmith api <path>` calls any Management endpoint with the CLI's credentials
(`--sdk` for the SDK API). Use it only for something no command covers, and read
the response through `--jq`.

## Compact output recipes

```bash
# does the flag exist? (null = free)
flagsmith feature list --json --jq '[.[].name] | index("checkout-v2")'

# one flag's state, one line
flagsmith flag get checkout-v2 --jq '"\(.enabled) seg=\(.segment_overrides) id=\(.identity_overrides) refs=\(.code_references)"'

# the split value, wherever it sits in the tree
# (type=="object" is required: bare .. descends into numbers and jq errors on them)
flagsmith segment get rollout:checkout-v2 --jq '[.. | select(type=="object" and .operator=="PERCENTAGE_SPLIT") | .value] | join(",")'

# every flag with a segment override, name only
flagsmith flag list --json --jq '.[] | select(.segment_overrides > 0) | .feature'

# resolved boolean for a probe identity
flagsmith eval checkout-v2 --identity probe-7 --jq '.flags | to_entries[0].value.enabled'
```

## Run recipes

Longer forms of the commands in `SKILL.md`. Nothing here is required for a
routine rung; it is the escape hatch when a sweep, an edit or a recovery needs
more than one command.

### Probe sweep (pick `in` / `out` at 5%)

Run once, at the narrowest rung, after the segment override is bound:

```bash
in=""; out=""
for i in $(seq 1 200); do
  v=$(flagsmith eval checkout-v2 --identity "probe-$i" --jq '.flags | to_entries[0].value.enabled')
  if [ "$v" = "true" ]; then in=${in:-probe-$i}; else out=${out:-probe-$i}; fi
  [ -n "$in" ] && [ -n "$out" ] && break
done
echo "in=$in out=$out"
```

`probe-7` alone only tells you that one identity's answer. Keep the pair; re-using
the same two ids is what makes a later rung comparable. If the loop exits with
one side empty, the split is narrower than the sweep — say so rather than
inventing a probe.

Reading the pair across rungs: a widening split is a range, so the `out` probe of
a 5% rung legitimately turns `true` once the value passes its bucket — there is no
probe that stays out until 100%, because 100% admits everyone. The stable signal is
the `in` probe (always `true`, never falling out) plus the segment id (constant).
That is why re-picking probes mid-rollout destroys the comparison: a new id
re-buckets every identity and even `in` can drop out.

### Widening variants

`jq` rewriting the committed file is the default. Alternatives, and when they bite:

```bash
# 1. in-place with a temp file (portable; what SKILL.md shows)
jq --arg p 25 '.rules[0].conditions[0].value = $p' .flagsmith/rollout.checkout-v2.json \
  > .flagsmith/r.json && mv .flagsmith/r.json .flagsmith/rollout.checkout-v2.json

# 2. stdin, no temp file (GNU-compatible jq; writes before reading is done on some shells)
flagsmith segment update rollout:checkout-v2 --rules - <<< "$(jq --arg p 25 '.rules[0].conditions[0].value = $p' .flagsmith/rollout.checkout-v2.json)"

# 3. inline JSON (fine for a one-off, but nothing in git records what is live)
flagsmith segment update rollout:checkout-v2 --rules '{"type":"ALL","rules":[{"type":"ANY","conditions":[{"operator":"PERCENTAGE_SPLIT","value":"25"}]}]}'
```

`--rules` takes one rule **object**, not an array, and refuses more than two
levels of nesting (exit 2). `segment update --rules` replaces the whole tree, so
a hand-written variant that omits a condition silently deletes it.

### Promote and clean up

```bash
flagsmith flag update checkout-v2 --enable
flagsmith flag delete checkout-v2 --segment rollout:checkout-v2 --yes
flagsmith segment delete rollout:checkout-v2 --yes
flagsmith flag get checkout-v2 --jq '{enabled,segment_overrides,identity_overrides}'
```

`flag delete` without `--segment`/`--identifier` is a usage error — it can never
delete the feature. Verify `0/0` before believing the cleanup landed; an identity
override left over from testing still outranks the default afterwards.

### Rollback escalation

```bash
# 1. stop exposure (the kill switch)
flagsmith flag update checkout-v2 --disable --segment rollout:checkout-v2

# 2. belt and braces: the environment default
flagsmith flag disable checkout-v2

# 3. stray identity overrides
flagsmith flag list --feature checkout-v2 --identities
flagsmith flag get checkout-v2 --identifier <id> --jq '{enabled,value}'
flagsmith flag delete checkout-v2 --identifier <id>

# 4. fix forward: re-enable the override that already exists
flagsmith flag update checkout-v2 --enable --segment rollout:checkout-v2
```

Never create a second `rollout:` segment to recover from a bad rung: it gets a
new id and re-buckets everyone, which defeats the comparison the probes were
chosen for. Reuse the existing one.

## Mistakes that cost a rollout

| Symptom | Cause |
| --- | --- |
| `flag disable` had no effect | an enabled segment override outranks the environment default |
| Percentage rollout reaches nobody | reads are unidentified, or no segment override binds the segment |
| `--rules` rejected with exit 2 | array passed instead of one rule object, or three levels of nesting |
| Segment edit re-bucketed users | the segment was deleted and recreated, so it got a new id |
| Override "disappeared" | `flag delete` removed the override, not the flag |
| Values look stale in a service | local-evaluation SDKs need a refresh/poll before a change is visible |
