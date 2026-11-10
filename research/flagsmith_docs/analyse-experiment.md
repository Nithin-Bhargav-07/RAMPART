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
