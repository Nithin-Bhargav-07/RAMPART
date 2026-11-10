# RAMPART — Flagsmith Python SDK Version Verification

## Recommendation

Pin the official Python SDK to:

```text
flagsmith==6.5.0
```

As of this verification, PyPI reports `6.5.0` as the latest non-yanked
release. The corresponding official Git tag is `v6.5.0`, at commit
`b995df487f6e1355794add6767ea79a024c3437b`.

For fully reproducible resolution, also pin the SDK's runtime engine dependency
to the version selected for this verification:

```text
flagsmith==6.5.0
flagsmith-flag-engine==11.1.2
```

The SDK release declares `flagsmith-flag-engine>=11.1.2,<12.0.0`; the second
pin is therefore an explicit reproducibility choice, not a separately required
public API pin.

## Release evidence

**Verified:**

- [PyPI package metadata](https://pypi.org/pypi/flagsmith/json) reports version
  `6.5.0`, `yanked: false`, Python requirement `>=3.10,<4`, and the dependency
  `flagsmith-flag-engine<12.0.0,>=11.1.2`.
- The official [v6.5.0 Git tag](https://github.com/Flagsmith/flagsmith-python-client/tree/v6.5.0)
  resolves to commit
  [`b995df487f6e1355794add6767ea79a024c3437b`](https://github.com/Flagsmith/flagsmith-python-client/commit/b995df487f6e1355794add6767ea79a024c3437b).
- The immutable release
  [`pyproject.toml`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/pyproject.toml)
  declares SDK version `6.5.0`, Python `>=3.10,<4`, and the engine range above.

This report inspects the `v6.5.0` tag, not the moving `main` branch.

## Verified API and model behaviour

### Identity evaluation

[`Flagsmith.get_identity_flags`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/flagsmith.py#L292-L319)
has the signature:

```python
get_identity_flags(
    identifier: str,
    traits: Optional[TraitMapping] = None,
    *,
    transient: bool = False,
) -> Flags
```

With local evaluation enabled and an environment document available, it calls
the local-document path. Otherwise it calls the remote identity API. `traits`
defaults to `{}`; `transient=True` prevents identity persistence in the remote
path.

### `Flags.get_flag`

[`Flags.get_flag`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/models.py#L276-L308)
returns `Flag | DefaultFlag`.

- If the requested feature is present, it returns the evaluated `Flag`.
- If it is absent and `default_flag_handler` is configured, it returns that
  handler's `DefaultFlag`.
- If it is absent and no handler is configured, it raises
  `FlagsmithFeatureDoesNotExistError`.
- `is_feature_enabled()` and `get_feature_value()` delegate to `get_flag()`, so
  they have the same missing-feature behaviour.

### `Flag` fields

The immutable release defines [`Flag`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/models.py#L109-L130)
as a dataclass containing:

```python
enabled: bool
value: str | int | float | bool | None
feature_id: int
feature_name: str
variant: str | None
reason: str | None
is_default: bool = False
experiment: ExperimentMetadata | None
```

`Flag.from_api_flag()` maps `enabled`, `feature_state_value`, optional
`variant`, optional `reason`, and optional `metadata.experiment`; see
[`models.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/models.py#L135-L151).
Local engine results are mapped by `Flag.from_evaluation_result()` in the same
file.

### `DefaultFlag`

[`DefaultFlag`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/models.py#L104-L112)
inherits `enabled` and `value` from `BaseFlag` and sets
`is_default=True`. It does **not** define `variant`, `reason`, feature
metadata, or `experiment`.

Therefore RAMPART must record a default result as a fallback/default outcome,
not as a selected control or treatment variant.

## Assignment and representation findings

| Case | Verified representation |
|---|---|
| Missing flag, no default handler | `FlagsmithFeatureDoesNotExistError` from `get_flag()` |
| Missing flag, default handler | `DefaultFlag(enabled=<handler value>, value=<handler value>, is_default=True)`; no variant or experiment metadata |
| Existing disabled flag | `Flag(enabled=False, ...)`; `value`, `variant`, `reason`, and experiment metadata remain data-dependent and must not be inferred from `enabled` |
| Existing non-multivariate flag | `Flag` with optional `variant`; the model permits `None`, but this alone does not establish whether the flag is control, unassigned, or not an experiment |
| Multivariate control/treatment assignment | The selected result can carry `Flag.variant` as the variant key and `Flag.value` as the configured value. The SDK model does not convert `variant=None` into control |
| Experiment enrolment | `Flag.experiment` is optional and is populated from `metadata.experiment` when evaluation metadata contains it |

The source explicitly confirms that `variant=None` is possible and that the
experiment helper treats “no variant” as a separate outcome. It does **not**
provide a universal rule that `None` means control. RAMPART must preserve
`None` as `unknown/not-reported` unless the application or Flagsmith response
provides an explicit control variant key.

## `Flag.experiment.id`

`Flag.experiment.id` is accessible only when all of the following hold:

1. the result is a real `Flag`, not a `DefaultFlag`;
2. the evaluation result contains `metadata.experiment`;
3. the metadata contains the experiment `id` (and the required name and
   `in_experiment` fields used by `ExperimentMetadata.from_api_metadata()`).

The metadata model is defined in
[`models.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/models.py#L76-L103).

Environment-only local evaluation deliberately removes experiment metadata:
[`local_evaluation.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/local_evaluation.py#L62-L75)
documents that only identity evaluations enrol an identity in an experiment.
An identity local evaluation may carry experiment metadata when the engine
result supplies it. RAMPART must therefore not assume that every multivariate
flag has an experiment ID.

The SDK's
[`get_experiment_flag`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/flagsmith.py#L344-L415)
records an exposure only when the result is a real flag, enabled, enrolled in
the running experiment, and has a non-`None` variant. This is a useful
verification of the SDK's semantics, but exposure analytics are not request
health metrics.

## Minimal verification test

The following test verifies the wrapper-facing model contract without making a
network call. It is a proposed RAMPART test, not a change to the Flagsmith SDK:

```python
import pytest

from flagsmith.exceptions import FlagsmithFeatureDoesNotExistError
from flagsmith.models import DefaultFlag, ExperimentMetadata, Flag, Flags


def test_v650_flag_contract() -> None:
    flag = Flag(
        enabled=True,
        value="blue-config",
        feature_id=7,
        feature_name="checkout",
        variant="treatment_blue",
        reason="FEATURE_SEGMENT_MATCH",
        experiment=ExperimentMetadata(
            id=42,
            name="checkout experiment",
            in_experiment=True,
        ),
    )
    flags = Flags(flags={"checkout": flag})

    result = flags.get_flag("checkout")

    assert result.enabled is True
    assert result.value == "blue-config"
    assert result.variant == "treatment_blue"
    assert result.reason == "FEATURE_SEGMENT_MATCH"
    assert result.experiment is not None
    assert result.experiment.id == 42


def test_v650_missing_flag_without_default_handler_raises() -> None:
    with pytest.raises(FlagsmithFeatureDoesNotExistError):
        Flags(flags={}).get_flag("missing")


def test_v650_default_flag_has_no_assignment_metadata() -> None:
    default = DefaultFlag(enabled=False, value=None)

    assert default.is_default is True
    assert not hasattr(default, "variant")
    assert not hasattr(default, "experiment")
```

For an integration test of `get_identity_flags()`, mock the SDK's remote
identity response or provide a v6.5.0 environment document, then assert the
returned `Flags.get_flag()` object. The exact selected variant depends on the
document's feature/segment configuration and identity, so it cannot be proved
by constructing a generic `Flag` alone.

## Recommended RAMPART handling

Capture an immutable snapshot with at least:

```text
is_default, enabled, value, variant, experiment.id (if present), reason
```

Use these states distinctly:

- `default`: `is_default=True`;
- `disabled`: real `Flag` with `enabled=False`;
- `assigned`: real `Flag` with a non-`None` `variant`;
- `not_reported`: real `Flag` with `variant=None`.

Do not label `not_reported` as `control` without an explicit product-level
mapping. Do not use `value` as a substitute for `variant` unless the
experiment contract explicitly defines them as identical.

## Unresolved questions

- The SDK source does not establish a universal control-variant key for all
  Flagsmith configurations.
- Exact remote API payloads for every disabled/non-multivariate combination
  depend on the Flagsmith API and configuration; this release maps optional
  fields but does not invent them.
- Local environment-document freshness and runtime refresh behaviour depend on
  SDK configuration and deployment.
- The package's dependency range permits multiple flag-engine patch/minor
  versions unless RAMPART pins the transitive dependency explicitly.

## References

- [PyPI metadata for `flagsmith`](https://pypi.org/pypi/flagsmith/json)
- [v6.5.0 `pyproject.toml`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/pyproject.toml)
- [v6.5.0 `flagsmith.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/flagsmith.py)
- [v6.5.0 `models.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/models.py)
- [v6.5.0 `local_evaluation.py`](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/flagsmith/local_evaluation.py)
- [v6.5.0 model tests](https://github.com/Flagsmith/flagsmith-python-client/blob/v6.5.0/tests/test_models.py)
