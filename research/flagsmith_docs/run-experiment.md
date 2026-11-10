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
