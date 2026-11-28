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
flagsmith segment get rollout:checkout-v2 --jq '[.. | select(.operator=="PERCENTAGE_SPLIT") | .value] | join(",")'

# every flag with a segment override, name only
flagsmith flag list --json --jq '.[] | select(.segment_overrides > 0) | .feature'

# resolved boolean for a probe identity
flagsmith eval checkout-v2 --identity probe-7 --jq '.flags | to_entries[0].value.enabled'
```

## Mistakes that cost a rollout

| Symptom | Cause |
| --- | --- |
| `flag disable` had no effect | an enabled segment override outranks the environment default |
| Percentage rollout reaches nobody | reads are unidentified, or no segment override binds the segment |
| `--rules` rejected with exit 2 | array passed instead of one rule object, or three levels of nesting |
| Segment edit re-bucketed users | the segment was deleted and recreated, so it got a new id |
| Override "disappeared" | `flag delete` removed the override, not the flag |
| Values look stale in a service | local-evaluation SDKs need a refresh/poll before a change is visible |
