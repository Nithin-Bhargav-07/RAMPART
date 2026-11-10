# Source: https://docs.flagsmith.com/experimentation/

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


---

# Source: https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent

[Skip to main content](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent#__docusaurus_skipToContent_fallback)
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
  * Set Up with an Agent


On this page
# Set Up an Experiment with a Coding Agent
Beta
Experimentation is in beta.
Run the prompt below from your application's repository in [Claude Code](https://claude.com/claude-code), or any coding agent that can run shell commands and edit code. It takes you from an idea to a running A/B test:
  1. Asks what you want to test and what counts as success, and finds the matching places in your code.
  2. Checks that your stack can send events.
  3. Creates a [multivariate flag](https://docs.flagsmith.com/managing-flags/core-management) with a keyed variation, a [metric](https://docs.flagsmith.com/experimentation/create-metrics) and an [experiment](https://docs.flagsmith.com/experimentation/create-an-experiment).
  4. Shows you the planned code changes and, once you confirm, adds the SDK calls that [record exposures and conversion events](https://docs.flagsmith.com/experimentation/run-an-experiment) and starts the experiment.
  5. Optionally sends test traffic and refreshes the results, so you can see the experiment working within minutes.


No application to hand? The agent can build a small demo page or script instead.
## Prerequisites[​](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent#prerequisites "Direct link to Prerequisites")
  * A Flagsmith instance with a [connected warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse): either Flagsmith Cloud, or a local instance set up with the [local setup prompt](https://docs.flagsmith.com/getting-started/run-locally-with-a-coding-agent).
  * An application using an SDK that supports experimentation: JavaScript or React (`@flagsmith/flagsmith` 12.4.0+), Python (`flagsmith` 6.3.0+), Java (`com.flagsmith:flagsmith-java-client` 8.2.0+), Node.js (`@flagsmith/nodejs` 9.1.0+), Go (`flagsmith-go-client/v5` v5.3.0+) or Flutter (`flagsmith` 6.2.0+). See [Run an Experiment](https://docs.flagsmith.com/experimentation/run-an-experiment).
  * The [Flagsmith CLI](https://docs.flagsmith.com/integrating-with-flagsmith/CLI) v2 or later. The agent installs it if it's missing.
  * Claude Code or another coding agent.


## The prompt[​](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent#the-prompt "Direct link to The prompt")
Prompt: set up an experiment

```


Help me run an A/B test in this codebase with Flagsmith Experimentation. Work step by step and verify each step.  





If something fails, stop and show me the exact error; don't guess or work around it.  





  





1. Ask me these questions first and wait for my answers:  





   - What do you want to test? (For example, "the copy on the checkout button".) Find the component or file that  





     renders it.  





   - What counts as success? (For example, "a completed purchase".) Find where that happens in the code; the  





     conversion event goes there.  





   - Which Flagsmith are we using? Flagsmith Cloud, or a local instance (API and events URL http://localhost:8000)?  





     For a local instance, ask me for the path to the `flagsmith.env` file the local setup wrote; it holds the CLI  





     credentials.  





   If there is no app to change, offer to build a tiny demo instead (a single HTML page or a script) that simulates  





   users, so results show up within minutes.  





  





2. Check the stack. Read https://docs.flagsmith.com/experimentation/run-an-experiment and follow its tab for this  





   app's language from here on; it has the install, initialise, exposure and conversion code for each SDK. The SDKs  





   that can send events are JavaScript and React (`@flagsmith/flagsmith` 12.4.0+), Python (`flagsmith` 6.3.0+), Java  





   (`com.flagsmith:flagsmith-java-client` 8.2.0+), Node.js (`@flagsmith/nodejs` 9.1.0+; the older `flagsmith-nodejs`  





   package can't), Go (`flagsmith-go-client/v5` v5.3.0+) and Flutter (`flagsmith` 6.2.0+). If the app uses none of  





   them, tell me and stop. Find how the app identifies users: exposures and conversions are joined per identity, so  





   both must use the same identifier.  





  





3. Connect the Flagsmith CLI. If `flagsmith --version` doesn't report v2 or later, install it with  





   `curl -fsSL https://get.flagsmith.com | sh` or `brew install Flagsmith/tap/flagsmith`; use  





   `npm install -g @flagsmith/cli` only as a fallback. For Cloud, ask me to run `flagsmith login`; for a local  





   instance, run `source <path to flagsmith.env>`. Don't copy that file or its admin API key into this repository,  





   and never print the key. Ask me which project and environment to use (`flagsmith project list`,  





   `flagsmith environment list --project <project>`) and bind this repository to them with  





   `flagsmith init --project <project> --environment <environment key>`. Make the API calls below with  





   `flagsmith api <path>` (`--input -` reads a JSON body from stdin). Don't use the Flagsmith MCP server: it can't  





   start experiments. The environment must have a warehouse: if  





   `GET api/v1/environments/<environment key>/warehouse-connections/` returns none, send me to  





   https://docs.flagsmith.com/experimentation/connect-a-warehouse and stop.  





  





4. Create a multivariate flag: `flagsmith feature create <flag> --value control --enabled`, then add each variation  





   with `flagsmith feature variant add <flag> --value <value> --key <key> --weight 0`. Every variation needs a key:  





   one without a key records no exposures. `control` is reserved for the flag's own value, and `--variants` on  





   `feature create` can't set keys. Check with `flagsmith feature get <flag> --json`.  





  





5. Create the metric: `POST api/v1/environments/<environment key>/experiment-metrics/` with  





   {"name": "<name>", "aggregation": "occurrence", "direction": "up", "definition": {"version": 1, "event": "<event>"}}  





   The event name is case-sensitive and must match what the code sends.  





  





6. Create the experiment: `POST api/v1/environments/<environment key>/experiments/` with  





   {"feature": <flag id>, "name": "<name>", "hypothesis": "<hypothesis>",  





   "metrics": [{"metric": <metric id>, "expected_direction": "increase"}],  





   "experiment_rollout": {"enabled": true, "rollout_percentage": 100,  





   "feature_state_value": {"type": "string", "value": "control"},  





   "multivariate_feature_state_values": [{"multivariate_feature_option": <variation id>, "percentage_allocation": 50}]}}  





   Each variation gets its `percentage_allocation` and control gets the rest. Don't start it yet: starting locks the  





   flag and turns on the rollout.  





  





7. Plan the code changes and show them to me. Don't edit anything until I confirm. Then:  





   - Install or upgrade the SDK and initialise it with events enabled, using the environment key the app already  





     uses for flags. For a local instance, also set the page's two self-hosted options: the API URL  





     http://localhost:8000/api/v1/ and, in place of the event ingestion service URL, http://localhost:8000/api/  





     (the local instance receives events itself).  





   - Identify the user, then get the experiment flag (for example `getExperimentFlag`, or `useExperiment` in React)  





     where the user actually sees the variation, and render by its value.  





   - Track the conversion event where success happens.  





   - Send buffered events before the app exits, as the page shows for this SDK.  





   Keep keys out of source control, following how the app already handles configuration. Once the changes are in,  





   start the experiment with `POST api/v1/environments/<environment key>/experiments/<id>/start/` and check its  





   status is `running`.  





  





8. Offer to send test traffic with a short script that simulates a few hundred users, each with its own identifier:  





   get the experiment flag for each one and track the event for some of them. The SDKs send events in batches, so  





   send what is left before the script exits: JavaScript `await flushEvents()`, Python  





   `EventProcessorConfig(max_buffer_items=1)`, Node.js `await close()`, Java `close()`, Go `FlushEvents(ctx)`,  





   Flutter `await flushEvents()`. About a minute later, call  





   `POST api/v1/environments/<environment key>/experiments/<id>/results/refresh/` (allowed once every 5 minutes) and  





   read `GET .../experiments/<id>/results/`. Finish with a link to the experiment:  





   <dashboard>/project/<project id>/environment/<environment key>/experiments/<id>, where the dashboard is  





   https://app.flagsmith.com on Cloud or http://localhost:8000 locally.  



```

## After it runs[​](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent#after-it-runs "Direct link to After it runs")
Open the experiment in the dashboard to watch exposures arrive and read the results; see [Analyse an Experiment](https://docs.flagsmith.com/experimentation/analyse-an-experiment). The flag is locked while the experiment runs.
If the agent stops on an error, the most common causes are:
  * **No exposures recorded** : a variation has no key, the user isn't identified before the experiment flag is requested, or the process exited before buffered events were sent.
  * **Conversions not counted** : the event name doesn't exactly match the metric's event, or the event was sent with a different identifier from the exposure.
  * **Events not arriving on a local instance** : the SDK is still sending to Flagsmith Cloud. Set the SDK's events URL to `http://localhost:8000/api/`.


See [Troubleshooting](https://docs.flagsmith.com/experimentation/run-an-experiment#troubleshooting) for more checks.
[Previous Experimentation](https://docs.flagsmith.com/experimentation/)[Next Connect a Warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse/)
  * [Prerequisites](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent#prerequisites)
  * [The prompt](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent#the-prompt)
  * [After it runs](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent#after-it-runs)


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


---

# Source: https://docs.flagsmith.com/experimentation/connect-a-warehouse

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


---

# Source: https://docs.flagsmith.com/experimentation/self-hosting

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


---

# Source: https://docs.flagsmith.com/experimentation/create-metrics

[Skip to main content](https://docs.flagsmith.com/experimentation/create-metrics#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search`⌘``K`
  * [Getting Started](https://docs.flagsmith.com/experimentation/create-metrics)
  * [Flagsmith Concepts](https://docs.flagsmith.com/experimentation/create-metrics)
  * [Managing Flags](https://docs.flagsmith.com/experimentation/create-metrics)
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
  * [Best Practices](https://docs.flagsmith.com/experimentation/create-metrics)
  * [Performance](https://docs.flagsmith.com/experimentation/create-metrics)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/experimentation/create-metrics)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/experimentation/create-metrics)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/experimentation/create-metrics)


  * [](https://docs.flagsmith.com/)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * Create Metrics


On this page
# Create Metrics
Beta
Experimentation is in beta.
A metric defines an outcome you measure, computed from the events your application sends to the warehouse. Metrics are defined per environment and can be reused across experiments.
To create one, go to the **Metrics** page and click **Create Metric**. Alternatively, you can create a metric from inside the experiment wizard's Measurement step.
![The Create Metric form with name, description, aggregation type, direction and event name fields](https://docs.flagsmith.com/assets/images/create-metric-form-94cd59450f7069d16e86521e3085caf7.png)
## Fields[​](https://docs.flagsmith.com/experimentation/create-metrics#fields "Direct link to Fields")
**Name** and an optional description, e.g. "Signup Completion Rate".
**What do you want to measure?** sets how the metric aggregates events, per identity:  
| Aggregation  | What it measures  | Example  |  
| --- | --- | --- |  
| **Occurrence**  | Whether an event is seen at least once  | Signup completion  |  
| **Count**  | Number of times an event occurred  | Number of purchases  |  
| **Sum**  | Total of a numeric value across events  | Total revenue  |  
| **Mean**  | Average of a numeric value across events  | Average order value  |  
note
Events are delivered at least once, so a retried delivery can occasionally store an event twice. This can slightly inflate **Count** , **Sum** and **Mean** metrics. **Occurrence** metrics and exposures are not affected.
important
Sum and Mean aggregate the numeric `value` sent with each event, so your application must include it:

```


flagsmith.trackEvent('purchase', { value: 99.5 });  



```

**Direction** sets whether higher is better, lower is better, or the metric is informational only. This is the metric's inherent polarity; it pre-fills the **expected direction** you choose when attaching the metric to an experiment.
**Event name** is the event this metric aggregates, e.g. `checkout_completed`. It must exactly match the event name your application sends (see [Run an Experiment](https://docs.flagsmith.com/experimentation/run-an-experiment)).
A metric attached to an active experiment cannot be deleted.
[Previous Self-Hosting and Open Source](https://docs.flagsmith.com/experimentation/self-hosting)[Next Create an Experiment](https://docs.flagsmith.com/experimentation/create-an-experiment)
  * [Fields](https://docs.flagsmith.com/experimentation/create-metrics#fields)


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


---

# Source: https://docs.flagsmith.com/experimentation/create-an-experiment

[Skip to main content](https://docs.flagsmith.com/experimentation/create-an-experiment#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search`⌘``K`
  * [Getting Started](https://docs.flagsmith.com/experimentation/create-an-experiment)
  * [Flagsmith Concepts](https://docs.flagsmith.com/experimentation/create-an-experiment)
  * [Managing Flags](https://docs.flagsmith.com/experimentation/create-an-experiment)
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
  * [Best Practices](https://docs.flagsmith.com/experimentation/create-an-experiment)
  * [Performance](https://docs.flagsmith.com/experimentation/create-an-experiment)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/experimentation/create-an-experiment)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/experimentation/create-an-experiment)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/experimentation/create-an-experiment)


  * [](https://docs.flagsmith.com/)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * Create an Experiment


On this page
# Create an Experiment
Beta
Experimentation is in beta.
An experiment serves the variations of a [multivariate flag](https://docs.flagsmith.com/managing-flags/core-management) to a share of your users and measures the impact on a metric.
## 0. Pre-requisites[​](https://docs.flagsmith.com/experimentation/create-an-experiment#0-pre-requisites "Direct link to 0. Pre-requisites")
  * A [connected warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse).
  * A [**multivariate flag**](https://docs.flagsmith.com/managing-flags/core-management) with a variation for each treatment you want to test. The flag's current value acts as the **control**. A flag can only be in one active experiment at a time.
  * A [metric](https://docs.flagsmith.com/experimentation/create-metrics). You can also create one from inside the wizard.


On the **Experiments** page, click **Create Experiment**. The wizard has four steps.
## 1. Setup[​](https://docs.flagsmith.com/experimentation/create-an-experiment#1-setup "Direct link to 1. Setup")
Give the experiment a name and a hypothesis, and select the flag to experiment on. A good hypothesis names the change, the metric, the expected magnitude and the timeframe. For example: _"Redesigning the checkout button with a clearer CTA will increase conversion rates by at least 15% within 30 days."_
![The Setup step: experiment name, hypothesis and feature flag](https://docs.flagsmith.com/assets/images/create-experiment-setup-63ebb3f71b3824ae3cce814a8ee77907.png)
## 2. Rollout configuration[​](https://docs.flagsmith.com/experimentation/create-an-experiment#2-rollout-configuration "Direct link to 2. Rollout configuration")
Two settings control who sees what:
  * **Rollout** : the percentage of identities that enter the experiment at all. Identities outside the rollout keep the flag's normal behaviour and are not counted in the results.
  * **Variation split** : how identities _inside_ the rollout are distributed across control and the variations. Weights must sum to 100, and control takes whatever the variations don't. Use **Split evenly** for an equal distribution.


For example, with a rollout of 20% and a 50/50 split, 10% of your identities see the control, 10% see the variation, and the remaining 80% are untouched.
Bucketing is deterministic on the identity key, so the same identity always lands in the same variation.
![The Rollout configuration step: rollout percentage, variation split and distribution bar](https://docs.flagsmith.com/assets/images/create-experiment-rollout-d987317cf82573fa633476d6348ad1bd.png)
## 3. Measurement[​](https://docs.flagsmith.com/experimentation/create-an-experiment#3-measurement "Direct link to 3. Measurement")
Select the **primary metric** (the metric the experiment is judged on) and set the **expected direction** : increase, decrease, should not increase, or should not decrease. If the metric doesn't exist yet, click **Create Metric**.
## 4. Review & Launch[​](https://docs.flagsmith.com/experimentation/create-an-experiment#4-review--launch "Direct link to 4. Review & Launch")
Review the configuration and click **Create Experiment**. The experiment starts immediately.
caution
While an experiment is running, its flag configuration and variations are locked. The rollout percentage can still be edited from the experiment page.
A running experiment can be **ended** at any time. Once ended, the results are frozen as final and the experiment cannot be restarted — you would need to create a new one.
[Previous Create Metrics](https://docs.flagsmith.com/experimentation/create-metrics)[Next Run an Experiment](https://docs.flagsmith.com/experimentation/run-an-experiment)
  * [0. Pre-requisites](https://docs.flagsmith.com/experimentation/create-an-experiment#0-pre-requisites)
  * [1. Setup](https://docs.flagsmith.com/experimentation/create-an-experiment#1-setup)
  * [2. Rollout configuration](https://docs.flagsmith.com/experimentation/create-an-experiment#2-rollout-configuration)
  * [3. Measurement](https://docs.flagsmith.com/experimentation/create-an-experiment#3-measurement)
  * [4. Review & Launch](https://docs.flagsmith.com/experimentation/create-an-experiment#4-review--launch)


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


---

# Source: https://docs.flagsmith.com/experimentation/run-an-experiment

[Skip to main content](https://docs.flagsmith.com/experimentation/run-an-experiment#__docusaurus_skipToContent_fallback)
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
  * Run an Experiment


On this page
# Run an Experiment
Beta
Experimentation is in beta.
Once an experiment is running, Flagsmith serves the variations automatically through the flag. Your application has two jobs:
  1. **Record exposures** : tell Flagsmith when an identity actually experienced a variation.
  2. **Record conversion events** : send the events your metrics aggregate.


## Instrument your application[​](https://docs.flagsmith.com/experimentation/run-an-experiment#instrument-your-application "Direct link to Instrument your application")
Remote evaluation only
Experiments currently work with remote evaluation only. Support for local evaluation is in progress.
Users must be [identified](https://docs.flagsmith.com/flagsmith-concepts/identities). Exposures and conversion events are joined per identity, so use the same identifier for flags and events.
### SDK overview[​](https://docs.flagsmith.com/experimentation/run-an-experiment#sdk-overview "Direct link to SDK overview")
  * JavaScript
  * React
  * Python
  * Java
  * Node.js
  * Go
  * Flutter


  * Experimentation support: **`@flagsmith/flagsmith`12.4.0+** , for browser apps and server-side rendering
  * Source code: <https://github.com/Flagsmith/flagsmith-js-client>


  * Experimentation support: **`@flagsmith/flagsmith`12.4.0+**
  * Source code: <https://github.com/Flagsmith/flagsmith-js-client>


  * Experimentation support: **`flagsmith`6.3.0+**
  * Source code: <https://github.com/Flagsmith/flagsmith-python-client>


  * Experimentation support: **`flagsmith-java-client`8.2.0+**
  * Source code: <https://github.com/Flagsmith/flagsmith-java-client>


  * Experimentation support: **`@flagsmith/nodejs`9.1.0+**. The package was called `flagsmith-nodejs` before 9.0.0.
  * Source code: <https://github.com/Flagsmith/flagsmith-nodejs-client>


  * Experimentation support: **`flagsmith-go-client/v5`5.3.0+**
  * Source code: <https://github.com/Flagsmith/flagsmith-go-client>


  * Experimentation support: **`flagsmith`6.2.0+**
  * Source code: <https://github.com/Flagsmith/flagsmith-flutter-client>


### Install or upgrade[​](https://docs.flagsmith.com/experimentation/run-an-experiment#install-or-upgrade "Direct link to Install or upgrade")
  * JavaScript
  * React
  * Python
  * Java
  * Node.js
  * Go
  * Flutter



```


npm install @flagsmith/flagsmith@^12.4.0  



```


```


npm install @flagsmith/flagsmith@^12.4.0  



```


```


pip install "flagsmith>=6.3.0"  



```


```


<dependency>  





    <groupId>com.flagsmith</groupId>  





    <artifactId>flagsmith-java-client</artifactId>  





    <version>8.2.0</version>  





</dependency>  



```


```


npm install @flagsmith/nodejs@^9.1.0  



```


```


go get github.com/Flagsmith/flagsmith-go-client/v5@v5.3.0  



```


```


flutter pub add flagsmith:^6.2.0  



```

### Initialise[​](https://docs.flagsmith.com/experimentation/run-an-experiment#initialise "Direct link to Initialise")
Enable events when you create the client, with the environment key you already use for flags. Events accept the client-side key and server-side keys.
When self-hosting, also point the SDK at your Flagsmith API and your event ingestion service, as in the commented lines below. Otherwise the SDK sends events to Flagsmith Cloud. If you use the Flagsmith database, set the events URL to your Flagsmith API URL ending in `/api/` instead. See [Self-Hosting and Open Source](https://docs.flagsmith.com/experimentation/self-hosting).
The SDKs buffer events and send them in batches, by default every 10 seconds. Send what is left before your application exits, as shown in each tab.
  * JavaScript
  * React
  * Python
  * Java
  * Node.js
  * Go
  * Flutter



```


import flagsmith from '@flagsmith/flagsmith';  





  





await flagsmith.init({  





    environmentID: 'YOUR_CLIENT_SIDE_ENVIRONMENT_KEY',  





    enableEvents: true,  





    // Self-hosted only:  





    // api: 'https://flagsmith.example.com/api/v1/',  





    // eventProcessorConfig: { eventsApiUrl: 'https://events.flagsmith.example.com/' },  





});  





await flagsmith.identify('user_42');  





  





// Before a server-side render responds, or before the page unloads  





await flagsmith.flushEvents();  



```

`eventProcessorConfig` requires `enableEvents: true`; `init` throws without it.

```


import flagsmith from '@flagsmith/flagsmith';  





import { FlagsmithProvider } from '@flagsmith/flagsmith/react';  





  





export function App({ children }) {  





    return (  





        <FlagsmithProvider  





            flagsmith={flagsmith}  





            options={{  





                environmentID: 'YOUR_CLIENT_SIDE_ENVIRONMENT_KEY',  





                identity: 'user_42',  





                enableEvents: true,  





                // Self-hosted only:  





                // api: 'https://flagsmith.example.com/api/v1/',  





                // eventProcessorConfig: { eventsApiUrl: 'https://events.flagsmith.example.com/' },  





            }}  





        >  





            {children}  





        </FlagsmithProvider>  





    );  





}  



```


```


from flagsmith import EventProcessorConfig, Flagsmith  





  





flagsmith = Flagsmith(  





    environment_key="YOUR_ENVIRONMENT_KEY",  





    enable_events=True,  





    # Self-hosted only:  





    # api_url="https://flagsmith.example.com/api/v1/",  





    # event_processor_config=EventProcessorConfig(  





    #     events_api_url="https://events.flagsmith.example.com/",  





    # ),  





)  



```

Events still buffered when the interpreter exits are dropped. In short-lived scripts and jobs, pass `max_buffer_items=1` to `EventProcessorConfig` so each event is sent as it is tracked.

```


import com.flagsmith.FlagsmithClient;  





import com.flagsmith.config.FlagsmithConfig;  





  





FlagsmithClient flagsmith = FlagsmithClient.newBuilder()  





    .setApiKey("YOUR_ENVIRONMENT_KEY")  





    .withConfiguration(FlagsmithConfig.newBuilder()  





        .withEnableEvents(true)  





        // Self-hosted only:  





        // .baseUri("https://flagsmith.example.com/api/v1/")  





        // .eventsUri("https://events.flagsmith.example.com/")  





        .build())  





    .build();  





  





// Before your application exits  





flagsmith.close();  



```


```


import { Flagsmith } from '@flagsmith/nodejs';  





  





const flagsmith = new Flagsmith({  





    environmentKey: 'YOUR_ENVIRONMENT_KEY',  





    enableEvents: true,  





    // Self-hosted only:  





    // apiUrl: 'https://flagsmith.example.com/api/v1/',  





    // eventProcessorConfig: { eventsApiUrl: 'https://events.flagsmith.example.com/' },  





});  





  





// Before your application exits  





await flagsmith.close();  



```


```


import (  





    "context"  





    "log"  





    "time"  





  





    flagsmith "github.com/Flagsmith/flagsmith-go-client/v5"  





)  





  





eventsCtx, stopEvents := context.WithCancel(context.Background())  





  





client := flagsmith.NewClient("YOUR_ENVIRONMENT_KEY",  





    flagsmith.WithEvents(eventsCtx),  





    // Self-hosted only:  





    // flagsmith.WithBaseURL("https://flagsmith.example.com/api/v1/"),  





    // flagsmith.WithEventsBaseURL("https://events.flagsmith.example.com/"),  





)  





  





// Before your application exits  





flushCtx, cancel := context.WithTimeout(context.Background(), 5*time.Second)  





defer cancel()  





if err := client.FlushEvents(flushCtx); err != nil {  





    log.Print(err)  





}  





stopEvents()  



```


```


import 'package:flagsmith/flagsmith.dart';  





  





final flagsmith = await FlagsmithClient.init(  





  apiKey: 'YOUR_CLIENT_SIDE_ENVIRONMENT_KEY',  





  config: const FlagsmithConfig(  





    enableEvents: true,  





    // Self-hosted only:  





    // baseURI: 'https://flagsmith.example.com/api/v1/',  





    // eventsURI: 'https://events.flagsmith.example.com/',  





  ),  





);  





  





// Before the app closes, for example when it moves to the background  





await flagsmith.flushEvents();  



```

### Record exposures[​](https://docs.flagsmith.com/experimentation/run-an-experiment#record-exposures "Direct link to Record exposures")
An exposure is the moment an identity is served a variation; it is what enrols them in the results. Getting the experiment flag evaluates it and records the exposure in one call.
  * JavaScript
  * React
  * Python
  * Java
  * Node.js
  * Go
  * Flutter



```


import flagsmith from '@flagsmith/flagsmith'; // the client from Initialise  





  





const flag = flagsmith.getExperimentFlag('checkout_button');  





// ...render based on flag.value  



```


```


import { useExperiment, useFlagsmith } from '@flagsmith/flagsmith/react';  





  





function CheckoutButton() {  





    const flagsmith = useFlagsmith();  





    const flag = useExperiment('checkout_button'); // null until flags load  





  





    return (  





        <button onClick={() => flagsmith.trackEvent('purchase', { value: 99.5 })}>  





            {flag?.value === 'buy_now' ? 'Buy now' : 'Checkout'}  





        </button>  





    );  





}  



```


```


# flagsmith: the client from Initialise  





flag = flagsmith.get_experiment_flag("checkout_button", identifier="user_42")  



```


```


import com.flagsmith.models.BaseFlag;  





  





// flagsmith: the client from Initialise  





BaseFlag flag = flagsmith.getExperimentFlag("checkout_button", "user_42");  



```


```


// flagsmith: the client from Initialise  





const flag = await flagsmith.getExperimentFlag('checkout_button', 'user_42');  



```


```


// client: the client from Initialise, with the same imports  





ctx := context.Background()  





ec := flagsmith.NewEvaluationContext("user_42", nil)  





  





flag, err := client.GetExperimentFlag(ctx, "checkout_button", ec)  





if err != nil {  





    log.Print(err)  





}  





// ...render based on flag.Value  



```


```


import 'package:flagsmith/flagsmith.dart';  





  





// flagsmith: the client from Initialise  





final user = Identity(identifier: 'user_42');  





final flag = await flagsmith.getExperimentFlag('checkout_button', user: user);  



```

The experiment flag call records the exposure as soon as it evaluates the flag, so use it where the user actually experiences the change. If you evaluate in one place and display in another, don't use it. Evaluate with the SDK's normal flag call instead, which records nothing, then record the exposure yourself at the point of display. Only record it for identities enrolled in the experiment:
  * JavaScript
  * React
  * Python
  * Java
  * Node.js
  * Go
  * Flutter



```


import flagsmith from '@flagsmith/flagsmith'; // the client from Initialise  





  





// Evaluate without recording an exposure  





const flag = flagsmith.getAllFlags().checkout_button;  





  





// ...later, at the point of display  





if (flag?.experiment?.inExperiment) {  





    flagsmith.trackExposureEvent('checkout_button', { value: flag.variant });  





}  



```

`useExperiment` records the exposure when the component renders. To record it elsewhere, read the flag with `useFlags` and call `trackExposureEvent` from `useFlagsmith()`, as in the JavaScript tab.

```


# flagsmith: the client from Initialise  





# Evaluate without recording an exposure  





flag = flagsmith.get_identity_flags("user_42").get_flag("checkout_button")  





  





# ...later, at the point of display  





if flag.experiment and flag.experiment.in_experiment:  





    flagsmith.track_exposure_event("checkout_button", identifier="user_42", value=flag.variant)  



```


```


import com.flagsmith.models.Flag;  





  





// flagsmith: the client from Initialise  





// Evaluate without recording an exposure  





Flag flag = (Flag) flagsmith.getIdentityFlags("user_42").getFlag("checkout_button");  





  





// ...later, at the point of display  





if (flag.getExperiment() != null && flag.getExperiment().getInExperiment()) {  





    flagsmith.trackExposureEvent("checkout_button", "user_42", flag.getVariant());  





}  



```


```


// flagsmith: the client from Initialise  





// Evaluate without recording an exposure  





const flag = (await flagsmith.getIdentityFlags('user_42')).getFlag('checkout_button');  





  





// ...later, at the point of display  





if (flag.experiment?.inExperiment) {  





    flagsmith.trackExposureEvent('checkout_button', { identifier: 'user_42', value: flag.variant });  





}  



```


```


// client: the client from Initialise, with the same imports  





ctx := context.Background()  





ec := flagsmith.NewEvaluationContext("user_42", nil)  





  





// Evaluate without recording an exposure  





flags, err := client.GetFlags(ctx, &ec)  





if err != nil {  





    log.Print(err)  





}  





flag, err := flags.GetFlag("checkout_button")  





  





// ...later, at the point of display  





if flag.Experiment != nil && flag.Experiment.InExperiment {  





    err = client.TrackExposureEvent("checkout_button", "user_42", flag.Variant, nil)  





}  



```


```


import 'package:flagsmith/flagsmith.dart';  





  





// flagsmith: the client from Initialise  





final user = Identity(identifier: 'user_42');  





  





// Evaluate without recording an exposure  





final flags = await flagsmith.getFeatureFlags(user: user);  





final flag = flags.firstWhere((f) => f.feature.name == 'checkout_button');  





  





// ...later, at the point of display  





if (flag.experiment?.inExperiment ?? false) {  





  flagsmith.trackExposureEvent('checkout_button', user: user, value: flag.variant);  





}  



```

Exposures are deduplicated per identity: each identity is counted once, in the variation it saw first, so recording an exposure more than once is safe.
### Track conversions[​](https://docs.flagsmith.com/experimentation/run-an-experiment#track-conversions "Direct link to Track conversions")
Send a named event, optionally with a numeric value, traits and metadata. The name must match your metric's event name.
  * JavaScript
  * React
  * Python
  * Java
  * Node.js
  * Go
  * Flutter



```


import flagsmith from '@flagsmith/flagsmith'; // the client from Initialise  





  





flagsmith.trackEvent('purchase', { value: 99.5 });  



```


```


import { useFlagsmith } from '@flagsmith/flagsmith/react';  





  





function BuyButton() {  





    const flagsmith = useFlagsmith();  





    return <button onClick={() => flagsmith.trackEvent('purchase', { value: 99.5 })}>Buy</button>;  





}  



```


```


# flagsmith: the client from Initialise  





flagsmith.track_event("purchase", identifier="user_42", value=99.5)  



```


```


// flagsmith: the client from Initialise  





flagsmith.trackEvent("purchase", "user_42", 99.5, null, null);  



```


```


// flagsmith: the client from Initialise  





flagsmith.trackEvent('purchase', { identifier: 'user_42', value: 99.5 });  



```


```


// client: the client from Initialise, with the same imports  





err := client.TrackEvent("purchase", &flagsmith.EventOptions{Identifier: "user_42", Value: 99.5})  





if err != nil {  





    log.Print(err)  





}  



```


```


import 'package:flagsmith/flagsmith.dart';  





  





// flagsmith: the client from Initialise  





final user = Identity(identifier: 'user_42');  





flagsmith.trackEvent('purchase', user: user, value: 99.5);  



```

The event name is **case-sensitive** and must exactly match the metric's configured event name. Unmatched events are silently ignored. Conversions are attributed post-exposure: an identity's events only count after its first exposure.
### Troubleshooting[​](https://docs.flagsmith.com/experimentation/run-an-experiment#troubleshooting "Direct link to Troubleshooting")
The SDKs skip events silently rather than throw. If the **Exposures** panel stays empty, check that:
  * The environment has a [connected warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse). The event ingestion service rejects events for environments without one.
  * The user is identified. Exposures without an identity are skipped.
  * Every variation of the flag has a label. Exposures are attributed by label, so a variation without one, for example one created through the API without a `key`, is not counted.
  * The identity is inside the experiment's rollout. Identities outside it are not enrolled and record no exposure.
  * Buffered events were sent before your application exited. See [Initialise](https://docs.flagsmith.com/experimentation/run-an-experiment#initialise).
  * Event names match your metrics exactly, including case.
  * Event timestamps are within the accepted window. Events older than 10 days or more than 24 hours in the future are rejected, and a batch over 2 MiB is rejected whole.


To see why an event was skipped, turn on your SDK's debug logging.
## While it runs[​](https://docs.flagsmith.com/experimentation/run-an-experiment#while-it-runs "Direct link to While it runs")
  * The flag is locked while the experiment is running.
  * Monitor enrolment on the experiment page's **Exposures** panel to confirm data is arriving.
  * You can edit the rollout from the experiment page, but changing it mid-experiment can affect the statistical validity of your results.


[Previous Create an Experiment](https://docs.flagsmith.com/experimentation/create-an-experiment)[Next Analyse an Experiment](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
  * [Instrument your application](https://docs.flagsmith.com/experimentation/run-an-experiment#instrument-your-application)
    * [SDK overview](https://docs.flagsmith.com/experimentation/run-an-experiment#sdk-overview)
    * [Install or upgrade](https://docs.flagsmith.com/experimentation/run-an-experiment#install-or-upgrade)
    * [Initialise](https://docs.flagsmith.com/experimentation/run-an-experiment#initialise)
    * [Record exposures](https://docs.flagsmith.com/experimentation/run-an-experiment#record-exposures)
    * [Track conversions](https://docs.flagsmith.com/experimentation/run-an-experiment#track-conversions)
    * [Troubleshooting](https://docs.flagsmith.com/experimentation/run-an-experiment#troubleshooting)
  * [While it runs](https://docs.flagsmith.com/experimentation/run-an-experiment#while-it-runs)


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


---

# Source: https://docs.flagsmith.com/experimentation/analyse-an-experiment

[Skip to main content](https://docs.flagsmith.com/experimentation/analyse-an-experiment#__docusaurus_skipToContent_fallback)
If you like Flagsmith, give us a star 🌟 on [GitHub](https://github.com/Flagsmith/flagsmith) and follow us ❤️ on [X](https://x.com/getflagsmith)
[![Flagsmith Logo](https://docs.flagsmith.com/img/logo.svg) **Flagsmith**](https://docs.flagsmith.com/)[Docs](https://docs.flagsmith.com/getting-started/feature-flags)[SDK API Specification](https://docs.flagsmith.com/sdk-api/)[Flagsmith.com](https://flagsmith.com)[GitHub](https://github.com/flagsmith/flagsmith)[Discord](https://discord.gg/hFhxNtXzgm)
Search`⌘``K`
  * [Getting Started](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
  * [Flagsmith Concepts](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
  * [Managing Flags](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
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
  * [Best Practices](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
  * [Performance](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
  * [Integrating with Flagsmith](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
  * [Third-Party Integrations](https://docs.flagsmith.com/third-party-integrations/)
  * [Deployment and Self-hosting](https://docs.flagsmith.com/deployment-self-hosting/)
  * [Project & Community](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
  * [Help and Support](https://docs.flagsmith.com/support/)
  * [sdk-api](https://docs.flagsmith.com/experimentation/analyse-an-experiment)


  * [](https://docs.flagsmith.com/)
  * [Experimentation (Beta)](https://docs.flagsmith.com/experimentation/)
  * Analyse an Experiment


On this page
# Analyse an Experiment
Beta
Experimentation is in beta.
The experiment's detail page shows who entered the experiment, how each variation performed, and whether you can trust the numbers.
## Results[​](https://docs.flagsmith.com/experimentation/analyse-an-experiment#results "Direct link to Results")
Results are computed on demand: click **Refresh results** (at most once every 5 minutes). The **As of** timestamp shows how fresh the figures are.
The summary scorecards show **Users enrolled** , the current **Winning variation** , its **Chance to be best** and its **Lift vs control**. See the [Statistics Glossary](https://docs.flagsmith.com/experimentation/statistics) for what each term means.
When a variation reaches a 95% chance of beating control, a recommendation banner suggests rolling it out.
![An experiment page with a winner recommendation banner](https://docs.flagsmith.com/assets/images/experiment-results-overview-b39d4d135ebf684b618f699471022fe7.png)
The analysis table breaks each variation down against control:
  * **Exposures** : identities that entered on this variation.
  * The metric value (rate, count, sum or mean, depending on the metric).
  * **Delta** : how much better or worse the variation did than control, as a percentage.
  * **Credible Interval (95%)** : the range the true delta sits in with 95% certainty. If it crosses zero, the result is inconclusive.
  * **Win Probability** : the chance the variation beats control.


![Results scorecards and the analysis table with credible intervals](https://docs.flagsmith.com/assets/images/experiment-results-analysis-ff3f92865c0c3d15a8f843f27c64c7d9.png)
While a variation has fewer than 50 identities (or fewer than 5 conversions, for occurrence metrics), it shows **Collecting data**. Keep the experiment running.
Sample ratio mismatch
If a **sample ratio mismatch** warning appears, traffic didn't split the way you configured. Don't act on the results.
## Exposures[​](https://docs.flagsmith.com/experimentation/analyse-an-experiment#exposures "Direct link to Exposures")
The **Exposures** panel charts enrolment over time, per variation, with each variation's share of the total.
Identities that were served more than one variation are quarantined and shown as excluded. A small number is normal; a growing one means users are slipping between variations.
## Ending the experiment[​](https://docs.flagsmith.com/experimentation/analyse-an-experiment#ending-the-experiment "Direct link to Ending the experiment")
When you have a conclusive result, click **End Experiment**. Results are frozen as final and the flag is unlocked.
To roll out the winner, update the flag so every user gets the winning variation. Once it's permanent, clean up the flag and remove the losing variations.
[Previous Run an Experiment](https://docs.flagsmith.com/experimentation/run-an-experiment)[Next Statistics Glossary](https://docs.flagsmith.com/experimentation/statistics)
  * [Results](https://docs.flagsmith.com/experimentation/analyse-an-experiment#results)
  * [Exposures](https://docs.flagsmith.com/experimentation/analyse-an-experiment#exposures)
  * [Ending the experiment](https://docs.flagsmith.com/experimentation/analyse-an-experiment#ending-the-experiment)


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


---

# Source: https://docs.flagsmith.com/experimentation/statistics

[Skip to main content](https://docs.flagsmith.com/experimentation/statistics#__docusaurus_skipToContent_fallback)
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
  * Statistics Glossary


On this page
# Statistics Glossary
Beta
Experimentation is in beta.
Flagsmith's statistics engine answers three questions about an experiment: **Am I winning?** (is the variant better than control), **by how much?** (the lift), and **can I trust it?** (is the difference real, and was traffic split fairly). This page explains the terms you'll see, in plain language — no statistics background needed.
## Terms you'll see[​](https://docs.flagsmith.com/experimentation/statistics#terms-youll-see "Direct link to Terms you'll see")
**Experiment** — A controlled comparison: show different versions of a feature to different people, measure which performs better.
**Variant** — One version being compared. Each person sees exactly one.
**Control** — The "leave things as they are" variant — your current experience, the baseline everything is measured against (its key is the reserved value `control`).
**Treatment** — Any variant that isn't the control — the change you're testing.
**Identity** — One user, device, or account — the individual whose behaviour you measure.
**Exposure** — The moment an identity is shown a variant. The exposure count is how many people entered the experiment.
**Conversion rate** — The percentage of people who did the thing you care about (4.21% ≈ 4 in 100).
**Metric** — What you measure to judge success — checkout rate, revenue, page views.
**Goal metric** — A metric you want to improve (the reason you're running the experiment).
**Guardrail metric** — A metric you want to keep an eye on so the change doesn't make it worse.
**Lift** — How much better or worse a variant did than control, as a percentage. "+11%" means 11% better.
**Credible interval** — Our confidence range — the band we're 95% sure the true lift falls inside. Narrow = precise; wide = needs more data.
**Chance to beat control (chance to win)** — The probability a variant is genuinely better than control. "97%" reads exactly as it sounds.
**Winning / losing / inconclusive** — The verdict. **Winning** = over 95% chance to win. **Losing** = under 5%. **Inconclusive** = can't tell yet, keep collecting.
**Sample ratio mismatch (SRM)** — A health check that flags when traffic wasn't split the way you set it up. A broken split means the results can't be trusted.
**Quarantined / excluded identity** — Someone recorded in more than one variant. Set aside so they don't distort the counts, and shown as a separate total.
**Collecting data** — Not enough data yet to report a result, so numbers are withheld rather than shown when they'd be meaningless.
**Last computed (as-of)** — Results are computed periodically, not on every page load. This timestamp tells you how fresh the figures are.
## Exposures[​](https://docs.flagsmith.com/experimentation/statistics#exposures "Direct link to Exposures")
An identity is counted **once** , in the variant it saw **first**. Because exposures are deduplicated by identity and keep only the earliest timestamp, duplicate event delivery can't inflate your counts, and each identity lands in the time bucket of its first exposure.
If an identity is recorded against **more than one** variant (a "flicker", or bucketing that changed mid-flight), it's **quarantined** — excluded from every variant's count and surfaced as a single excluded-identities figure. A small number is normal; a growing one means users are slipping between variants.
The panel shows a headline total, a cumulative chart (one line per variant), a variant table (key, **Control** badge, identities, share %), the excluded note, and a "last computed" time.
## Experiment results[​](https://docs.flagsmith.com/experimentation/statistics#experiment-results "Direct link to Experiment results")
For each metric, the scorecard reports how each variant did against control, using a **Bayesian** engine. Three numbers per variant:
**Lift** — relative change vs control. Control at 4.21%, variant at 4.68% → `(4.68 − 4.21) / 4.21 ≈ +11%`.
**95% credible interval** — the range we're 95% sure the true lift sits in, drawn as a bar centred on zero:
  * **Clear of zero** (e.g. +2% to +20%) → confident the variant is genuinely better (or, on the negative side, worse).
  * **Crosses zero** (e.g. −3% to +14%) → inconclusive; the effect could be anything. Collect more data.


**Chance to beat control** — the same belief as one number, e.g. _97%_. Over **95%** → **winning** ; under **5%** → **losing** ; in between → **inconclusive**.
Why Bayesian?
"97% chance to beat control" means what it sounds like — unlike a p-value, which is routinely misread. It's also safe to check whenever you like: peeking doesn't inflate your error rate the way repeated p-value checks do.
## Sample ratio mismatch (SRM)[​](https://docs.flagsmith.com/experimentation/statistics#sample-ratio-mismatch-srm "Direct link to Sample ratio mismatch \(SRM\)")
Before trusting a result, you need traffic to have split the way you configured. If you set 50/50 but see 9,120 in control and 6,400 in the variant, something is broken — and if assignment is broken, every other number is suspect, because the groups aren't comparable.
Flagsmith compares the observed split against the configured one and raises a warning when the imbalance is a one-in-a-thousand event or rarer (it only checks once there are at least 100 identities). When it fires, **don't act on the results** — investigate one-variant crashes, redirects that bypass bucketing, flicker, or dropped events first.
## Collecting data[​](https://docs.flagsmith.com/experimentation/statistics#collecting-data "Direct link to Collecting data")
Statistics on a handful of people are meaningless, so a metric shows **collecting data** until every arm has at least **50 identities** (and, for conversion metrics, at least **5 conversions**). This stops you reading a "+300% lift" off three conversions.
## Metric types[​](https://docs.flagsmith.com/experimentation/statistics#metric-types "Direct link to Metric types")  
| Aggregation  | What it measures  | Example  |  
| --- | --- | --- |  
| **Occurrence**  | Did the event happen at least once? (0 or 1)  | Did the user check out?  |  
| **Count**  | How many times the event happened per identity  | Number of page views  |  
| **Sum**  | The total of a numeric value across events  | Total revenue  |  
| **Mean**  | The average numeric value per identity  | Average order value  |  
A metric's **expected direction** (up, down, not-increase, not-decrease) tells Flagsmith which way is "good" and sorts metrics into **goals** and **guardrails**.
## Summary[​](https://docs.flagsmith.com/experimentation/statistics#summary "Direct link to Summary")  
| Capability  | Status  |  
| --- | --- |  
| Exposures panel (counts, chart, share)  | Available  |  
| First-exposure attribution & duplicate immunity  | Available  |  
| Quarantined (multi-variant) identities  | Available  |  
| Metric definitions  | Available  |  
| Results scorecard: lift, credible interval  | Available  |  
| Chance to beat control & winning/losing flags  | Available  |  
| Sample ratio mismatch (SRM) check  | Available  |  
| Collecting-data floor  | Available  |  
| Decision banner  | Available  |  
| Conversions trend chart  | Available  |  
| Risk (expected loss)  | Not currently planned  |  
| Frequentist engine  | Deferred  |  
For experiment setup, see [Create an Experiment](https://docs.flagsmith.com/experimentation/create-an-experiment) and [managing identities](https://docs.flagsmith.com/flagsmith-concepts/identities).
[Previous Analyse an Experiment](https://docs.flagsmith.com/experimentation/analyse-an-experiment)[Next Example: PayPal Button](https://docs.flagsmith.com/experimentation/example-paypal-button)
  * [Terms you'll see](https://docs.flagsmith.com/experimentation/statistics#terms-youll-see)
  * [Exposures](https://docs.flagsmith.com/experimentation/statistics#exposures)
  * [Experiment results](https://docs.flagsmith.com/experimentation/statistics#experiment-results)
  * [Sample ratio mismatch (SRM)](https://docs.flagsmith.com/experimentation/statistics#sample-ratio-mismatch-srm)
  * [Collecting data](https://docs.flagsmith.com/experimentation/statistics#collecting-data)
  * [Metric types](https://docs.flagsmith.com/experimentation/statistics#metric-types)
  * [Summary](https://docs.flagsmith.com/experimentation/statistics#summary)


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


---

# Source: https://docs.flagsmith.com/experimentation/example-paypal-button

[Skip to main content](https://docs.flagsmith.com/experimentation/example-paypal-button#__docusaurus_skipToContent_fallback)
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
  * Example: PayPal Button


On this page
# Example: Testing a PayPal Button
Beta
Experimentation is in beta.
Our app currently accepts credit card payments only. We suspect offering PayPal will increase completed checkouts, and we want to prove it on a small slice of traffic before rolling it out. This page walks through the whole experiment.
## 1. Create the flag[​](https://docs.flagsmith.com/experimentation/example-paypal-button#1-create-the-flag "Direct link to 1. Create the flag")
Create a [multivariate flag](https://docs.flagsmith.com/managing-flags/core-management) called `paypal_button`. The flag's current behaviour (no PayPal) is the **control** ; add one variation named `show-paypal`.
Your code will branch on the variation _name_ , not the flag value, so keep names short and stable.
## 2. Create the metric[​](https://docs.flagsmith.com/experimentation/example-paypal-button#2-create-the-metric "Direct link to 2. Create the metric")
With a [warehouse connected](https://docs.flagsmith.com/experimentation/connect-a-warehouse), [create a metric](https://docs.flagsmith.com/experimentation/create-metrics):
  * **Name** : Checkout Completion
  * **Measure** : Occurrence
  * **Direction** : Higher is better
  * **Event name** : `checkout_completed`


## 3. Create the experiment[​](https://docs.flagsmith.com/experimentation/example-paypal-button#3-create-the-experiment "Direct link to 3. Create the experiment")
[Create an experiment](https://docs.flagsmith.com/experimentation/create-an-experiment) on `paypal_button`:
  * **Hypothesis** : _"Offering PayPal at checkout will increase checkout completion by at least 10% within 30 days."_
  * **Rollout** : 10%, split evenly. 5% of identities see PayPal, 5% act as control, and the remaining 90% stay out of the experiment entirely.
  * **Primary metric** : Checkout Completion, expected to **increase**.


Launch it from the Review step.
## 4. Instrument the checkout[​](https://docs.flagsmith.com/experimentation/example-paypal-button#4-instrument-the-checkout "Direct link to 4. Instrument the checkout")
On the checkout page, resolve the flag (recording the exposure) and branch on the variation name. When a checkout completes, send the conversion event. The SDK must be initialised with `enableEvents: true` and the user identified; see [Run an Experiment](https://docs.flagsmith.com/experimentation/run-an-experiment).

```


import flagsmith from '@flagsmith/flagsmith';  





import { useExperiment } from '@flagsmith/flagsmith/react';  





  





const CheckoutPage: React.FC = () => {  





 // Evaluates the flag and records the exposure  





 const flag = useExperiment('paypal_button');  





 const showPaypal = flag?.enabled && flag?.variant === 'show-paypal';  





  





 const onOrderConfirmed = () => {  





  // Record the conversion  





  flagsmith.trackEvent('checkout_completed');  





 };  





  





 return (  





  <>  





   <CardPaymentForm onConfirmed={onOrderConfirmed} />  





   {showPaypal ? <PayPalButton onConfirmed={onOrderConfirmed} /> : null}  





  </>  





 );  





};  



```

Outside React, `flagsmith.getExperimentFlag('paypal_button')` does the same job as the hook. The same flow works in the other supported SDKs; see [Run an Experiment](https://docs.flagsmith.com/experimentation/run-an-experiment).
If checkout is available to visitors who aren't logged in, identify them with a persistent anonymous GUID so bucketing and events stay consistent; see [Identities](https://docs.flagsmith.com/flagsmith-concepts/identities).
## 5. Read the results and roll out[​](https://docs.flagsmith.com/experimentation/example-paypal-button#5-read-the-results-and-roll-out "Direct link to 5. Read the results and roll out")
On the experiment page, check the **Exposures** panel: enrolment should track about 10% of your identities, split 50/50. Then watch the results as conversions arrive; see [Analyse an Experiment](https://docs.flagsmith.com/experimentation/analyse-an-experiment).
When the result is conclusive, end the experiment, roll the PayPal button out to everyone, and clean up the flag.
[Previous Statistics Glossary](https://docs.flagsmith.com/experimentation/statistics)[Next Feature Flags Lifecycles](https://docs.flagsmith.com/best-practices/flag-lifecycle)
  * [1. Create the flag](https://docs.flagsmith.com/experimentation/example-paypal-button#1-create-the-flag)
  * [2. Create the metric](https://docs.flagsmith.com/experimentation/example-paypal-button#2-create-the-metric)
  * [3. Create the experiment](https://docs.flagsmith.com/experimentation/example-paypal-button#3-create-the-experiment)
  * [4. Instrument the checkout](https://docs.flagsmith.com/experimentation/example-paypal-button#4-instrument-the-checkout)
  * [5. Read the results and roll out](https://docs.flagsmith.com/experimentation/example-paypal-button#5-read-the-results-and-roll-out)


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
