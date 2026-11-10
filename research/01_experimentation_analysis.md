Technical Analysis Report: Flagsmith Experimentation (Beta)

This report provides a comprehensive technical decomposition of the Flagsmith
Experimentation feature based on the provided documentation.

1. Experimentation Architecture and Workflow

Flagsmith Experimentation implements an end-to-end A/B testing pipeline that
separates feature delivery from result analysis.

The high-level data flow is as follows:

1.  Configuration: A multivariate feature flag is created and associated with an
    experiment.
2.  Delivery: The Flagsmith SDK serves a variation to an identified user
    (Exposure).
3.  Collection: The SDK sends exposure and conversion events to a data warehouse
    via an ingestion service.
4.  Aggregation: The platform queries the warehouse to compute metrics based on
    defined aggregation rules.
5.  Analysis: A built-in Bayesian statistics engine calculates lift, credible
    intervals, and win probability.

Standard Operational Workflow: Connect Warehouse \rightarrow Define Metrics
\rightarrow Create Experiment (Flag + Rollout + Metric) \rightarrow Instrument
App (Exposures + Conversions) \rightarrow Analyse Results \rightarrow Roll out
Winner.

2. Features and Capabilities

  - Multivariate Testing: Support for multiple variations beyond a simple A/B
    split.
  - Bayesian Statistics Engine: Provides "Chance to beat control" and "Credible
    Intervals" rather than frequentist p-values.
  - Deterministic Bucketing: Users are assigned to variations based on their
    identity key, ensuring a consistent experience.
  - Sample Ratio Mismatch (SRM) Detection: A health check that warns if the
    observed traffic split deviates significantly from the configured split.
  - Traffic Control: Ability to define a global "Rollout" percentage (who enters
    the experiment) and a "Variation Split" (how they are distributed).
  - Data Quality Guardrails:
      - "Collecting data" state for small sample sizes (under 50 identities/5
        conversions).
      - Quarantine system for identities that "flicker" (see more than one
        variation).
      - Deduplication of exposures per identity.

3. Core Experimentation Logic

Feature Flags & Variants

  - Control: The baseline is the current value of the multivariate flag.
  - Treatment: Variations added to the flag.
  - Keys: Every variation must have a key to record exposures. Variations
    without keys are not counted.

Exposures

  - An exposure occurs when an identity is served a variation.
  - Implicit Exposure: Calling getExperimentFlag (or useExperiment in React)
    evaluates the flag and records the exposure in one step.
  - Explicit Exposure: Users can evaluate a flag normally and call
    trackExposureEvent manually at the point of display.
  - Attribution: An identity is counted once, based on the variation it saw
    first.

Conversions

  - Conversion events are named events sent via the SDK.
  - Post-Exposure Attribution: An event only counts as a conversion if the
    identity was exposed to the experiment first.
  - Case Sensitivity: Event names must match the metric definition exactly.

4. APIs, SDKs, and Integration Points

Supported SDKs (Minimum Versions)

  - JavaScript/React: @flagsmith/flagsmith 12.4.0+
  - Python: flagsmith 6.3.0+
  - Java: com.flagsmith:flagsmith-java-client 8.2.0+
  - Node.js: @flagsmith/nodejs 9.1.0+
  - Go: flagsmith-go-client/v5 v5.3.0+
  - Flutter: flagsmith 6.2.0+

Key API Endpoints

  - Metrics: POST api/v1/environments/<env>/experiment-metrics/
  - Experiments: POST api/v1/environments/<env>/experiments/
  - Control: POST api/v1/environments/<env>/experiments/<id>/start/
  - Results: POST .../results/refresh/ and GET .../results/
  - Warehouse Check: GET api/v1/environments/<env>/warehouse-connections/

5. Warehouse Support and Data Flow

Experiment data is not stored in the primary flags database for production use;
it requires a dedicated warehouse.

Supported Warehouses

  - Managed Flagsmith Warehouse: Hosted by Flagsmith (Cloud only).
  - Bring Your Own (BYO): ClickHouse, Databricks, or PostgreSQL.
  - Coming Soon: Snowflake, BigQuery.

Data Path (Self-Hosted)

SDK \rightarrow Event Ingestion Service \rightarrow Kafka \rightarrow Warehouse
Delivery \rightarrow Warehouse (ClickHouse/etc.).

Self-Hosted Database Option

For evaluation only, events can be stored directly in the Flagsmith PostgreSQL
database. This bypasses Kafka/Ingestion services but can degrade performance.

6. Configuration Requirements and Dependencies

  - Environment Variable: Self-hosted instances must set
    EXPERIMENTATION_ENABLED=true.
  - Identity: Users must be identified. Anonymous users require a persistent
    GUID.
  - SDK Init: Must be initialized with enableEvents: true.
  - Warehouse: One connected warehouse per environment is mandatory before
    experiments can be created.
  - CLI: Flagsmith CLI v2+ is used for automation and setup.

7. Limitations, Restrictions, and Gaps

  - Evaluation Mode: Currently supports Remote Evaluation only. Local evaluation
    is explicitly listed as "in progress."
  - Flag Locking: Once an experiment starts, the flag configuration and
    variations are locked.
  - Event Window: Events older than 10 days or more than 24 hours in the future
    are rejected.
  - Batch Limits: Event batches exceeding 2 MiB are rejected entirely.
  - Metric Constraints: Sum and Mean aggregations require a numeric value
    property to be sent with the event.
  - Data Refresh: Results can only be refreshed once every 5 minutes.
  - One Experiment Limit: A flag can only be part of one active experiment at a
    time.

8. Potential Extension Points

  - Warehouse Connectors: The architecture allows for new warehouse types (e.g.,
    the upcoming Snowflake/BigQuery integrations).
  - Custom Ingestion: The event ingestion service and warehouse delivery are
    open source on GitHub.
  - Metric Definitions: New aggregation types could theoretically be added to
    the aggregation field (currently: Occurrence, Count, Sum, Mean).
  - Local Evaluation: A gap exists for local evaluation of experiments.

9. Capabilities to Avoid Reinventing

Developers should leverage the following existing infrastructure:

  - Bayesian Calculation Engine: The logic for win probability and credible
    intervals.
  - Deterministic Bucketing: The mechanism that maps identity keys to
    variations.
  - SDK Event Buffering: The logic that batches events every 10 seconds and
    handles flushing.
  - SRM Logic: The statistical check for traffic split imbalances.
  - Identity-based Joining: The logic that links exposures to subsequent
    conversions.

10. Technical References Summary

| Topic                   | Documentation Section                                           |
| :---------------------- | :-------------------------------------------------------------- |
| **Metric Aggregations** | `Create Metrics` $\rightarrow$ `Fields`                         |
| **Bayesian Logic/SRM**  | `Statistics Glossary`                                           |
| **SDK Implementation**  | `Run an Experiment` $\rightarrow$ `Instrument your application` |
| **Self-Hosting Setup**  | `Self-Hosting and Open Source`                                  |
| **Warehouse Statuses**  | `Connect a Warehouse` $\rightarrow$ `Connection statuses`       |
| **API Payloads**        | `Set Up with an Agent` $\rightarrow$ `The prompt`               |

Questions to Verify Against the Source Code

1.  Local Evaluation: Since the docs say this is "in progress," is there any
    partial implementation in the current SDKs or API?
2.  Event Deduplication: Exactly how is the "first-exposure" timestamp stored
    and queried in the warehouse to ensure duplicate immunity?
3.  Quarantine Logic: What is the specific SQL/logic used to identify
    "quarantined" identities (those seeing >1 variant)?
4.  SRM Calculation: What is the exact statistical test (e.g., Chi-squared) used
    to determine if a split is a "one-in-a-thousand event"?
5.  Locking Mechanism: How is the "lock" on the flag enforced in the API—is it a
    database flag or a permission check?
6.  Batching Logic: In the SDKs, how is the 2 MiB limit calculated (raw JSON
    size or compressed)?
