<!-- Source: https://docs.flagsmith.com/deployment-self-hosting -->

[Skip to main content](https://docs.flagsmith.com/deployment-self-hosting#__docusaurus_skipToContent_fallback)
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
    * [Administration and Maintenance](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/upgrades-and-rollbacks)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * Deployment and Self-hosting


On this page
# Deployment and Self-hosting
Welcome to the Flagsmith deployment and self-hosting guide. This section provides comprehensive information on how to deploy and manage your own Flagsmith instance in your infrastructure.
## What is Self-hosting?[​](https://docs.flagsmith.com/deployment-self-hosting#what-is-self-hosting "Direct link to What is Self-hosting?")
Self-hosting Flagsmith allows you to run the complete Flagsmith platform within your own infrastructure, giving you full control over your data, security policies, and deployment environment. This is ideal for organisations that require:
  * **Data sovereignty** : Keep your feature flag data within your own infrastructure
  * **Custom integrations** : Integrate with your existing tooling and workflows
  * **Enhanced security** : Implement your own security policies and compliance requirements
  * **Offline capabilities** : Deploy in environments with limited or no internet access


## Deployment Options[​](https://docs.flagsmith.com/deployment-self-hosting#deployment-options "Direct link to Deployment Options")
Flagsmith supports multiple deployment methods to suit different infrastructure requirements:
### Quick Start Options[​](https://docs.flagsmith.com/deployment-self-hosting#quick-start-options "Direct link to Quick Start Options")
  * **[One-click installers](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/one-click-installers)** : Get up and running quickly with pre-configured deployment options
  * **[Docker deployment](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker)** : Containerised deployment using Docker and Docker Compose
  * **[Manual installation](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/manual-installation)** : Step-by-step installation guide for custom deployments


### Cloud Platform Support[​](https://docs.flagsmith.com/deployment-self-hosting#cloud-platform-support "Direct link to Cloud Platform Support")
  * **[AWS deployment](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/cloud-providers/aws)** : Deploy on Amazon Web Services
  * **[Google Cloud Platform](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/cloud-providers/google-cloud)** : Deploy on Google Cloud Platform
  * **[Aptible](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/cloud-providers/aptible)** : Deploy on Aptible platform


### Enterprise Orchestration[​](https://docs.flagsmith.com/deployment-self-hosting#enterprise-orchestration "Direct link to Enterprise Orchestration")
  * **[Kubernetes and OpenShift](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/kubernetes-openshift)** : Full Kubernetes deployment with Helm charts and operators
  * **[Enterprise Edition](https://docs.flagsmith.com/deployment-self-hosting/enterprise-edition)** : Additional features and capabilities for enterprise deployments


## Core Configuration[​](https://docs.flagsmith.com/deployment-self-hosting#core-configuration "Direct link to Core Configuration")
Once deployed, you'll need to configure your Flagsmith instance:
  * **[Initial Setup](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup)** : Create your first superuser and initialise the platform
  * **[Environment Variables](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables)** : Configure application settings and connections
  * **[Email Setup](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/email-setup)** : Configure email notifications and password resets
  * **[Caching Strategies](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/caching-strategies)** : Optimise performance with Redis and other caching options
  * **[Running Flagsmith on Flagsmith](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/running-flagsmith-on-flagsmith)** : Use Flagsmith to manage Flagsmith itself


## Scaling and Performance[​](https://docs.flagsmith.com/deployment-self-hosting#scaling-and-performance "Direct link to Scaling and Performance")
As your usage grows, you'll need to consider scaling and performance:
  * **[Sizing and Scaling](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/sizing-and-scaling)** : Understand resource requirements and scaling strategies
  * **[Asynchronous Task Processor](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/asynchronous-task-processor)** : Configure background task processing
  * **[Using InfluxDB for Analytics](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/using-influxdb-for-analytics)** : Set up analytics storage
  * **[Load Testing](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/load-testing)** : Test your deployment under load


## Observability[​](https://docs.flagsmith.com/deployment-self-hosting#observability "Direct link to Observability")
Monitor the health and behaviour of your deployment:
  * **[Monitoring](https://docs.flagsmith.com/deployment-self-hosting/observability/monitoring)** : Set up monitoring and alerting
  * **[Metrics](https://docs.flagsmith.com/deployment-self-hosting/observability/metrics)** : Prometheus metrics exported by the backend
  * **[Events](https://docs.flagsmith.com/deployment-self-hosting/observability/events)** : Structured events emitted by the backend
  * **[OpenTelemetry](https://docs.flagsmith.com/deployment-self-hosting/observability/opentelemetry)** : Export traces and logs via OTLP


## Administration and Maintenance[​](https://docs.flagsmith.com/deployment-self-hosting#administration-and-maintenance "Direct link to Administration and Maintenance")
Ongoing administration tasks to keep your deployment running smoothly:
  * **[Using the Django Admin](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/using-the-django-admin)** : Access and manage your deployment through the admin interface
  * **[Upgrades and Rollbacks](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/upgrades-and-rollbacks)** : Safely upgrade your deployment and roll back if needed
  * **[Troubleshooting](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/troubleshooting)** : Common issues and their solutions


## Edge Proxy[​](https://docs.flagsmith.com/deployment-self-hosting#edge-proxy "Direct link to Edge Proxy")
For high-performance deployments:
  * **[Edge Proxy](https://docs.flagsmith.com/deployment-self-hosting/edge-proxy)** : Deploy edge proxies for improved performance and reduced latency


## Getting Started[​](https://docs.flagsmith.com/deployment-self-hosting#getting-started "Direct link to Getting Started")
To get started with self-hosting Flagsmith:
  1. **Choose your deployment method** : Start with [Docker](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker) for a quick setup, or use [one-click installers](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/one-click-installers) for cloud platforms
  2. **Configure your environment** : Set up [environment variables](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables) and [email configuration](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/email-setup)
  3. **Initialise your instance** : Create your first superuser using the [initial setup guide](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/initial-setup)
  4. **Scale as needed** : Monitor your deployment and scale using the [scaling guides](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/sizing-and-scaling)


## Support[​](https://docs.flagsmith.com/deployment-self-hosting#support "Direct link to Support")
If you encounter issues during deployment or need assistance with enterprise features, please refer to our [troubleshooting guide](https://docs.flagsmith.com/deployment-self-hosting/administration-and-maintenance/troubleshooting) or contact our support team.
For enterprise deployments with additional features and support, consider the [Enterprise Edition](https://docs.flagsmith.com/deployment-self-hosting/enterprise-edition).
[Previous Webhook](https://docs.flagsmith.com/third-party-integrations/webhook)[Next Docker](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker)
  * [What is Self-hosting?](https://docs.flagsmith.com/deployment-self-hosting#what-is-self-hosting)
  * [Deployment Options](https://docs.flagsmith.com/deployment-self-hosting#deployment-options)
    * [Quick Start Options](https://docs.flagsmith.com/deployment-self-hosting#quick-start-options)
    * [Cloud Platform Support](https://docs.flagsmith.com/deployment-self-hosting#cloud-platform-support)
    * [Enterprise Orchestration](https://docs.flagsmith.com/deployment-self-hosting#enterprise-orchestration)
  * [Core Configuration](https://docs.flagsmith.com/deployment-self-hosting#core-configuration)
  * [Scaling and Performance](https://docs.flagsmith.com/deployment-self-hosting#scaling-and-performance)
  * [Observability](https://docs.flagsmith.com/deployment-self-hosting#observability)
  * [Administration and Maintenance](https://docs.flagsmith.com/deployment-self-hosting#administration-and-maintenance)
  * [Edge Proxy](https://docs.flagsmith.com/deployment-self-hosting#edge-proxy)
  * [Getting Started](https://docs.flagsmith.com/deployment-self-hosting#getting-started)
  * [Support](https://docs.flagsmith.com/deployment-self-hosting#support)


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