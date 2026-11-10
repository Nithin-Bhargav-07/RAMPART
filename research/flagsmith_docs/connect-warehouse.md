[Skip to main content](https://docs.flagsmith.com/experimentation/connect-a-warehouse#__docusaurus_skipToContent_fallback)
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
      * [ClickHouse](https://docs.flagsmith.com/experimentation/connect-clickhouse)
      * [Databricks](https://docs.flagsmith.com/experimentation/connect-databricks)
      * [PostgreSQL](https://docs.flagsmith.com/experimentation/connect-postgresql)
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
  * Connect a Warehouse


On this page
# Connect a Warehouse
Beta
Experimentation is in beta.
Experiment data (exposures and conversion events) is stored and queried in a data warehouse. Each environment has one warehouse connection, and it must be in place before you can create experiments.
Self-hosted
The managed Flagsmith warehouse is only available on Flagsmith Cloud. When self-hosting, see [Self-Hosting and Open Source](https://docs.flagsmith.com/experimentation/self-hosting).
Plans
On Flagsmith Cloud, connecting your own ClickHouse, Databricks or PostgreSQL requires a [Scale-Up or Enterprise subscription](https://www.flagsmith.com/pricing). Self-hosted Flagsmith has no plan restriction.
## Connect the Flagsmith warehouse[​](https://docs.flagsmith.com/experimentation/connect-a-warehouse#connect-the-flagsmith-warehouse "Direct link to Connect the Flagsmith warehouse")
The **Flagsmith** warehouse is managed and hosted by Flagsmith. There is nothing to provision or configure.
  1. Go to **Environment Settings › Warehouse**.
  2. Select **Flagsmith** and click **Enable** , then confirm.


![The Warehouse tab with the Flagsmith managed warehouse selected](https://docs.flagsmith.com/assets/images/warehouse-tab-5d62bf69090f94dc2a1a3327d6468864.png)
The connection is created immediately. To verify that events can flow, click **Send your first event** and Flagsmith sends a test event on your behalf. The connection shows **Pending Connection** while it waits for the first event, and switches to **Connected** as soon as the environment's first event arrives; an event sent from your own application counts too, not just the test event.
note
Processing the first event can take up to a few hours. The status refreshes about once a minute while you keep the Warehouse tab open.
Once connected, the warehouse card shows the total number of events received and the number of unique event names, which is useful to verify that instrumentation data is arriving.
## Connection statuses[​](https://docs.flagsmith.com/experimentation/connect-a-warehouse#connection-statuses "Direct link to Connection statuses")
The current status is shown on the warehouse card in **Environment Settings › Warehouse**.
  * **Created** : the connection exists but no events have been received yet.
  * **Pending Connection** : waiting for the first event to arrive.
  * **Connected** : events have been received; you are ready to run experiments.
  * **Errored** : the card shows the reason. See Troubleshooting for [ClickHouse](https://docs.flagsmith.com/experimentation/connect-clickhouse#troubleshooting), [Databricks](https://docs.flagsmith.com/experimentation/connect-databricks#troubleshooting) or [PostgreSQL](https://docs.flagsmith.com/experimentation/connect-postgresql#troubleshooting); otherwise [contact support](https://docs.flagsmith.com/support/).


## Bring your own warehouse[​](https://docs.flagsmith.com/experimentation/connect-a-warehouse#bring-your-own-warehouse "Direct link to Bring your own warehouse")
To store experiment events in your own warehouse, and have Flagsmith compute results there, connect one of:
  * [ClickHouse](https://docs.flagsmith.com/experimentation/connect-clickhouse)
  * [Databricks](https://docs.flagsmith.com/experimentation/connect-databricks)
  * [PostgreSQL](https://docs.flagsmith.com/experimentation/connect-postgresql), or a PostgreSQL-compatible service


## Coming soon[​](https://docs.flagsmith.com/experimentation/connect-a-warehouse#coming-soon "Direct link to Coming soon")
Bring your own warehouse: connections for **Snowflake** and **BigQuery**.
[Previous Set Up with an Agent](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent)[Next ClickHouse](https://docs.flagsmith.com/experimentation/connect-clickhouse)
  * [Connect the Flagsmith warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse#connect-the-flagsmith-warehouse)
  * [Connection statuses](https://docs.flagsmith.com/experimentation/connect-a-warehouse#connection-statuses)
  * [Bring your own warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse#bring-your-own-warehouse)
  * [Coming soon](https://docs.flagsmith.com/experimentation/connect-a-warehouse#coming-soon)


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
