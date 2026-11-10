<!-- Source: https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#__docusaurus_skipToContent_fallback)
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
  * Monitoring


On this page
# Monitoring
Monitoring your Flagsmith instance is crucial for keeping things running smoothly, spotting issues early, and making sure your platform is performing as expected. Whether you're running a small self-hosted setup or a large-scale deployment, having the right monitoring tools in place will help you keep tabs on system health, performance, and usage.
This page covers how to integrate Flagsmith with popular monitoring solutions like AppDynamics and StatsD. We'll walk you through the setup steps and share some tips for getting the most out of your monitoring stack.
## AppDynamics[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#appdynamics "Direct link to AppDynamics")
info
AppDynamics is an Enterprise only feature.
The application supports the use of AppDynamics for monitoring purposes. In order to set up AppDynamics for your environment, follow the steps below:
note
There is a bug in the AppDynamics wizard that sets the value `ssl = (on)` which needs to be changed to `ssl = on`
  1. Set up your application in your AppDynamics dashboard using the "Getting Started Wizard - Python".
  2. In the wizard, you will need to select the "uWSGI with Emperor: Module Directive" when choosing a deployment method.
  3. On completing the wizard, you will be provided with a configuration file like the one seen here in the appdynamics.template.cfg provided, except with your application information. Make a copy of this information and place it in a file.


### Running with Docker[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#running-with-docker "Direct link to Running with Docker")
When running with traditional Docker, you can use the code snippet below to inject the required information for running AppDynamics:

```


docker run -t \{image_name\} -v \{config_file_path\}:/etc/appdynamics.cfg -e APP_DYNAMICS=on  



```

Replacing the values for:
  * **{image_name}** : the tagged name of the Docker image you are using
  * **{config_file_path}** : the absolute path of the appdynamics.cfg file on your system


### Running with Docker Compose[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#running-with-docker-compose "Direct link to Running with Docker Compose")
When running with the `docker-compose.yml` file provided, ensure the `APP_DYNAMICS` environment variable is set to `on` as seen below:

```


api:  





 build:  





 context: .  





 dockerfile: docker/Dockerfile  





 env:  





  APP_DYNAMICS: 'on'  





 volumes:  





  - \{config_file_path\}:/etc/appdynamics.cfg  



```

Replacing the value for **{config_file_path}** with the absolute path of the appdynamics.cfg file on your system.
Running the command below will build the Docker image with all the AppDynamics config included:

```


docker-compose -f docker-compose.yml build  



```

This image can then be run locally using the docker-compose `up` command as seen below:

```


docker-compose -f docker-compose.yml up  



```

### Additional Settings[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#additional-settings "Direct link to Additional Settings")
If you need additional AppDynamics setup options, you can find the other environment variables you can set [here](https://docs.appdynamics.com/display/PRO21/Python+Agent+Settings).
## Prometheus[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#prometheus "Direct link to Prometheus")
To enable the Prometheus `/metrics` endpoint, set the `PROMETHEUS_ENABLED` environment variable to `true`.
For the full list of metrics, see the [Metrics reference](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics).
## StatsD[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#statsd "Direct link to StatsD")
Set `STATSD_HOST` to enable. Optional:
  * `STATSD_PORT` — defaults to `8125`.
  * `STATSD_PREFIX` — defaults to `flagsmith.api`.


See the [Gunicorn instrumentation docs](https://gunicorn.org/instrumentation/) for the full list of metrics.
## Task Processor Monitoring[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#task-processor-monitoring "Direct link to Task Processor Monitoring")
There are a number of options for monitoring the task processor's health.
### Health Checks[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#health-checks "Direct link to Health Checks")
A task processor container exposes `/health/readiness` and `/health/liveness` endpoints for readiness and liveness probes. The endpoints run simple availability checks. To include a test that enqueues a task and makes sure it's run to your readiness probe, set `ENABLE_TASK_PROCESSOR_HEALTH_CHECK` environment variable to `True`.
### Task Statistics[​](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#task-statistics "Direct link to Task Statistics")
Both API and task processor expose an endpoint which returns task processor statistics in JSON format. This endpoint is available at `GET /processor/monitoring`. See an example response below:

```


{  





 "waiting": 1 // The number of tasks waiting in the queue.  





}  



```

[Previous Enterprise Edition](https://docs.flagsmith.com/deployment-self-hosting/enterprise-edition)[Next OpenTelemetry](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry)
  * [AppDynamics](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#appdynamics)
    * [Running with Docker](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#running-with-docker)
    * [Running with Docker Compose](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#running-with-docker-compose)
    * [Additional Settings](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#additional-settings)
  * [Prometheus](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#prometheus)
  * [StatsD](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#statsd)
  * [Task Processor Monitoring](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#task-processor-monitoring)
    * [Health Checks](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#health-checks)
    * [Task Statistics](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring#task-statistics)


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