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
