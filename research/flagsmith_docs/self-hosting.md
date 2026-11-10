[Skip to main content](https://docs.flagsmith.com/experimentation/self-hosting#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[ ![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg)![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search
  * [Getting Started](https://docs.flagsmith.com/getting-started/feature-flags)
  * [Flagsmith Concepts](https://docs.flagsmith.com/flagsmith-concepts/data-model)
  * [Managing Flags](https://docs.flagsmith.com/managing-flags/core-management)
  * [Administration and Security](https://docs.flagsmith.com/administration-and-security/)
  * [A/B Testing with Integrations](https://docs.flagsmith.com/experimentation-ab-testing)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
    * [Set Up with an Agent](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent)
    * [Connect a Warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse/)
    * [Self-Hosting and Open Source](https://docs.flagsmith.com/experimentation/self-hosting)
    * [Create Metrics](https://docs.flagsmith.com/experimentation/create-metrics)
    * [Create an Experiment](https://docs.flagsmith.com/experimentation/create-an-experiment)
    * [Run an Experiment](https://docs.flagsmith.com/experimentation/run-an-experiment)
    * [Analyse an Experiment](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
    * [Statistics Glossary](https://docs.flagsmith.com/experimentation/statistics)
    * [Example: PayPal Button](https://docs.flagsmith.com/experimentation/example-paypal-button)
  * [Best Practices](https://docs.flagsmith.com/best-practices/flag-lifecycle)
  * [Performance](https://docs.flagsmith.com/performance/edge-proxy)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/integrating-with-flagsmith/integration-overview)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/project-and-community/contributing)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/sdk-api/flagsmith-api)


  * [](https://docs.flagsmith.com/)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * Self-Hosting and Open Source


On this page
# Self-Hosting and Open Source
Beta
Experimentation is in beta.
Experimentation works in both the Open Source version and the [Enterprise Edition](https://docs.flagsmith.com/deployment-self-hosting/enterprise-edition), with no edition restriction. Self-hosted Flagsmith can store experiment events in two ways: in the [Flagsmith database](https://docs.flagsmith.com/experimentation/self-hosting#flagsmith-database) or in [your own warehouse](https://docs.flagsmith.com/experimentation/self-hosting#your-own-warehouse).
## Turning it on[​](https://docs.flagsmith.com/experimentation/self-hosting#turning-it-on "Direct link to Turning it on")
Set `EXPERIMENTATION_ENABLED=true` on the Flagsmith API. The **Warehouse** tab doesn't appear without it. See [environment variables](https://docs.flagsmith.com/deployment-self-hosting/core-configuration/environment-variables).
With the [Helm chart](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/kubernetes-openshift), and only the Flagsmith database, set it on the API without enabling the chart's experimentation services:

```


api:  





 extraEnv:  





  EXPERIMENTATION_ENABLED: 'true'  



```

## Flagsmith database[​](https://docs.flagsmith.com/experimentation/self-hosting#flagsmith-database "Direct link to Flagsmith database")
warning
For evaluating experimentation only. Events share the database that serves your flags, so they can slow Flagsmith down. For production, [connect your own warehouse](https://docs.flagsmith.com/experimentation/self-hosting#your-own-warehouse).
Events are stored in the database Flagsmith already runs on, and the SDKs send them to your Flagsmith API. There is nothing extra to run. This only works when that database is PostgreSQL.
  1. Go to **Environment Settings › Warehouse**.
  2. Select **Flagsmith database** and click **Enable** , then confirm.


![The Warehouse tab with the Flagsmith database card selected and the Enable button](https://docs.flagsmith.com/assets/images/warehouse-flagsmith-database-f410d01b59795618d6b40abe3c268259.png)
The connection shows **Connected** straight away. If Flagsmith can't read the events table, it shows **Errored** with the reason; fix it and click **Test connection** on the card.
Set each SDK's events URL to the URL shown on the card; see [SDK events URL](https://docs.flagsmith.com/experimentation/self-hosting#sdk-events-url). To verify events arrive, click **Send your first event**.
![A connected Flagsmith database card showing the events URL, an SDK snippet and the Send your first event button](https://docs.flagsmith.com/assets/images/warehouse-flagsmith-database-connected-3339c6fd7e332b37e036bc6add15ade5.png)
The connection has no settings to edit. To stop storing events, delete the connection; events already stored stay in the table.
## Your own warehouse[​](https://docs.flagsmith.com/experimentation/self-hosting#your-own-warehouse "Direct link to Your own warehouse")
Events are delivered to your own [ClickHouse](https://docs.flagsmith.com/experimentation/connect-clickhouse), [Databricks](https://docs.flagsmith.com/experimentation/connect-databricks) or [PostgreSQL](https://docs.flagsmith.com/experimentation/connect-postgresql).
  * Also run the event ingestion service, Kafka and warehouse delivery. See [Deploying](https://docs.flagsmith.com/experimentation/self-hosting#deploying).
  * Suits higher event volumes. See [Sizing experimentation](https://docs.flagsmith.com/deployment-self-hosting/scaling-and-performance/sizing-and-scaling#sizing-experimentation).


## SDK events URL[​](https://docs.flagsmith.com/experimentation/self-hosting#sdk-events-url "Direct link to SDK events URL")
By default, the SDKs send events to Flagsmith Cloud. Set each SDK's events URL to:
  * **Flagsmith database** : your Flagsmith API URL ending in `/api/`, for example `https://flagsmith.example.com/api/`.
  * **Your own warehouse** : your event ingestion service's public URL, for example `https://events.flagsmith.example.com/`.


The SDKs append `v1/events` themselves. See [Initialise](https://docs.flagsmith.com/experimentation/run-an-experiment#initialise) for each SDK.
## Things to know[​](https://docs.flagsmith.com/experimentation/self-hosting#things-to-know "Direct link to Things to know")
  * Events with a timestamp more than 10 days in the past or 24 hours in the future are rejected.
  * A batch over 2 MiB is rejected whole.
  * Flagsmith never deletes events. Monitor the size of your database or warehouse.


## Deploying[​](https://docs.flagsmith.com/experimentation/self-hosting#deploying "Direct link to Deploying")
  * [Docker](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker#experimentation): the [`docker-compose.yml`](https://github.com/Flagsmith/flagsmith/blob/main/docker-compose.yml) runs every experimentation service, with a local ClickHouse.
  * [Kubernetes and OpenShift](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/kubernetes-openshift#experimentation): the [Helm chart](https://github.com/Flagsmith/flagsmith-charts) runs the ingestion service and warehouse delivery, with your own Kafka and warehouse.


The source for the [event ingestion service](https://github.com/Flagsmith/ingestion-server) and [warehouse delivery](https://github.com/Flagsmith/warehouse-delivery) is on GitHub.
[Previous PostgreSQL](https://docs.flagsmith.com/experimentation/connect-postgresql)[Next Create Metrics](https://docs.flagsmith.com/experimentation/create-metrics)
  * [Turning it on](https://docs.flagsmith.com/experimentation/self-hosting#turning-it-on)
  * [Flagsmith database](https://docs.flagsmith.com/experimentation/self-hosting#flagsmith-database)
  * [Your own warehouse](https://docs.flagsmith.com/experimentation/self-hosting#your-own-warehouse)
  * [SDK events URL](https://docs.flagsmith.com/experimentation/self-hosting#sdk-events-url)
  * [Things to know](https://docs.flagsmith.com/experimentation/self-hosting#things-to-know)
  * [Deploying](https://docs.flagsmith.com/experimentation/self-hosting#deploying)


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
