# RAMPART — Variant-Aware Instrumentation Feasibility

## Executive conclusion

The smallest practical MVP is a **thin wrapper around the application's existing
Flagsmith client**, implemented first for one server-side stack (Python is the
most straightforward candidate). The wrapper should:

1. evaluate a flag through the official SDK;
2. record the resulting `feature_name`, `variant` (or an explicit control
   value), and experiment metadata in request-local context;
3. attach only bounded, non-user labels to application metrics;
4. emit the outcome when the request completes.

This keeps the selected result and the request outcome in the same process and
avoids trying to join Prometheus data with Flagsmith evaluations after the
fact. It requires application changes, but only at the Flagsmith client
construction/access boundary plus one request-metrics integration point.

Prometheus does not automatically know which variant handled a request.
Flagsmith SDK analytics count evaluations, but they do not turn arbitrary
application health metrics into variant-labelled metrics.

## Evidence scope

The SDK findings below use current official documentation and the official
`Flagsmith` repositories. Source links point at moving `main` branches and
therefore should be pinned to a release before production implementation.
The existing repository investigation is used for the API and environment
document boundaries; customer application code and deployment-specific
Prometheus configuration remain external.

## 1. Official SDK capabilities

### Comparison

| SDK | Evaluation and identity | Variant access | Local evaluation | Instrumentation assessment |
|---|---|---|---|---|
| JavaScript / Node.js | `hasFeature`, `getValue`, `getAllFlags`; `identify(identifier, traits?, transient?)`; `getExperimentFlag` | `getAllFlags()[key]` returns the structured feature object, including optional `variant`; `getValue(key)` returns the assigned value, not necessarily a variant key | The official JS repository supports cached/default state and SSR/isomorphic use. The browser SDK commonly fetches evaluated flags remotely; server-side local-evaluation details depend on the package/configuration in use | Wrap `getAllFlags` or the structured result where variant metadata is required; do not rely on `getValue` alone if value and variant are distinct |
| React | Official React support is in `react.tsx` in the JS repository; `FlagsmithProvider`, `useFlags`, `useExperiment` | `useFlags` returns `enabled`, `value`, optional `variant`, and experiment data; `useExperiment` returns the evaluated feature | Uses the underlying JS client and provider state; server-state hydration/caching can avoid an initial fetch, but this is not proof of server-side local evaluation | A React hook can expose the evaluation to application code, but request attribution is difficult for browser-only telemetry; prefer server-side instrumentation for RAMPART |
| Python | `get_environment_flags`; `get_identity_flags(identifier, traits=None, transient=False)`; `Flags.get_flag`, `is_feature_enabled`, `get_feature_value` | `Flag.variant`; also `Flag.value`, `reason`, feature ID/name, and optional experiment metadata | `enable_local_evaluation=True` evaluates an environment document in-process; remote mode calls the identity/environment API | Strong MVP candidate: wrap `get_flag` and preserve the returned object in request-local state |
| Java | `getEnvironmentFlags`; `getIdentityFlags(identifier, traits, transient)`; `Flags.getFlag`; `getExperimentFlag` | `Flag` exposes enabled/value/variant/reason/experiment metadata; `getExperimentFlag` can record an exposure | `getShouldUseEnvironmentDocument()` selects local context evaluation versus API evaluation | Reliable structured result, but more implementation effort for a hackathon than Python |

### JavaScript / Node.js

**Verified source and documentation**

- Official documentation: [JavaScript SDK](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript).
- Official repository: [flagsmith-js-client](https://github.com/Flagsmith/flagsmith-js-client).
- `IFlagsmithFeature` in
  [`types.d.ts`](https://github.com/Flagsmith/flagsmith-js-client/blob/main/types.d.ts#L15-L28)
  contains `enabled`, `value`, optional `variant`, `reason`, and optional
  experiment metadata.
- `getValue` and `getAllFlags` are declared in
  [`types.d.ts`](https://github.com/Flagsmith/flagsmith-js-client/blob/main/types.d.ts#L265-L297).
- `identify` is implemented in
  [`flagsmith-core.ts`](https://github.com/Flagsmith/flagsmith-js-client/blob/main/flagsmith-core.ts#L619-L641).
- `getExperimentFlag` is declared in
  [`types.d.ts`](https://github.com/Flagsmith/flagsmith-js-client/blob/main/types.d.ts#L345-L348).

Example:

```js
flagsmith.identify("user-123", { plan: "pro" });
const evaluated = flagsmith.getAllFlags()["checkout_redesign"];
const variant = evaluated?.variant;
const value = evaluated?.value;
```

`getValue("checkout_redesign")` is useful when the application only needs the
remote-config/variant value. It is not sufficient by itself to prove that a
separate variant key was available. A wrapper that needs experiment metadata
should capture the structured feature object from `getAllFlags()` or the
experiment-specific API.

The JS SDK also has evaluation-count analytics. The documented analytics path
counts flag evaluations and sends aggregate counts; it is not an application
request outcome stream. See [Flag analytics](https://docs.flagsmith.com/managing-flags/flag-analytics).

### React

React is not a separate official repository in the evidence reviewed; it is
implemented in the official JS SDK repository:
[`react.tsx`](https://github.com/Flagsmith/flagsmith-js-client/blob/main/react.tsx).

- `FlagsmithProvider` initialises the client and can hydrate server state.
- `useFlags` returns per-flag data including `enabled`, `value`, optional
  `variant`, and experiment information:
  [`react.tsx`](https://github.com/Flagsmith/flagsmith-js-client/blob/main/react.tsx#L141-L188).
- `useExperiment` uses `getExperimentFlag` and deduplicates exposure handling:
  [`react.tsx`](https://github.com/Flagsmith/flagsmith-js-client/blob/main/react.tsx#L191-L240).

This is sufficient to display or send a variant to an application telemetry
layer. It does not by itself associate a browser-side evaluation with a
server-side request metric. For a React application whose health is measured
on the server, the server must receive a bounded variant context or the
instrumentation must use server-side Flagsmith evaluation.

### Python

**Verified source and documentation**

- Official documentation: [server-side SDK](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side).
- Official repository: [flagsmith-python-client](https://github.com/Flagsmith/flagsmith-python-client).
- Evaluation methods are in
  [`flagsmith.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/main/flagsmith/flagsmith.py#L278-L320).
- Result models are in
  [`models.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/main/flagsmith/models.py#L80-L120).
- Local evaluation context handling is in
  [`local_evaluation.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/main/flagsmith/local_evaluation.py#L76-L121).

Example:

```python
flags = flagsmith.get_identity_flags(
    "user-123",
    traits={"plan": "pro"},
    transient=True,
)
flag = flags.get_flag("checkout_redesign")

enabled = flag.enabled
value = flag.value
variant = flag.variant
experiment_id = flag.experiment.id if flag.experiment else None
```

The SDK's `Flag` model contains `enabled`, `value`, `feature_id`,
`feature_name`, optional `variant`, optional `reason`, and optional experiment
metadata. `DefaultFlag` is a fallback result and has no real assigned variant;
the wrapper must record it as `control` or `unknown`, according to the policy,
not as a treatment.

Remote identity evaluation obtains evaluated flags from the API and may
persist traits unless `transient=True` is selected. Local evaluation uses the
environment document and the local flag engine, adding the identity and traits
to the evaluation context. The same application-level `Flag` shape is
available in both modes, but freshness depends on environment-document refresh
and remote failures/default handling.

### Java

**Verified source and documentation**

- Official documentation: [server-side SDK](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side).
- Official repository: [flagsmith-java-client](https://github.com/Flagsmith/flagsmith-java-client).
- `getEnvironmentFlags` and `getIdentityFlags` are in
  [`FlagsmithClient.java`](https://github.com/Flagsmith/flagsmith-java-client/blob/main/src/main/java/com/flagsmith/FlagsmithClient.java#L90-L190).
- `getExperimentFlag` and exposure handling are in
  [`FlagsmithClient.java`](https://github.com/Flagsmith/flagsmith-java-client/blob/main/src/main/java/com/flagsmith/FlagsmithClient.java#L330-L410).

Example shape:

```java
Flags flags = client.getIdentityFlags("user-123", traits);
BaseFlag result = flags.getFlag("checkout_redesign");
// Use Flag rather than BaseFlag when variant and experiment metadata are needed.
```

The Java client chooses between an environment-document evaluation context and
the API for both environment and identity calls. Its experiment helper records
`$flag_exposure` only when the identity is enrolled, the flag is enabled, and a
variant is present. That exposure event is not the same thing as an HTTP
request health metric, so RAMPART still needs request instrumentation.

## 2. Instrumentation alternatives

| Approach | Integration effort | Attribution accuracy | Runtime overhead | Limitations |
|---|---:|---|---:|---|
| A. Manual labels | Low for one application, high across customers | High if the label is captured from the actual evaluation and carried through request context | Very low | Repeated code, inconsistent semantics, easy to label a configured value rather than the selected result |
| B. RAMPART SDK wrapper | Medium once per supported language | High for evaluations made through the wrapper; it sees the exact SDK result | Low: one wrapper call and bounded context storage | Only covers supported SDKs and code paths; bypassed/raw SDK calls are invisible |
| C. Framework middleware/helpers | Medium to high | High for framework-managed request paths, lower for background jobs and nonstandard execution | Low to medium | Framework-specific; middleware cannot discover evaluations that occurred before/after request context |
| D. Client library with request association | Highest | Potentially highest if it owns both evaluation and request outcome hooks | Medium: context, exposure queue and metric emission | More invasive, requires async/thread/context correctness and language-specific adapters |

**Recommendation:** Use B for the MVP, with a small C-style adapter for one
framework (for example, Python WSGI/ASGI request context). Do not start with a
general D implementation. Manual labels remain a useful fallback and reference
implementation.

## 3. Metric design

The following are **proposed RAMPART metric names**, not existing Flagsmith
metrics:

```text
rampart_http_requests_total{
  environment="production",
  feature="checkout_redesign",
  experiment="checkout_redesign_experiment",
  variant="treatment_a",
  outcome="success"
}

rampart_http_errors_total{
  environment="production",
  feature="checkout_redesign",
  experiment="checkout_redesign_experiment",
  variant="treatment_a",
  error_class="5xx"
}

rampart_http_request_duration_seconds{
  environment="production",
  feature="checkout_redesign",
  experiment="checkout_redesign_experiment",
  variant="treatment_a"
}
```

Recommended bounded labels:

- `environment`: deployment/environment identifier, not a user or identity;
- `feature`: a controlled feature key allowlist;
- `experiment`: stable experiment identifier or `"none"`;
- `variant`: stable variant key, `"control"`, `"disabled"`, or `"unknown"`;
- `outcome`/`error_class`: bounded status categories.

Never use user IDs, identity identifiers, email addresses, traits, request IDs,
or arbitrary flag values as Prometheus labels. A feature allowlist is important:
otherwise customer-controlled feature keys can still create an uncontrolled
series set.

### Multiple flags in one request

Do not concatenate all flags into one unbounded label. The MVP should emit one
bounded observation per **relevant experiment feature**. If several flags
influence the same request, use one of these explicit policies:

1. configure a primary experiment feature and attribute the request to it;
2. emit separate observations for each allowlisted feature, with a bounded
   maximum;
3. emit a predeclared combination label only for a small, fixed set of
   combinations.

The default recommendation is (1), because it keeps cardinality and causal
interpretation manageable. The wrapper should still record all evaluations
internally for debugging, without exporting them all as metric dimensions.

## 4. Attribution and correctness

### Request fails before completion

If the flag was evaluated and the request later fails, emit the error counter
and latency observation from the same request-local context. Do not emit only
successful exposures. If the flag was never evaluated, do not infer a variant
from the user's historical assignment.

### Multiple flags

Record each evaluation with feature and variant, but apply the configured
primary-feature policy when exporting health metrics. If causal attribution is
ambiguous, use `variant="mixed"` only as an explicitly defined bounded
category; do not pretend one flag caused the result.

### Traits or assignment change

Treat each evaluation result as authoritative for that request. Do not cache a
variant by identity beyond the SDK's own documented cache/context. Include a
new evaluation in the request context after `identify` or trait changes.
Remote persistent traits and local transient traits can produce different future
assignments; the instrumentation must not merge them by user ID.

### Evaluation outside HTTP

Use an explicit execution context for background jobs, messages and scheduled
work. Emit a separate workload metric or omit request metrics; do not attach a
stale HTTP request's variant to a later task.

### Local evaluation

The wrapper records the result regardless of whether the SDK evaluated through
the API or a local environment document. Add an internal source field for
debugging (`remote`, `local`, `default`) but do not use it as a high-cardinality
Prometheus label unless there is a specific analysis need. A stale local
document is an attribution/freshness risk and should be visible in logs or
diagnostic telemetry.

### No identity

Environment evaluation can produce an enabled state/value but cannot establish
an identity-specific assignment. Record `variant="environment"` or
`variant="unknown"` according to the metric contract. Never manufacture a
user-level treatment assignment from an environment-level response.

### Cached evaluation result

Caching is safe for attribution only when the cached object includes the
selected variant and is scoped to the same evaluation context. A cached
environment-level value must not be reused for an identity request. The
wrapper should capture an immutable snapshot at evaluation time:
`feature`, `enabled`, `value`, `variant`, `experiment`, and evaluation source.

## 5. Recommended MVP design

### Flow

```text
HTTP request
  -> create request-local evaluation context
  -> wrapper calls official Flagsmith SDK
  -> wrapper stores immutable feature snapshot
  -> application handles request
  -> middleware observes status/error/latency
  -> middleware exports bounded metric labels from the snapshot
  -> Prometheus scrapes application metrics
  -> RAMPART compares control and treatment series
```

The wrapper must be the only supported path for the instrumented experiment
feature. Existing direct SDK calls should be migrated for that feature, or the
reporting must explicitly be considered incomplete.

### Python-style example

```python
from dataclasses import dataclass
from contextvars import ContextVar

@dataclass(frozen=True)
class EvaluationSnapshot:
    feature: str
    experiment: str
    variant: str
    enabled: bool

current_evaluations: ContextVar[tuple[EvaluationSnapshot, ...]] = ContextVar(
    "rampart_evaluations", default=()
)

def evaluate(flagsmith, identity: str, feature: str) -> EvaluationSnapshot:
    flags = flagsmith.get_identity_flags(identity, transient=True)
    flag = flags.get_flag(feature)
    snapshot = EvaluationSnapshot(
        feature=feature,
        experiment=str(flag.experiment.id) if flag.experiment else "none",
        variant=flag.variant or ("control" if not flag.enabled else "unknown"),
        enabled=flag.enabled,
    )
    current_evaluations.set((*current_evaluations.get(), snapshot))
    return snapshot
```

The application then uses the returned `flag`/snapshot for its normal decision,
while request middleware emits the configured metric on completion. Production
code must add error handling, context reset, allowlisting and an actual
Prometheus client; those details are library/framework-specific and are not
claimed as existing Flagsmith APIs.

### Example emitted observation

For a failed request handled while `checkout_redesign` was assigned
`treatment_a`:

```text
rampart_http_requests_total{environment="production",feature="checkout_redesign",experiment="42",variant="treatment_a",outcome="error"} 1
rampart_http_errors_total{environment="production",feature="checkout_redesign",experiment="42",variant="treatment_a",error_class="5xx"} 1
```

The metric is emitted by the application, not by Flagsmith or Prometheus
retroactively.

### RAMPART ingestion

For an MVP, RAMPART should query Prometheus for the bounded series using
recorded PromQL templates. It should validate that both control and treatment
series exist, enforce minimum samples and freshness, and reject unexpected
label values before taking action. RAMPART should retain the query window and
series labels used for every recommendation so the decision is auditable.

## 6. Four-day feasibility

### Realistic in four hackathon days

1. Support one stack, preferably Python server-side.
2. Implement a wrapper around `get_identity_flags`/`get_flag`.
3. Add request-local storage and one framework middleware integration.
4. Export three bounded metric families or a small subset of them.
5. Provide a Prometheus query adapter and a dry-run comparison/recommendation.
6. Test remote, local, no-identity, missing-variant, disabled, exception, and
   multiple-evaluation paths.

### Defer

- Official wrappers for all SDK languages.
- Browser-to-server identity/variant propagation.
- Automatic instrumentation of arbitrary frameworks.
- Per-user or per-trait metrics.
- General multi-flag causal inference.
- Automatic rollout mutation, approvals, distributed locks and production
  rollback policy.
- Treating Flagsmith analytics or exposure events as a substitute for request
  outcomes.

## 7. Final assessment

| Question | Assessment |
|---|---|
| Easiest integration | Manual labels for a single application; wrapper for a reusable MVP |
| Most reliable attribution | Wrapper captures the exact SDK result and request-local middleware emits the outcome |
| Broadest language coverage | Manual adapter pattern; SDK result shapes differ and must not be normalised by assumption |
| Best first stack | Python server-side application with explicit request context |
| Prometheus responsibility | Scrape application-emitted variant-labelled series; it does not discover variants |
| Four-day deliverable | One language/framework adapter, bounded metrics, PromQL ingestion, dry-run safety recommendation |
| Main correctness risk | Bypassed SDK calls, stale local documents, default fallbacks, and ambiguous multi-flag requests |

## Exact references and limitations

### Official SDKs and docs

- [Flagsmith SDK overview](https://docs.flagsmith.com/integrating-with-flagsmith/sdks)
- [JavaScript SDK documentation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/client-side-sdks/javascript)
- [JavaScript SDK repository](https://github.com/Flagsmith/flagsmith-js-client)
- [Python SDK repository](https://github.com/Flagsmith/flagsmith-python-client)
- [Java SDK repository](https://github.com/Flagsmith/flagsmith-java-client)
- [Server-side SDK documentation](https://docs.flagsmith.com/integrating-with-flagsmith/sdks/server-side)
- [Flag analytics documentation](https://docs.flagsmith.com/managing-flags/flag-analytics)

### Existing Flagsmith source

- [api/evaluation/services.py](/Users/gadda/Downloads/flagsmith-main/api/evaluation/services.py)
  delegates evaluation to the flag engine.
- [api/evaluation/mappers.py](/Users/gadda/Downloads/flagsmith-main/api/evaluation/mappers.py)
  constructs environment and identity evaluation contexts.
- [api/features/serializers.py](/Users/gadda/Downloads/flagsmith-main/api/features/serializers.py)
  exposes identity-evaluation variant and metadata fields.
- [api/app_analytics/cache.py](/Users/gadda/Downloads/flagsmith-main/api/app_analytics/cache.py)
  aggregates evaluation counts but does not provide variant-labelled
  application health metrics.

### Limitations

- SDK `main` branches can change; production support must pin versions and
  verify the exact installed release.
- The JavaScript documentation/source distinguishes value access from the
  structured flag object; an application must confirm which object its chosen
  package/version returns.
- Local-evaluation freshness, cache policy, Prometheus scrape configuration,
  metric retention and customer framework context propagation are deployment
  concerns.
- No source reviewed establishes that arbitrary Flagsmith SDK analytics include
  selected variants or HTTP outcomes. They should not be used as such without
  separate verification.
