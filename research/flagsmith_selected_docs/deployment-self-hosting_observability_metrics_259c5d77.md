<!-- Source: https://docs.flagsmith.com/deployment-self-hosting/observability/metrics -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[ ![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg)![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search
  * [Getting Started](https://docs.flagsmith.com/getting-started/feature-flags)
  * [Flagsmith Concepts](https://docs.flagsmith.com/flagsmith-concepts/data-model)
  * [Managing Flags](https://docs.flagsmith.com/managing-flags/core-management)
  * [Administration and Security](https://docs.flagsmith.com/administration-and-security/)
  * [A/B Testing with Integrations](https://docs.flagsmith.com/experimentation-ab-testing)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * [Best Practices](https://docs.flagsmith.com/best-practices/flag-lifecycle)
  * [Performance](https://docs.flagsmith.com/performance/edge-proxy)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
    * [Hosting Guides](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker)
    * [Edge Proxy](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy)
    * [Core Configuration](https://docs.flagsmith.com/category/core-configuration)
    * [MCP Server](https://docs.flagsmith.com/deployment-self-hosting/mcp-server)
    * [Scaling & Performance](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/sizing-and-scaling)
    * [Enterprise Edition](https://docs.flagsmith.com/deployment-self-hosting/enterprise-edition)
    * [Observability](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring)
      * [Monitoring](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring)
      * [OpenTelemetry](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry)
      * [Metrics](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics)
      * [Events](https://docs.flagsmith.com/deployment-self-hosting/observability/events)
    * [Administration and Maintenance](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/upgrades-and-rollbacks)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * Observability
  * Metrics


On this page
# Metrics
## Prometheus[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#prometheus "Direct link to Prometheus")
To enable the Prometheus `/metrics` endpoint, set the `PROMETHEUS_ENABLED` environment variable to `true`.
When enabled, Flagsmith serves the `/metrics` endpoint on port 9100.
The metrics provided by Flagsmith are described below.
###  `flagsmith_build_info`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_build_info "Direct link to flagsmith_build_info")
Gauge.
Flagsmith version and build information.
Labels:
  * `ci_commit_sha`
  * `version`


###  `flagsmith_cohorts_csv_sync_identifiers`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_cohorts_csv_sync_identifiers "Direct link to flagsmith_cohorts_csv_sync_identifiers")
Histogram.
Number of unique identifiers extracted per accepted cohort CSV synchronisation.
Labels:
###  `flagsmith_cohorts_csv_syncs`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_cohorts_csv_syncs "Direct link to flagsmith_cohorts_csv_syncs")
Counter.
Total number of accepted cohort CSV synchronisations, i.e. uploads that yielded at least one valid identifier and enqueued a membership sync.
Labels:
###  `flagsmith_cohorts_membership_deltas_applied`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_cohorts_membership_deltas_applied "Direct link to flagsmith_cohorts_membership_deltas_applied")
Counter.
Total number of cohort membership ledger rows transitioned to their applied state after the corresponding identity document write. The `operation` label is either `add` or `remove`.
Labels:
  * `operation`


###  `flagsmith_dynamo_environment_document_compression_ratio`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_dynamo_environment_document_compression_ratio "Direct link to flagsmith_dynamo_environment_document_compression_ratio")
Histogram.
Compression ratio (compressed_size / uncompressed_size) of environment documents.
Labels:
  * `table`


###  `flagsmith_dynamo_environment_document_size_bytes`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_dynamo_environment_document_size_bytes "Direct link to flagsmith_dynamo_environment_document_size_bytes")
Histogram.
Size of environment documents written to DynamoDB.
Labels:
  * `table`
  * `compressed`


###  `flagsmith_environment_document_cache_queries`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_environment_document_cache_queries "Direct link to flagsmith_environment_document_cache_queries")
Counter.
Results of cache retrieval for environment document. `result` label is either `hit` or `miss`.
Labels:
  * `result`


###  `flagsmith_experimentation_sdk_events`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_experimentation_sdk_events "Direct link to flagsmith_experimentation_sdk_events")
Counter.
SDK events sent to Flagsmith for environments whose warehouse is the Flagsmith database. `result` label is either `accepted` or `rejected`.
Labels:
  * `result`


###  `flagsmith_experimentation_warehouse_connection_verifications`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_experimentation_warehouse_connection_verifications "Direct link to flagsmith_experimentation_warehouse_connection_verifications")
Counter.
Outcomes of connection verification attempts against customers' own data warehouses. `result` label is either `success` or `failure`.
Labels:
  * `result`


###  `flagsmith_http_server_request_duration_seconds`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_http_server_request_duration_seconds "Direct link to flagsmith_http_server_request_duration_seconds")
Histogram.
HTTP request duration in seconds.
Labels:
  * `route`
  * `method`
  * `response_status`


###  `flagsmith_http_server_requests`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_http_server_requests "Direct link to flagsmith_http_server_requests")
Counter.
Total number of HTTP requests.
Labels:
  * `route`
  * `method`
  * `response_status`


###  `flagsmith_http_server_response_size_bytes`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_http_server_response_size_bytes "Direct link to flagsmith_http_server_response_size_bytes")
Histogram.
HTTP response size in bytes.
Labels:
  * `route`
  * `method`
  * `response_status`


###  `flagsmith_oauth2_dcr_registrations`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_oauth2_dcr_registrations "Direct link to flagsmith_oauth2_dcr_registrations")
Counter.
Total OAuth2 dynamic client registration requests, labelled by the requested token endpoint auth method and whether the registration was accepted or rejected.
Labels:
  * `token_endpoint_auth_method`
  * `outcome`


###  `flagsmith_segment_membership_backfill_duration_seconds`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_backfill_duration_seconds "Direct link to flagsmith_segment_membership_backfill_duration_seconds")
Histogram.
Duration of a segment-membership backfill for one environment.
Labels:
###  `flagsmith_segment_membership_backfill_identities`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_backfill_identities "Direct link to flagsmith_segment_membership_backfill_identities")
Counter.
Total identities mirrored from Dynamo to ClickHouse by the segment-membership backfill task across all environments.
Labels:
###  `flagsmith_segment_membership_read_duration_seconds`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_read_duration_seconds "Direct link to flagsmith_segment_membership_read_duration_seconds")
Histogram.
Duration of one segment membership page read.
Labels:
###  `flagsmith_segment_membership_refresh_duration_seconds`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_refresh_duration_seconds "Direct link to flagsmith_segment_membership_refresh_duration_seconds")
Histogram.
Duration of a single segment-membership count-refresh run for one project.
Labels:
###  `flagsmith_segment_membership_refresh_failures`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_refresh_failures "Direct link to flagsmith_segment_membership_refresh_failures")
Counter.
Total segment-membership refresh runs that failed for any reason.
Labels:
###  `flagsmith_task_processor_enqueued_tasks`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_task_processor_enqueued_tasks "Direct link to flagsmith_task_processor_enqueued_tasks")
Counter.
Total number of enqueued tasks.
Labels:
  * `task_identifier`


###  `flagsmith_task_processor_finished_tasks`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_task_processor_finished_tasks "Direct link to flagsmith_task_processor_finished_tasks")
Counter.
Total number of finished tasks. Only collected by Task Processor. `task_type` label is either `recurring` or `standard`.
Labels:
  * `task_identifier`
  * `task_type`
  * `result`


###  `flagsmith_task_processor_task_duration_seconds`[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_task_processor_task_duration_seconds "Direct link to flagsmith_task_processor_task_duration_seconds")
Histogram.
Task processor task duration in seconds. Only collected by Task Processor. `task_type` label is either `recurring` or `standard`.
Labels:
  * `task_identifier`
  * `task_type`
  * `result`


## StatsD[​](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#statsd "Direct link to StatsD")
The Flagsmith WSGI worker emits per-request access log metrics (request counts, durations, HTTP statuses) to StatsD when configured. See [StatsD](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#statsd) for setup.
[Previous OpenTelemetry](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry)[Next Events](https://docs.flagsmith.com/deployment-self-hosting/observability/events)
  * [Prometheus](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#prometheus)
    * [`flagsmith_build_info`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_build_info)
    * [`flagsmith_cohorts_csv_sync_identifiers`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_cohorts_csv_sync_identifiers)
    * [`flagsmith_cohorts_csv_syncs`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_cohorts_csv_syncs)
    * [`flagsmith_cohorts_membership_deltas_applied`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_cohorts_membership_deltas_applied)
    * [`flagsmith_dynamo_environment_document_compression_ratio`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_dynamo_environment_document_compression_ratio)
    * [`flagsmith_dynamo_environment_document_size_bytes`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_dynamo_environment_document_size_bytes)
    * [`flagsmith_environment_document_cache_queries`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_environment_document_cache_queries)
    * [`flagsmith_experimentation_sdk_events`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_experimentation_sdk_events)
    * [`flagsmith_experimentation_warehouse_connection_verifications`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_experimentation_warehouse_connection_verifications)
    * [`flagsmith_http_server_request_duration_seconds`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_http_server_request_duration_seconds)
    * [`flagsmith_http_server_requests`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_http_server_requests)
    * [`flagsmith_http_server_response_size_bytes`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_http_server_response_size_bytes)
    * [`flagsmith_oauth2_dcr_registrations`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_oauth2_dcr_registrations)
    * [`flagsmith_segment_membership_backfill_duration_seconds`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_backfill_duration_seconds)
    * [`flagsmith_segment_membership_backfill_identities`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_backfill_identities)
    * [`flagsmith_segment_membership_read_duration_seconds`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_read_duration_seconds)
    * [`flagsmith_segment_membership_refresh_duration_seconds`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_refresh_duration_seconds)
    * [`flagsmith_segment_membership_refresh_failures`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_segment_membership_refresh_failures)
    * [`flagsmith_task_processor_enqueued_tasks`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_task_processor_enqueued_tasks)
    * [`flagsmith_task_processor_finished_tasks`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_task_processor_finished_tasks)
    * [`flagsmith_task_processor_task_duration_seconds`](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#flagsmith_task_processor_task_duration_seconds)
  * [StatsD](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics#statsd)


Flagsmith
  * [Flagsmith.com](https://flagsmith.com/)
  * [X](https://x.com/getflagsmith)


Open Source
  * [GitHub](https://github.com/Flagsmith)
  * [Discord](https://discord.gg/hFhxNtXzgm)


More
  * [Blog](https://flagsmith.com/blog/)
  * [Podcast](https://flagsmith.com/podcast/)
  * [Status and Uptime](https://status.flagsmith.com/)


How-to guides
  * [.NET](https://www.flagsmith.com/blog/net-feature-flag)
  * [Angular](https://www.flagsmith.com/blog/angular-feature-flag)
  * [Flutter](https://www.flagsmith.com/blog/flutter-feature-flags)
  * [Golang](https://www.flagsmith.com/blog/golang-feature-flag)
  * [Java](https://www.flagsmith.com/blog/java-feature-toggle)
  * [JavaScript](https://www.flagsmith.com/blog/javascript-feature-flags)
  * [Kotlin/Android](https://www.flagsmith.com/blog/feature-flags-android)
  * [Node.js](https://www.flagsmith.com/blog/nodejs-feature-flags)
  * [PHP](https://www.flagsmith.com/blog/php-feature-flags)
  * [Python](https://www.flagsmith.com/blog/python-feature-flag)
  * [React Native](https://www.flagsmith.com/blog/update-your-react-native-app-using-remote-config)
  * [Ruby](https://www.flagsmith.com/blog/ruby-feature-flags)
  * [Spring Boot](https://www.flagsmith.com/blog/spring-boot-feature-flags)
  * [Swift/iOS](https://www.flagsmith.com/blog/swift-ios-feature-flags)


Copyright © 2026 Bullet Train Ltd. Built with Docusaurus.