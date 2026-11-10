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
