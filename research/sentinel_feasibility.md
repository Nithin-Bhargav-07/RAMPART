# Rampart— Source Code Feasibility Investigation

## Scope and evidence standard

This report is based on the checked-out Flagsmith source. “Verified” means the
behaviour is visible in the cited source. External SDK, Prometheus server and
warehouse behaviour is not treated as verified merely because an integration
point exists.

## 1. Feature enable/disable and percentage rollout configuration

### Standard feature state

**Verified:** [`api/features/models.py`](api/features/models.py), `FeatureState`
contains `enabled`, `environment`, `identity` and `feature_segment` fields.
Environment defaults have no identity or segment; segment and identity feature
states represent overrides.

**Verified:** [`api/features/views.py`](api/features/views.py),
`BaseFeatureStateViewSet` manages feature states, and
[`api/features/permissions.py`](api/features/permissions.py),
`FeatureStatePermissions`, requires:

- `VIEW_ENVIRONMENT` for listing;
- `UPDATE_FEATURE_STATE` for normal environment feature-state writes;
- `MANAGE_SEGMENT_OVERRIDES` for segment override creation/update;
- the corresponding environment permission, with feature-tag filtering where
  configured.

`FeatureViewSet` in [`api/features/views.py`](api/features/views.py) manages
project-level feature records. `FeaturePermissions` maps create/update/delete
to `CREATE_FEATURE` and `DELETE_FEATURE`, and viewing to `VIEW_PROJECT`.

### Segment targeting and percentage rollout

**Verified:** [`api/segments/views.py`](api/segments/views.py),
`SegmentViewSet`, manages project segments. Creation and mutation require
`MANAGE_SEGMENTS`; listing is also allowed with `VIEW_PROJECT`.

**Verified:** [`api/features/feature_segments/views.py`](api/features/feature_segments/views.py),
`FeatureSegmentViewSet.perform_create()` attaches a segment to a feature and
environment. Its `FeatureSegmentPermissions` class controls the write.

**Verified:** Percentage split conditions are represented as segment conditions.
The experiment service constructs the rollout condition in
[`api/experimentation/services.py`](api/experimentation/services.py),
`_rollout_segment_rules()`:

```text
property: $.identity.key
operator: PERCENTAGE_SPLIT
value: rollout_percentage
```

The value is validated from 0 to 100 by
`ExperimentRolloutSerializer` in
[`api/experimentation/serializers.py`](api/experimentation/serializers.py).

**Verified:** `apply_experiment_rollout()` in
[`api/experimentation/services.py`](api/experimentation/services.py) creates or
updates a system-managed rollout segment, writes the segment override and
queues an environment-document rebuild after commit.

**Dependency limitation:** The actual percentage hashing and comparison are in
the external `flagsmith-flag-engine` package, not this repository. The locked
API dependency is declared in [`api/pyproject.toml`](api/pyproject.toml).
The published locked version uses deterministic MD5 bucketing over the segment
key and identity key, but deployments using a different engine version cannot
be verified from this checkout.

## 2. Management endpoints and permissions

### Feature endpoints

**Verified:** Project routes are registered in
[`api/projects/urls.py`](api/projects/urls.py):

```text
/api/v1/projects/{project_pk}/features/
/api/v1/projects/{project_pk}/segments/
/api/v1/projects/{project_pk}/features/{feature_pk}/multivariate-options/
```

Feature-state and feature-segment routes are registered in
[`api/features/urls.py`](api/features/urls.py) and nested environment routes.

**Verified:** Feature modifications use authenticated management requests and
the permission classes in [`api/features/permissions.py`](api/features/permissions.py).
The exact effective permission also depends on the caller’s project/environment
role, feature tags and whether the operation is a segment override.

### Segment endpoints

**Verified:** `SegmentViewSet` in
[`api/segments/views.py`](api/segments/views.py) exposes list, retrieve, create,
update and delete operations. `SegmentPermissions` in
[`api/segments/permissions.py`](api/segments/permissions.py) requires
`MANAGE_SEGMENTS` for mutations and permits project viewers to list/retrieve.

### Experiment endpoints

**Verified:** Environment routes in
[`api/environments/urls.py`](api/environments/urls.py) mount:

```text
/api/v1/environments/{environment_api_key}/experiments/
/api/v1/environments/{environment_api_key}/experiments/{experiment_id}/metrics/
/api/v1/environments/{environment_api_key}/experiment-metrics/
```

`ExperimentViewSet` in [`api/experimentation/views.py`](api/experimentation/views.py)
provides create, update, delete, start, pause, complete and rollout actions.
The rollout action is a `PATCH` and accepts `enabled`, rollout percentage,
feature-state value, multivariate allocations and optional audience segments.

**Verified:** `ExperimentationPermission` in
[`api/experimentation/permissions.py`](api/experimentation/permissions.py)
requires `EXPERIMENTATION_ENABLED` and `request.user.is_environment_admin()`.
Experiment endpoints also require `IsAuthenticated`.

### API-key use

**Verified:** The SDK event endpoint uses environment-key authentication in
`SDKExperimentationEventsView`; it is not a management mutation path.

**Verified:** Experiment and rollout audit records can identify either a user
or master API key through `AuthorData` in
[`api/experimentation/services.py`](api/experimentation/services.py).

## 3. Experiment and multivariate allocation

**Verified:** [`api/experimentation/models.py`](api/experimentation/models.py),
`Experiment`, links an experiment to one environment and feature, plus a
rollout segment and audience segments. A conditional unique constraint permits
only one non-completed active experiment per feature/environment.

**Verified:** `apply_experiment_rollout()`:

1. validates the requested audience and rollout;
2. compiles audience rules;
3. prepends a percentage-split rule;
4. creates or synchronises a system segment;
5. resets the environment default variants to zero on first rollout;
6. writes a segment override with the requested variant weights.

**Verified:** [`api/evaluation/mappers.py`](api/evaluation/mappers.py),
`_map_mv_fs_values_to_feature_values()`, maps each multivariate state value to
an engine variant containing:

- `value`;
- `weight` from `percentage_allocation`;
- `priority` from database-ID ordering;
- optional variant `key`.

**Verified:** The API gives the external engine a stable feature-state
`mv_hashing_seed`, exposed by
[`api/features/models.py`](api/features/models.py), `FeatureState.mv_hashing_seed`.
The seed preserves allocation across feature-state recreation when the salt is
available.

**Dependency limitation:** The engine selects the actual bucket and variant.
The API source establishes the input representation and ordering but not the
engine’s complete runtime behaviour for every supported version.

## 4. Variant and metadata exposure

**Verified:** `SDKIdentityFeatureStateSerializer` in
[`api/features/serializers.py`](api/features/serializers.py) adds `variant` and
`metadata` fields for identity evaluation.

`get_variant()` returns:

- `None` for non-multivariate features;
- the engine’s selected variant;
- the control variant key when no named variant was selected and no split weight
  was present.

**Verified:** `FeatureStateSerializerFull` exposes the evaluated `enabled` and
`feature_state_value`, rather than merely the stored default. The evaluated
value comes from `evaluation_result["value"]`.

**Verified:** Identity responses therefore expose selected variant information.
Environment-level flag responses use `SDKFeatureStateSerializer` and do not add
the identity-specific `variant` field.

**Verified:** Engine metadata is retained internally so the API can map a
result back to the winning Django `FeatureState`. Sensitive metadata is filtered
according to serializer and environment settings.

**Limitation:** This repository does not show application-side metric labels
being populated from the returned variant.

## 5. Correlating variants with application metrics

### What Flagsmith records

**Verified:** [`api/app_analytics/views.py`](api/app_analytics/views.py) accepts
SDK flag analytics events. `FeatureEvaluationCache` in
[`api/app_analytics/cache.py`](api/app_analytics/cache.py) aggregates counts by
environment, feature name and labels before asynchronous persistence.

**Verified:** Existing feature-evaluation analytics are counts, not selected
variant records. The inspected cache key contains `feature_name`, `environment_id`
and labels; it does not contain a selected variant.

**Verified:** Experimentation event ingestion is separate. `SDKExperimentationEventsView`
in [`api/experimentation/views.py`](api/experimentation/views.py) accepts
exposure and conversion-style SDK events. The event model in
[`api/experimentation/models.py`](api/experimentation/models.py) stores event,
feature, identifier, value, traits, metadata, SDK language and SDK version.

**Verified:** Experiment exposure results are computed by experimentation
services/tasks and are available through experiment exposure/results endpoints.

### What is not automatic

**Not verified / not present in the inspected source:** A standard Prometheus
label such as `flagsmith_variant`, automatic propagation of the selected
variant into application metrics, or a built-in join between Prometheus samples
and Flagsmith exposure events.

**Required application instrumentation:** An application would need to:

1. obtain the evaluated flag and selected variant from its SDK;
2. attach a bounded variant label or emit a separate exposure event;
3. attach the same request/user/experiment dimensions to health metrics;
4. ensure the metric backend can join or compare control and treatment safely.

The repository does not implement that instrumentation for arbitrary customer
applications.

## 6. Prometheus and monitoring integrations

**Verified:** Prometheus support is enabled by the `PROMETHEUS_ENABLED` setting
in [`api/app/settings/common.py`](api/app/settings/common.py).

Existing metrics include:

- `flagsmith_environment_document_cache_queries_total`,
  `flagsmith_dynamo_environment_document_size_bytes` and compression metrics in
  [`api/environments/metrics.py`](api/environments/metrics.py);
- `flagsmith_experimentation_warehouse_connection_verifications_total` and
  `flagsmith_experimentation_sdk_events_total` in
  [`api/experimentation/metrics.py`](api/experimentation/metrics.py);
- segment-membership, cohort and OAuth metrics in their respective `metrics.py`
  modules.

**Verified:** These metrics describe Flagsmith platform operations, cache
behaviour, warehouse verification and event acceptance. They are not
variant-aware application health metrics.

**Verified:** The repository also contains integrations for services such as
Datadog, New Relic, Grafana, Sentry and other analytics providers under
[`api/integrations/`](api/integrations/).

**Not verified:** The production Prometheus scrape configuration, customer
application metric naming, label cardinality controls and retention policy.

## 7. Configuration changes and environment-document rebuilding

**Verified:** `Experiment.rebuild_environment_document()` in
[`api/experimentation/models.py`](api/experimentation/models.py) runs after
experiment status/name changes and schedules
`environments.tasks.rebuild_environment_document` after transaction commit.

**Verified:** `apply_experiment_rollout()` also schedules the same task after
writing rollout rules and overrides. The task calls
`Environment.write_environment_documents()` in
[`api/environments/tasks.py`](api/environments/tasks.py).

**Verified:** `Environment.write_environment_documents()` in
[`api/environments/models.py`](api/environments/models.py) rebuilds the mapped
document and writes it to persistent cache or enabled DynamoDB storage.

**Verified:** `Environment.get_environment_document()` reads that cache or
builds the document from the database. The local-evaluation SDK endpoint returns
the document through `SDKEnvironmentAPIView`.

**Important limitation:** The comment in `apply_experiment_rollout()` states
that segment condition changes do not trigger a rebuild on their own. The
rollout operation explicitly schedules a rebuild; an unrelated segment mutation
must be traced through its own audit/signalling path before assuming the same
behaviour.

**Verified:** Audit-log creation generally triggers
`process_environment_update()` in
[`api/audit/models.py`](api/audit/models.py), which updates environment
timestamps and schedules environment update processing. The exact interaction
depends on the mutation path and skip flags.

## 8. Can a companion service operate without modifying core?

### Feasible read/control surfaces

**Verified:** A separate service can consume:

- management API feature, segment and experiment endpoints;
- audit-log endpoints, subject to audit permissions;
- experiment exposure/results endpoints;
- existing platform Prometheus metrics;
- customer/application Prometheus metrics, if separately exposed;
- SDK exposure events or warehouse-derived experiment results.

**Verified:** A separate service can request a rollout change through the
experiment rollout `PATCH` action or update a feature/feature-state through the
existing management API, provided it has an authenticated principal with the
required permissions.

**Verified:** These changes use existing audit paths. Experiment rollout writes
create an experiment-related audit log containing rollout percentage and
audience information.

### Boundaries and risks

**Verified:** No Sentinel-specific extension point, webhook contract, policy
engine, rollback controller, distributed lock or action idempotency key is
present in the inspected source.

**Verified:** A companion service can avoid modifying Flagsmith core by using
HTTP APIs and Prometheus/warehouse interfaces. It would still need to handle
authentication, permission scope, endpoint versioning, retries and audit
correlation externally.

**Limitation:** Whether the deployed API exposes every route with the same
configuration, rate limits and authentication settings cannot be established
from source alone.

## 9. Assessment of the proposed architecture

```text
Prometheus / Application Metrics
  -> Variant-aware health analysis
  -> Control-versus-treatment comparison
  -> Safety policy engine
  -> Flagsmith Management API
  -> Rollback or rollout reduction
  -> Audit log and notification
```

### Confirmed compatible pieces

| Stage | Source-supported assessment |
|---|---|
| Prometheus/application metrics | Platform Prometheus metrics exist, but application health metrics are external. |
| Variant-aware analysis | Possible only if applications emit variant-aware metrics or exposure-linked data. Not automatic. |
| Control/treatment comparison | Experiment exposure/results models and APIs provide a related source, but arbitrary Prometheus joins are not built in. |
| Safety policy engine | No existing implementation found; it can be external. |
| Management API | Existing authenticated mutation endpoints can update feature states, segments and experiment rollouts. |
| Rollback/reduction | Experiment rollout supports `enabled`, percentage and variant weights. Standard flag-state writes also exist. |
| Audit | Feature and experiment mutation paths use audit/history mechanisms. |
| Notification | Existing environment update/SSE and integration mechanisms exist, but Sentinel notifications are not present. |

### Safety requirements

| Requirement | Confirmed in Flagsmith source? | Finding |
|---|---:|---|
| Minimum sample size | No | Experiment statistics contain insufficient-data handling, but no general Sentinel policy threshold was found. |
| Consecutive breach threshold | No | No controller or breach-window state was found. |
| Hysteresis | No | No separate trigger and recovery thresholds were found. |
| Cooldown periods | No | No Sentinel cooldown or action suppression mechanism was found. |
| Maximum rollback frequency | No | No rollback counter or rate policy was found. |
| Approval-based mode | No | Management permissions provide authorisation, not approval workflow for automated safety actions. |
| Automatic mode | No | No autonomous health-to-mutation loop exists. |
| API failures/retries | Partial | External task processing has retry-related infrastructure, but no Sentinel API retry/idempotency policy exists. |
| Conflicting automated actions | Partial | Experiment rollout uses database transactions and row locking in `apply_experiment_rollout()`, but no cross-controller ownership or conflict protocol exists. |

### Recommended interpretation of feasibility

The architecture is feasible as an external controller, provided it supplies
the missing policy and observability layers. The repository already supplies:

1. authenticated management mutations;
2. experiment rollout and variant-weight configuration;
3. audit records for mutations;
4. environment-document rebuilding after rollout changes;
5. experiment exposure/result data;
6. platform Prometheus metrics.

It does **not** supply:

1. variant-labelled application health metrics;
2. a standard Prometheus-to-variant correlation;
3. minimum-sample/consecutive-breach/hysteresis/cooldown policy;
4. automatic rollback scheduling;
5. controller ownership, idempotency or conflict coordination;
6. Sentinel-specific notification or approval workflows.

## 10. Limitations and external dependencies

- `flagsmith-flag-engine` performs the low-level percentage bucket and variant
  selection; only the API’s inputs and locked dependency version are directly
  available here.
- Customer application metrics and instrumentation are outside this repository.
- Prometheus server configuration and query semantics are deployment concerns.
- Warehouse delivery and experiment computation may use external services or
  configured customer warehouses.
- SDK behaviour after receiving evaluated flags or environment documents is
  maintained largely in external SDK repositories.
- Production authentication, rate limiting, deployment topology and secret
  configuration cannot be proven from this checkout.

## Conclusion

Sentinel can operate as a companion service without changing Flagsmith core by
reading metrics/results and invoking existing authenticated management APIs.
The critical prerequisite is application instrumentation that records the
selected variant alongside health or business metrics; Flagsmith does not
automatically add that variant to Prometheus data. All safety controls listed in
the proposal would need to be implemented and persisted by Sentinel itself,
with explicit handling for idempotency, concurrent actions, permissions,
failures and audit correlation.
