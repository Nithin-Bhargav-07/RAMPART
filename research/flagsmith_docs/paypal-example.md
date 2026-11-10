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
