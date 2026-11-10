Read skill `python-fact-grounded-coding`
Completed with input: {"skill":"python-fact-grounded-coding"}

I’ll trace the concrete API call paths first, then inspect the mapper and installed flag-engine source for the rollout/segment algorithm; anything outside this checkout will be marked explicitly.

Search for `SDKFeatureStates|SDKIdentities|SDKEnvironmentAPIView|evaluate_identity|get_id...`

Read , lines 1 to 280
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/evaluation/mappers.py",
  "view_range": [
    1,
    280
  ]
}

Read , lines 1030 to 1140
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/features/views.py",
  "view_range": [
    1030,
    1140
  ]
}

Read , lines 100 to 250
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/identities/views.py",
  "view_range": [
    100,
    250
  ]
}

Search for `percentage|percent|split|rollout|hash|bucket|multivariate`

Read , lines 120 to 474
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/evaluation/mappers.py",
  "view_range": [
    120,
    474
  ]
}

Read , lines 1100 to 1230
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/features/views.py",
  "view_range": [
    1100,
    1230
  ]
}

Read , lines 250 to 360
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/identities/views.py",
  "view_range": [
    250,
    360
  ]
}

Read , lines 1 to 120
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/segments/types.py",
  "view_range": [
    1,
    120
  ]
}

Read , lines 210 to 370
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/segments/models.py",
  "view_range": [
    210,
    370
  ]
}

Read , lines 1 to 330
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/tests/unit/evaluation/test_unit_evaluation_services.py",
  "view_range": [
    1,
    330
  ]
}

Read , lines 330 to 474
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/evaluation/mappers.py",
  "view_range": [
    330,
    474
  ]
}

Find files matching `**/flag_engine/**/*.py`

Find files matching `**/flagsmith_flag_engine*`

Search for `flagsmith-flag-engine|flag_engine`

Search for `flags_cache|CACHE_FLAGS_SECONDS|CACHE_ENVIRONMENT_DOCUMENT|rebuild_environmen...`

Read , lines 740 to 900
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/features/serializers.py",
  "view_range": [
    740,
    900
  ]
}

Read , lines 180 to 230
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/models.py",
  "view_range": [
    180,
    230
  ]
}

Search for `def get_environment_document|def write_environment_documents|environment_docu...`

Read , lines 470 to 590
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/models.py",
  "view_range": [
    470,
    590
  ]
}

Read , lines 1 to 120
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/tasks.py",
  "view_range": [
    1,
    120
  ]
}

Read , lines 150 to 240
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/util/mappers/engine.py",
  "view_range": [
    150,
    240
  ]
}

Read , lines 1 to 180
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/evaluation/types.py",
  "view_range": [
    1,
    180
  ]
}

"Read" failed
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/segments/constants.py",
  "view_range": [
    1,
    100
  ]
}
Tool execution failed: Path does not exist

Read , lines 320 to 430
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/models.py",
  "view_range": [
    320,
    430
  ]
}

Read , lines 45 to 120
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/util/mappers/dynamodb.py",
  "view_range": [
    45,
    120
  ]
}

Ran terminal command: python - <<'PY'
import importlib.util
spec = importlib.util.find_spec('flag_engine')
print(spec.origin if spec else 'NOT_INSTALLED')
if spec and spec.submodule_search_locations:
    print('\n'.join(str(p) for p in spec.submodule_search_locations))
PY

Ran terminal command: tmpdir=$(mktemp -d /tmp/flagsmith-engine.XXXXXX) && curl -fsSL 'https://files.pythonhosted.org/packages/62/90/e4be1c84745ff45fa48d91ae936d602bff89111d02218606d60fd029a954/flagsmith_flag_engine-11.1.2.tar.gz' -o "$tmpdir/engine.tar.gz" && tar -xzf "$tmpdir/engine.tar.gz" -C "$tmpdir" && printf '%s\n' "$tmpdir" && find "$tmpdir" -maxdepth 4 -type f | sort

Read , lines 1 to 320
Completed with input: {
  "path": "/tmp/flagsmith-engine.OQqNzq/flagsmith_flag_engine-11.1.2/flag_engine/engine.py",
  "view_range": [
    1,
    320
  ]
}

Read , lines 1 to 360
Completed with input: {
  "path": "/tmp/flagsmith-engine.OQqNzq/flagsmith_flag_engine-11.1.2/flag_engine/segments/evaluator.py",
  "view_range": [
    1,
    360
  ]
}

Read , lines 1 to 220
Completed with input: {
  "path": "/tmp/flagsmith-engine.OQqNzq/flagsmith_flag_engine-11.1.2/flag_engine/utils/hashing.py",
  "view_range": [
    1,
    220
  ]
}

Read , lines 1 to 260
Completed with input: {
  "path": "/tmp/flagsmith-engine.OQqNzq/flagsmith_flag_engine-11.1.2/flag_engine/context/types.py",
  "view_range": [
    1,
    260
  ]
}

Read , lines 1 to 260
Completed with input: {
  "path": "/tmp/flagsmith-engine.OQqNzq/flagsmith_flag_engine-11.1.2/flag_engine/result/types.py",
  "view_range": [
    1,
    260
  ]
}

Read , lines 200 to 710
Completed with input: {
  "path": "/tmp/flagsmith-engine.OQqNzq/flagsmith_flag_engine-11.1.2/flag_engine/segments/evaluator.py",
  "view_range": [
    200,
    710
  ]
}

Read , lines 422 to 520
Completed with input: {
  "path": "/tmp/flagsmith-engine.OQqNzq/flagsmith_flag_engine-11.1.2/flag_engine/segments/evaluator.py",
  "view_range": [
    422,
    520
  ]
}

Read , lines 520 to 710
Completed with input: {
  "path": "/tmp/flagsmith-engine.OQqNzq/flagsmith_flag_engine-11.1.2/flag_engine/segments/evaluator.py",
  "view_range": [
    520,
    710
  ]
}

Search for `class SDKFeatureStateSerializer|class SDKIdentityFeatureStateSerializer|class...`

Read , lines 600 to 720
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/features/serializers.py",
  "view_range": [
    600,
    720
  ]
}

Read , lines 100 to 180
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/sdk/serializers.py",
  "view_range": [
    100,
    180
  ]
}

Read , lines 1 to 100
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/authentication.py",
  "view_range": [
    1,
    100
  ]
}

Read , lines 1 to 40
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/permissions/permissions.py",
  "view_range": [
    1,
    40
  ]
}

Read , lines 470 to 650
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/features/models.py",
  "view_range": [
    470,
    650
  ]
}

Search for `def mv_hashing_seed|def get_feature_state_value`

Read , lines 730 to 795
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/features/models.py",
  "view_range": [
    730,
    795
  ]
}

Search for `def get_hash_key`

Read , lines 1 to 110
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/environments/identities/models.py",
  "view_range": [
    1,
    110
  ]
}

The external engine source settles the previously unverified parts: segment matching, deterministic MD5 bucketing, override precedence and final flag construction are in `flagsmith-flag-engine` 11.1.2, while the repository supplies the ORM-to-context mapping.

Ran terminal command: rm -rf /tmp/flagsmith-engine.OQqNzq

Search for `get_edge_identity_feature_states|get_edge_identity_override_value|get_edge_id...`

Search for `class SDKFeatureSerializer|class FeatureStateSerializerFull`

Read , lines 530 to 610
Completed with input: {
  "path": "/Users/gadda/Downloads/flagsmith-main/api/features/serializers.py",
  "view_range": [
    530,
    610
  ]
}

# Deep-Dive Investigation: Flagsmith Feature Evaluation Engine

## 1. End-to-end execution flow

### Server-side environment evaluation

`GET /api/v1/flags/`

1. `SDKFeatureStates.get()` receives the request.
2. `EnvironmentKeyAuthentication.authenticate()` validates `X-Environment-Key`, resolves the environment and sets `request.environment`.
3. `get_environment_feature_states()` builds an evaluation context without an identity.
4. `map_environment_to_evaluation_context()` loads current environment feature states, segment overrides and segments.
5. The external `flag_engine.engine.get_evaluation_result()` evaluates segments and features.
6. Disabled and server-key-only flags are filtered by `_hide_flags()`.
7. `SDKFeatureStateSerializer` serialises the result.

Environment evaluation has no identity context, so identity traits, identity overrides and identity-dependent segments are unavailable.

### Server-side identity evaluation

`GET /api/v1/identities/?identifier=...`

1. `SDKIdentities.get()` obtains or creates the identity.
2. It optionally reloads the identity from a database replica.
3. `get_identity_feature_states()` calls `evaluate_identity()`.
4. The mapper adds identity identifier, hash key, traits and persisted identity overrides.
5. The flag engine evaluates segments, overrides, dependencies and variants.
6. `IdentifyWithTraitsSerializer` returns identifier, traits and flags.

`POST /api/v1/identities/` follows the same evaluation path after persisting or constructing the identity and submitted traits.

The deprecated `/api/v1/flags/<identifier>` route also evaluates an identity through `_get_flags_response_with_identifier()`.

### Local-evaluation document

`GET /api/v1/environment-document/`

1. `SDKEnvironmentAPIView.get()` authenticates a server key.
2. `Environment.get_environment_document()` reads the cached or database document.
3. The document is generated by `map_environment_to_sdk_document()`, ultimately using `map_environment_to_engine()`.
4. The SDK receives the feature, segment and variant configuration and performs evaluation locally.

This endpoint does not call `get_evaluation_result()` during the request.

### Edge evaluation

Edge identity views call:

- `get_edge_identity_feature_states()`
- `get_edge_identity_override_value()`
- `get_edge_identity_segments()`

These use DynamoDB-backed `EdgeIdentity` data and the same external engine, but map DynamoDB models through `map_edge_identity_to_identity_context()`.

---

## 2. Mermaid sequence diagram

```mermaid
sequenceDiagram
    participant SDK
    participant API as Django SDK view
    participant Auth as EnvironmentKeyAuthentication
    participant Service as evaluation.services
    participant Mapper as evaluation.mappers
    participant DB as PostgreSQL/cache
    participant Engine as flagsmith-flag-engine
    participant Serializer

    SDK->>API: GET /api/v1/flags/
    API->>Auth: authenticate(X-Environment-Key)
    Auth->>DB: Resolve environment
    DB-->>Auth: Environment
    Auth-->>API: request.environment

    API->>Service: get_environment_feature_states(environment)
    Service->>Mapper: map_environment_to_evaluation_context()
    Mapper->>DB: Load current feature states
    Mapper->>DB: Load segment rules and overrides
    DB-->>Mapper: ORM models
    Mapper-->>Service: EvaluationContext without identity

    Service->>Engine: get_evaluation_result(context)
    Engine->>Engine: Evaluate segments
    Engine->>Engine: Select winning overrides
    Engine->>Engine: Evaluate feature values/variants
    Engine-->>Service: EvaluationResult

    Service->>Service: Hide disabled/server-only flags
    Service->>Serializer: EvaluatedFeatureState list
    Serializer-->>API: JSON flags
    API-->>SDK: Response

    SDK->>API: GET /api/v1/identities/?identifier=id
    API->>Service: get_identity_feature_states(identity)
    Service->>Mapper: Add identity, traits and identity overrides
    Mapper-->>Service: EvaluationContext with identity
    Service->>Engine: get_evaluation_result(context)
    Engine-->>Service: Flags, segments and variants
    Service-->>API: Evaluated identity flags
    API-->>SDK: JSON identity response
```

---

## 3. Evaluation context construction

### Environment context

`map_environment_to_evaluation_context()` creates:

```python
{
    "environment": {
        "key": environment.api_key,
        "name": environment.name or "",
    }
}
```

It then resolves feature states with `_resolve_feature_states()`.

Feature states are divided into:

- environment defaults
- segment overrides
- identity overrides
- multivariate state values

The resulting feature map is keyed by feature name.

### Identity context

`map_identity_to_identity_context()` produces:

```python
{
    "identifier": identity.identifier,
    "key": identity.get_hash_key(...),
    "traits": {...},
}
```

Traits come from persisted identity traits unless explicitly supplied. `system_traits` are merged afterwards and take precedence over user traits.

The hash key is determined by `Identity.get_hash_key()`:

- composite `environment_api_key + identifier` when enabled;
- database identity ID for persisted identities otherwise;
- identifier for unsaved identities.

### Feature context

`map_feature_state_to_feature_context()` produces:

```python
{
    "key": str(feature_state.mv_hashing_seed),
    "name": feature.name,
    "enabled": feature_state.enabled,
    "value": feature_state.get_feature_state_value(),
    "metadata": {"feature_state": feature_state},
}
```

The `key` is the multivariate bucketing seed. `FeatureState.mv_hashing_seed` uses the stable salt when present, otherwise the feature-state ID.

### Segment context

`map_segment_to_segment_context()` creates:

```python
{
    "key": str(segment.pk),
    "name": segment.name,
    "rules": [...],
    "overrides": [...],
    "metadata": {"pk": segment.pk},
}
```

Rules are recursively converted by `map_rule_to_segment_rule()`.

Conditions are converted by `map_condition_to_segment_condition()`, preserving property, operator and value.

---

## 4. External flag-engine boundary

The API directly calls:

```python
from flag_engine.engine import get_evaluation_result
```

in `evaluation/services.py`.

The dependency is declared as `flagsmith-flag-engine>=11.1.0,<12.0.0` in `api/pyproject.toml`. The lock file resolves version 11.1.2.

The engine implementation is not part of this repository. Inspection of the published 11.1.2 source shows the relevant modules:

- `flag_engine/engine.py`
- `flag_engine/segments/evaluator.py`
- `flag_engine/utils/hashing.py`

The API repository therefore controls context construction and response handling; the dependency controls matching, precedence, hashing and final value selection.

---

## 5. Segment evaluation

### Rule structure

The repository supports three rule types in `SegmentRule`:

- `ALL`
- `ANY`
- `NONE`

Rules may contain:

- conditions
- nested child rules

The engine’s `context_matches_rule()` evaluates conditions and nested rules recursively.

For each rule:

```text
matches_conditions AND matches_nested_rules
```

The rule’s own `ALL`, `ANY` or `NONE` operator determines how its conditions and child rules are combined.

At the segment level, the engine’s `is_context_in_segment()` requires every top-level segment rule to match.

### Supported condition behaviour

The external evaluator handles:

- equality and inequality
- greater/less-than comparisons
- inclusive comparisons
- contains/not-contains
- regular expressions
- modulo
- `IN`
- `IS_SET`
- `IS_NOT_SET`
- percentage split

Trait properties are read from identity traits. Properties beginning with `$.` are interpreted as JSONPath, allowing access to:

- `$.identity`
- `$.environment`
- `$.flags`
- `$.segments`

Invalid JSONPath expressions fall back to trait lookup.

The engine also handles:

- type-aware comparisons
- malformed numeric/modulo input
- invalid regex matches
- missing context values
- JSON and CSV forms of `IN`
- circular flag dependencies

### Segment override priority

The external engine’s `_wins_over()` uses lower numeric priority as higher precedence. The first override wins if priorities tie.

The API supplies each segment override’s `FeatureSegment.priority` in `map_feature_state_to_feature_context()`.

The repository’s tests verify that priority `1` beats priority `2` in `test_unit_evaluation_services.py`.

### Identity overrides

Identity overrides are converted into a synthetic segment by `map_identity_overrides_to_segment_context()`.

That synthetic segment:

- is named `identity_overrides`;
- matches any identity with `$.identity.key IS_SET`;
- receives each identity override;
- assigns priority `-inf`.

Therefore identity overrides always beat normal segment overrides.

This is verified by `test_evaluate_identity__identity_and_segment_override__identity_override_wins()`.

### Flag dependencies and cycles

The engine lazily resolves flags when a segment condition reads `$.flags.<name>`.

`_DependencyResolver`:

- memoises resolved flags;
- recursively evaluates dependent flags;
- detects cycles;
- marks cyclic results with `ERROR; code=CIRCULAR_DEPENDENCY`;
- prevents a segment from matching when its result depends on an unresolved cycle.

This behaviour is external to the repository’s API code.

---

## 6. Percentage rollouts and bucketing

There are two distinct mechanisms.

### Segment percentage split

For a `PERCENTAGE_SPLIT` condition, the external engine:

1. Uses the segment key and identity key.
2. Joins them with a comma.
3. Computes an MD5 digest.
4. Converts it to an integer.
5. Applies modulo `9999`.
6. Converts the result to a number in `[0, 100)`.
7. Matches when the value is less than or equal to the configured threshold.

The implementation is:

```text
get_hashed_percentage_for_object_ids([segment_key, identity_key])
```

in `flag_engine/segments/evaluator.py`.

If the condition has no property, the identity key is used automatically. If there is no identity, the condition does not match.

### Multivariate feature allocation

For multivariate values, the engine uses:

```text
get_hashed_percentage_for_object_ids(
    [feature_context["key"], identity_key]
)
```

The feature context key comes from `FeatureState.mv_hashing_seed`.

Variants are sorted by their `priority`, then assigned consecutive percentage intervals according to `weight`.

The repository constructs these values in `_map_mv_fs_values_to_feature_values()`:

- values are sorted by database ID;
- `percentage_allocation` becomes `weight`;
- sorted position becomes `priority`;
- the option key becomes the returned variant key.

If no interval matches, the engine returns the control value and `variant="control"`.

### Determinism

The algorithm is deterministic because it uses MD5 over stable input strings.

Assignment changes when:

- the identity hash key changes;
- the segment ID changes for percentage splits;
- the feature-state bucketing seed changes;
- percentage weights change;
- variant ordering changes.

The repository deliberately preserves `mv_hashing_seed` across feature-state recreation, as documented in `FeatureState.mv_hashing_seed`.

The tests verify stable historical allocation in `test_evaluate_identity__multivariate_feature__buckets_as_before_the_engine()`.

---

## 7. Final flag result

The external engine’s `get_flag_result_from_context()` returns:

```python
{
    "name": "...",
    "enabled": True,
    "value": "...",
    "reason": "STATIC",
    "variant": None,
    "metadata": {...},
}
```

Possible reasons include:

- `STATIC`
- `DEFAULT`
- `TARGETING_MATCH; segment=...`
- `SPLIT; weight=...`
- `ERROR; code=CIRCULAR_DEPENDENCY`

The API maps the engine result back to the originating Django `FeatureState` using metadata.

The SDK serializer exposes, depending on endpoint and sensitivity settings:

```json
{
  "id": 123,
  "feature": {
    "id": 10,
    "name": "new_checkout",
    "type": "STANDARD"
  },
  "feature_state_value": true,
  "environment": 4,
  "identity": null,
  "feature_segment": null,
  "enabled": true
}
```

Identity responses additionally expose `variant` for multivariate features and may expose computed metadata. The relevant serializers are `FeatureStateSerializerFull` and `SDKIdentityFeatureStateSerializer`.

### Disabled and server-only flags

`_hide_flags()` removes:

- disabled flags when `environment.get_hide_disabled_flags()` is true;
- server-key-only flags when `hide_server_key_only=True`.

`SDKFeatureStates` determines server-only filtering from request origin:

```python
request.originated_from is RequestOrigin.CLIENT
```

This is implemented in `SDKFeatureStates._hide_server_key_only`.

---

## 8. Local versus server-side evaluation

| Endpoint | Server evaluates flags? | Identity supported? | Result |
|---|---:|---:|---|
| `/api/v1/flags/` | Yes | No | Evaluated environment flags |
| `/api/v1/flags/?feature=...` | Yes | No | One evaluated environment flag |
| `/api/v1/flags/<identifier>` | Yes | Yes, deprecated | Evaluated identity flags |
| `/api/v1/identities/?identifier=...` | Yes | Yes | Flags plus traits and identifier |
| `/api/v1/environment-document/` | No per-request evaluation | No identity | Raw evaluation document for SDK |
| Edge identity endpoints | Yes | Yes | DynamoDB-backed identity evaluation |

The environment endpoint supplies a document containing the data necessary for SDK-side evaluation:

- environment context
- features
- segments
- segment overrides
- multivariate variants
- integrations where applicable

`SDKEnvironmentAPIView` also emits `FLAGSMITH_UPDATED_AT_HEADER`, allowing SDKs to determine whether their local document is stale.

---

## 9. Caching and performance

### Environment and segment caches

`Environment.get_segments_from_cache()`:

- caches segments by environment ID;
- prefetches nested rule and condition relationships;
- includes segment rules used by feature overrides.

Environment lookup uses an environment cache and a negative cache for repeatedly invalid keys.

### Evaluated flag cache

`SDKFeatureStates` optionally caches serialised environment flags when `CACHE_FLAGS_SECONDS > 0`.

The cache key is:

```text
{environment.api_key}:{request.originated_from.value}
```

This separates client and server responses because server-key-only filtering differs.

The implementation is `_get_flags_from_cache()`.

### Endpoint response caches

Both environment flag and identity endpoints use Django `cache_page` decorators:

- `SDKFeatureStates.get()`
- `SDKIdentities.get()`

They vary on the environment-key header.

### Environment-document cache

`Environment.get_environment_document()` chooses between:

- database generation;
- configured persistent/temporary document cache.

Cache misses call `_get_environment_document_from_db()`.

Updates invalidate environment and document caches through lifecycle hooks in `Environment`.

### Document rebuilding

`rebuild_environment_document()` calls:

```python
Environment.write_environment_documents(environment_id=environment_id)
```

The task is registered with the external task processor.

Environment updates can also trigger:

- DynamoDB document writes;
- SSE environment update messages;
- cache regeneration.

### Visible performance costs

The implementation shows several potentially expensive paths:

- environment evaluation resolves all current feature states;
- feature-dependent segments may force lazy recursive flag evaluation;
- segment rules are prefetched to avoid per-rule queries;
- identity evaluation may load persisted traits and identity overrides;
- feature filtering occurs after evaluation because dependent flags may be required;
- local-evaluation documents require rebuilding after relevant configuration changes.

The actual query timings and production bottlenecks are not measurable from source inspection alone.

---

## 10. Important functions and classes

| Function/class | Responsibility |
|---|---|
| `SDKFeatureStates` | Environment and deprecated identity SDK endpoint |
| `SDKIdentities` | Identity retrieval, creation and evaluation |
| `SDKEnvironmentAPIView` | Local-evaluation document endpoint |
| `evaluate_identity()` | Evaluates all flags for an identity |
| `get_environment_feature_states()` | Evaluates environment defaults |
| `get_identity_feature_states()` | Filters and returns identity evaluation results |
| `map_environment_to_evaluation_context()` | Builds engine context |
| `_resolve_feature_states()` | Separates defaults, segment overrides and identity overrides |
| `map_feature_state_to_feature_context()` | Converts a Django feature state |
| `map_segment_to_segment_context()` | Converts a segment and overrides |
| `map_identity_overrides_to_segment_context()` | Gives identity overrides synthetic highest priority |
| `FeatureState.mv_hashing_seed` | Stable multivariate bucketing seed |
| `flag_engine.engine.get_evaluation_result` | External evaluation entry point |
| `flag_engine.segments.evaluator.evaluate_segments` | External segment matching and override selection |
| `flag_engine.segments.evaluator.get_flag_result_from_context` | External final value and variant selection |
| `flag_engine.utils.hashing.get_hashed_percentage_for_object_ids` | External deterministic bucketing |

---

## 11. Verified implementation details

- The API builds typed evaluation contexts rather than evaluating Django models directly.
- Environment evaluation omits identity-dependent segments.
- Identity evaluation includes traits and persisted identity overrides.
- Identity overrides are represented as a synthetic segment with priority `-inf`.
- Lower segment priority numbers win.
- Segment rules support nested recursive evaluation.
- Percentage splitting uses deterministic MD5 hashing.
- Multivariate allocation hashes the feature-state seed with the identity key.
- Variant ordering is based on multivariate state-value database IDs.
- The engine returns `enabled`, `value`, `variant`, `reason` and metadata.
- Local evaluation receives an environment document; the SDK performs evaluation.
- Environment documents are cached and asynchronously rebuilt.

---

## 12. Unverified behaviour

The following cannot be established from the Flagsmith repository alone:

- The exact behaviour of SDK implementations after receiving an environment document.
- SDK polling intervals, SSE reconnect behaviour and client-side cache persistence.
- Behaviour of older or newer external `flagsmith-flag-engine` versions beyond the locked 11.1.2 source.
- Production database query plans and evaluation latency.
- The complete Edge Proxy request path outside the checked-out control-plane code.
- Whether all deployed services use exactly the same engine version as this checkout’s lock file.