[Skip to main content](https://docs.flagsmith.com/experimentation#__docusaurus_skipToContent_fallback)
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
  * Experimentation (Beta)


On this page
# Experimentation
Beta
Experimentation is in beta.
Flagsmith Experimentation lets you run A/B tests end to end on the platform: serve variations of a feature with a [multivariate flag](https://docs.flagsmith.com/managing-flags/core-management), collect events from your application into a data warehouse (the managed Flagsmith warehouse, or your own), and read the results with a built-in Bayesian statistics engine.
Experiments are scoped to an [**environment**](https://docs.flagsmith.com/flagsmith-concepts/data-model#environments).
## Set up and run an experiment[​](https://docs.flagsmith.com/experimentation#set-up-and-run-an-experiment "Direct link to Set up and run an experiment")
tip
Using Claude Code or another coding agent? [One prompt](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent) creates the flag, metric and experiment, and instruments your application.
  1. **[Connect a warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse)** : enable the managed Flagsmith warehouse, or connect your own ClickHouse or Databricks. Self-hosted Flagsmith uses your own. Done once per environment.
  2. **[Create metrics](https://docs.flagsmith.com/experimentation/create-metrics)** : define the outcomes you measure, computed from the events your application sends.
  3. **[Create an experiment](https://docs.flagsmith.com/experimentation/create-an-experiment)** : pick a multivariate flag, decide how much traffic enters the test and how it is split, and choose a primary metric.
  4. **[Run the experiment](https://docs.flagsmith.com/experimentation/run-an-experiment)** : instrument your application to record exposures and conversion events with the Flagsmith SDKs.
  5. **[Analyse the results](https://docs.flagsmith.com/experimentation/analyse-an-experiment)** : read lift, credible intervals and win probability on the experiment's results page, then roll out the winner.


Prefer to see it end to end? Follow the [PayPal button example](https://docs.flagsmith.com/experimentation/example-paypal-button).
Unfamiliar with a term? See the [Statistics Glossary](https://docs.flagsmith.com/experimentation/statistics).
SDK availability
Event collection is available in the **JavaScript** , **React** , **Python** , **Java** , **Node.js** , **Go** and **Flutter** SDKs. Check [Run an Experiment](https://docs.flagsmith.com/experimentation/run-an-experiment) for minimum versions and instrumentation details.
## A/B testing without the Experimentation feature[​](https://docs.flagsmith.com/experimentation#ab-testing-without-the-experimentation-feature "Direct link to A/B testing without the Experimentation feature")
You can also run A/B tests with multivariate flags and your own analytics platform. See [A/B Testing with Integrations](https://docs.flagsmith.com/experimentation-ab-testing). The self-managed approach remains fully supported and is not going away.
[Previous A/B Testing with Integrations](https://docs.flagsmith.com/experimentation-ab-testing)[Next Set Up with an Agent](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent)
  * [Set up and run an experiment](https://docs.flagsmith.com/experimentation#set-up-and-run-an-experiment)
  * [A/B testing without the Experimentation feature](https://docs.flagsmith.com/experimentation#ab-testing-without-the-experimentation-feature)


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
