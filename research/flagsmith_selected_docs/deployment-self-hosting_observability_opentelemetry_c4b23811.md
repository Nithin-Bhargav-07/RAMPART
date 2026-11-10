<!-- Source: https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#__docusaurus_skipToContent_fallback)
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
  * OpenTelemetry


On this page
# OpenTelemetry
Flagsmith supports exporting distributed traces and structured logs over [OTLP](https://opentelemetry.io/docs/specs/otel/protocol/), the OpenTelemetry Protocol. This lets you send observability data to any OTLP-compatible backend (e.g. SigNoz, Grafana Tempo, Jaeger, Datadog) without vendor lock-in.
OTel instrumentation is opt-in and has no runtime overhead when disabled.
## Configuration[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#configuration "Direct link to Configuration")
Set `OTEL_EXPORTER_OTLP_ENDPOINT` to the base OTLP/HTTP URL of your collector (e.g. `http://collector:4318`) to enable OTel export. When unset, no OTel code is loaded and there is no runtime overhead.
Standard `OTEL_*` environment variables are also respected by the underlying OTel SDK. For example:
  * `OTEL_SERVICE_NAME` — overrides the `service.name` resource attribute (defaults to `flagsmith-api` or `flagsmith-task-processor`).
  * `OTEL_RESOURCE_ATTRIBUTES` — adds custom resource attributes.
  * `OTEL_EXPORTER_OTLP_HEADERS` — sets authentication headers for the OTLP exporter.


### Example: Docker Compose[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#example-docker-compose "Direct link to Example: Docker Compose")

```


api:  





 environment:  





  OTEL_EXPORTER_OTLP_ENDPOINT: http://otel-collector:4318  



```

## Traces[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#traces "Direct link to Traces")
When enabled, Flagsmith produces distributed traces for every HTTP request.
### What gets instrumented[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#what-gets-instrumented "Direct link to What gets instrumented")  
| Layer  | Instrumentation  | Span example  |  
| --- | --- | --- |  
| HTTP requests  | Django auto-instrumentation  | `GET /api/v1/organisations/{pk}/`  |  
| Database queries  | psycopg2 auto-instrumentation  |  `SELECT` (with full SQL in `db.statement`)  |  
| Redis commands  | Redis auto-instrumentation  |  `GET` / `SET` / `EVAL`  |  
Each HTTP request creates a root server span with child client spans for every database query and Redis command executed during the request.
### Span naming[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#span-naming "Direct link to Span naming")
HTTP spans are named `{METHOD} {route_template}`, where the route template matches the path format used in the OpenAPI spec:
  * `POST /api/v1/environments/{environment_api_key}/featurestates/`
  * `GET /api/v1/projects/{project_pk}/features/`


The `http.route` attribute is set to the same normalised template.
### Trace context propagation[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#trace-context-propagation "Direct link to Trace context propagation")
Flagsmith propagates [W3C TraceContext](https://www.w3.org/TR/trace-context/) and [W3C Baggage](https://www.w3.org/TR/baggage/) headers. If an upstream service sends a `traceparent` header, Flagsmith's spans join the existing trace. Baggage entries are forwarded into structlog attributes (see below).
### SQL commenter[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#sql-commenter "Direct link to SQL commenter")
The psycopg2 instrumentor has [SQL commenter](https://google.github.io/sqlcommenter/) enabled. This appends trace context as a SQL comment to every query sent to PostgreSQL:

```


SELECT "organisations_organisation"."id" FROM "organisations_organisation"  





/*traceparent='00-abc123...-def456...-01'*/  



```

This allows correlating slow queries in PostgreSQL logs or `pg_stat_statements` back to the originating trace, without any changes to PostgreSQL configuration.
### Excluding paths[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#excluding-paths "Direct link to Excluding paths")
Health check endpoints and other high-frequency, low-value paths can be excluded from tracing:

```


OTEL_TRACING_EXCLUDED_URL_PATHS=health/liveness,health/readiness  



```

Excluded paths produce no spans at all.
## Structured logs[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#structured-logs "Direct link to Structured logs")
Flagsmith uses [structlog](https://www.structlog.org/) for application logging. When OTel is enabled, structlog events are exported as OTLP log records. The `flagsmith.event` attribute duplicates the event name for backends that don't surface OTel's `EventName` field.
See the [Events reference](https://docs.flagsmith.com/deployment-self-hosting/observability/events) for the catalogue of structured events the backend emits, with attributes and source locations.
### Span events[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#span-events "Direct link to Span events")
When a structlog event is emitted inside an active span (e.g. during an HTTP request), it is also attached as a [span event](https://opentelemetry.io/docs/concepts/signals/traces/#span-events) with the same name and attributes. This makes application log events visible in trace detail views without requiring separate log correlation.
### Console output[​](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#console-output "Direct link to Console output")
When OTel is enabled, structlog events also include `trace_id` and `span_id` fields in their console/JSON output when an active span exists:

```


2025-03-31T15:34:32Z [info] list_organisations [organisations] trace_id=aabb... span_id=ccdd... user_id=1  



```

[Previous Monitoring](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring)[Next Metrics](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics)
  * [Configuration](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#configuration)
    * [Example: Docker Compose](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#example-docker-compose)
  * [Traces](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#traces)
    * [What gets instrumented](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#what-gets-instrumented)
    * [Span naming](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#span-naming)
    * [Trace context propagation](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#trace-context-propagation)
    * [SQL commenter](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#sql-commenter)
    * [Excluding paths](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#excluding-paths)
  * [Structured logs](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#structured-logs)
    * [Span events](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#span-events)
    * [Console output](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry#console-output)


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