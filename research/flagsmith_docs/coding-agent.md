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
